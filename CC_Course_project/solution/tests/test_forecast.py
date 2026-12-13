"""Step 3 tests: forecaster no-leak, P2 (conformal coverage) and P3 (miss bound for any policy).

P2 and P3 are guarantees under exchangeability, so they are tested here on synthetic data where
exchangeability holds by construction. On the real data they are measured (src/run_step3.py),
not assumed.
"""
import sys
import math
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import data
import forecast
from sim import Sim, run_policy, HOLD


@pytest.fixture(scope="module")
def real():
    C, ss, _ = data.load_carbon()
    te, ce = data.split_slots(ss)
    return C, ss, te, ce


# ---------- forecaster no-leak ---------------------------------------------------------------
@pytest.mark.parametrize("method", ["split", "aci"])
@pytest.mark.parametrize("offset", [5, 700])
def test_ridge_no_leak(real, offset, method):
    """For t >= calib_end, F[t] and Q[t] may use C[:t] only: change C[t0:], nothing at t <= t0 moves."""
    C, ss, te, ce = real
    t0 = ce + offset
    F1, Q1 = forecast.ridge_conformal(C, te, ce, method=method)
    C2 = C.copy(); C2[t0:] = C2[t0:] * 3.0 + 77.0
    F2, Q2 = forecast.ridge_conformal(C2, te, ce, method=method)
    assert np.array_equal(F1[ce:t0 + 1], F2[ce:t0 + 1], equal_nan=True)
    assert np.array_equal(Q1[ce:t0 + 1], Q2[ce:t0 + 1], equal_nan=True)
    assert not np.array_equal(F1[t0 + 1:t0 + 3], F2[t0 + 1:t0 + 3])   # the test is not vacuous


def test_ridge_beats_nothing_trivially(real):
    """Sanity: bands are finite, non-negative and widen from k=0 to k=23 on average."""
    C, ss, te, ce = real
    F, Q, q = forecast.ridge_conformal(C, te, ce, return_info=True)
    assert np.all(np.isfinite(q)) and np.all(q >= 0)
    assert q[23].mean() > q[0].mean()


# ---------- P2: conformal coverage on exchangeable synthetic data ------------------------------
def test_p2_coverage_synthetic():
    """Daily pattern + i.i.d. noise (residuals exchangeable). Coverage on later data >= 1 - alpha
    up to sampling error (3 standard errors)."""
    rng = np.random.default_rng(0)
    T, alpha = 24 * 400, 0.10
    t = np.arange(T)
    base = 300 + 80 * np.sin(2 * np.pi * t / 24)
    C = np.column_stack([base + rng.normal(0, s, T) for s in (10, 25)])
    te, ce = 24 * 200, 24 * 300
    F, Q = forecast.ridge_conformal(C, te, ce, alpha=alpha)
    rows = np.arange(ce, T - forecast.H)
    Y = np.stack([C[r:r + forecast.H] for r in rows])
    cover = np.abs(Y - F[rows]) <= Q[rows]
    n = cover[..., 0].size
    se = math.sqrt(alpha * (1 - alpha) / n)
    for m in range(2):
        for k in (0, 11, 23):
            assert cover[:, k, m].mean() >= 1 - alpha - 3 * se


def aci_bound_check(C, F, Qraw, ce, alpha, gamma):
    """Deterministic ACI guarantee (Gibbs & Candes 2021, Prop. 4.1) applied to every copy:
    |mean(err) - alpha| <= (max(alpha, 1-alpha) + gamma) / (gamma * n_i). Returns worst slack."""
    T, H, R = F.shape
    worst = np.inf
    for m in range(R):
        for k in range(H):
            origins = np.arange(ce, T - k)
            err = np.abs(C[origins + k, m] - F[origins, k, m]) > Qraw[origins, k, m]
            for i in range(k + 1):
                e = err[origins % (k + 1) == i]
                bound = (max(alpha, 1 - alpha) + gamma) / (gamma * len(e))
                worst = min(worst, bound - abs(e.mean() - alpha))
    return worst


def test_p2_aci_bound_under_shift():
    """Noise jumps x3 after calibration (exchangeability broken on purpose). Split conformal must
    lose coverage (so the test is not vacuous); ACI must satisfy its deterministic bound."""
    rng = np.random.default_rng(2)
    T, alpha, gamma = 24 * 400, 0.10, 0.05
    t = np.arange(T)
    base = 300 + 80 * np.sin(2 * np.pi * t / 24)
    te, ce = 24 * 200, 24 * 300
    sd = np.where(t < ce, 10.0, 30.0)
    C = np.column_stack([base + rng.normal(0, 1, T) * sd])
    F, Qs = forecast.ridge_conformal(C, te, ce, alpha=alpha)
    _, _, Qa = forecast.ridge_conformal(C, te, ce, alpha=alpha, method="aci", gamma=gamma, return_info=True)
    rows = np.arange(ce, T - forecast.H)
    Y = np.stack([C[r:r + forecast.H] for r in rows])
    assert (np.abs(Y - F[rows]) <= Qs[rows]).mean() < 1 - alpha - 0.05
    assert aci_bound_check(C, F, Qa, ce, alpha, gamma) >= -1e-12
    assert abs((np.abs(Y - F[rows]) <= Qa[rows]).mean() - (1 - alpha)) < 0.02


def test_p2_aci_bound_real(real):
    """The same deterministic bound must hold on the real test period (any violation = bug)."""
    C, ss, te, ce = real
    F, _, Qa = forecast.ridge_conformal(C, te, ce, method="aci", return_info=True)
    assert aci_bound_check(C, F, Qa, ce, 0.10, 0.05) >= -1e-12


# ---------- P3: P(miss) <= beta for ANY policy -------------------------------------------------
def latest_start(obs, hold_ok, start_ok):
    """Adversarial policy: waits as long as the mask allows (maximises miss risk), then home."""
    if hold_ok:
        return HOLD
    return obs.job.home if start_ok[obs.job.home] else int(np.flatnonzero(start_ok)[0])


@pytest.mark.parametrize("window", [0, 1])
def test_p3_miss_bound_synthetic(real, window):
    """Real carbon and real job arrivals/estimates; true runtimes w = w_hat * r with r i.i.d.
    lognormal (exchangeable with the calibration ratios by construction). Unlimited capacity.
    Among admitted jobs (s_hat >= a) the miss rate must be <= beta (+3 standard errors)."""
    C, ss, te, ce = real
    beta = 0.05
    jobs = data.load_jobs(ss)
    test = data.split(jobs, "test", len(C)).reset_index(drop=True)
    rng = np.random.default_rng(1)
    draw = lambda n: np.exp(rng.normal(-0.3, 0.5, n))
    ratios = draw(4000)
    test["w"] = test.w_hat * draw(len(test))
    test["d"] = test.a + np.ceil(test.w_hat).astype(int) + window
    test = test[test.d + np.ceil(test.w).astype(int) + 2 < len(C)].reset_index(drop=True)
    F, Q = forecast.seasonal_naive(C)
    sim = Sim(C, test, F, Q, ratios, beta=beta, D=0.0, capacity=10**9)
    s_hat = np.floor(test.d - sim.Qb * test.w_hat).astype(int).to_numpy()
    r = run_policy(sim, latest_start)
    admitted = s_hat >= test.a.to_numpy()
    miss = r["miss"][admitted]
    se = math.sqrt(beta * (1 - beta) / admitted.sum())
    assert admitted.sum() > 1000
    assert miss.mean() <= beta + 3 * se
    assert miss.mean() > 0          # the bound is actually exercised, not vacuous
