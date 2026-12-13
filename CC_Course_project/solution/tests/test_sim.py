"""Verification tests for the simulator (checkpoints V1, V2, V4-mask, V5, V6).
Run: python -m pytest solution/tests -q
"""
import sys
from pathlib import Path
import math
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import data
import forecast
from sim import Sim, run_policy, hindsight_bound, realised_emission, conformal_quantile, HOLD
from policies import POLICIES, expected_overlap


# ---------- V1: emission formula on a hand-computed case ----------------------------------------
def test_v1_emission_hand_case():
    C = np.array([[100.], [200.], [300.], [400.], [500.]])
    # job of 2.5 h starting at slot 1, 2 kW: 2*(200 + 300 + 0.5*400) = 1400
    assert realised_emission(C, 1, 0, 2.5, 2.0) == pytest.approx(1400.0)
    # exactly 1 h at slot 0: 2*100
    assert realised_emission(C, 0, 0, 1.0, 2.0) == pytest.approx(200.0)


# ---------- V2: identity P1  E[sum_k clip(W-k,0,1) c_k] = sum_k E[clip(W-k,0,1)] c_k -------------
def test_v2_expected_emission_identity_monte_carlo():
    rng = np.random.default_rng(1)
    ratios = rng.lognormal(-1.0, 1.0, 5000)
    w_hat, p = 6.0, 1.5
    n = math.ceil(w_hat * ratios.max())               # no truncation -> identity is exact
    C = rng.uniform(50, 500, (n + 5, 1))
    eo = expected_overlap(w_hat, ratios, n)
    formula = p * eo @ C[:n, 0]
    draws = rng.choice(ratios, 200_000) * w_hat         # independent Monte Carlo draws
    k = np.arange(n)
    mc = p * (np.clip(draws[:, None] - k[None, :], 0, 1) @ C[:n, 0]).mean()
    assert mc == pytest.approx(formula, rel=0.01)
    exact = p * np.mean([realised_emission(C, 0, 0, w, 1.0) for w in w_hat * ratios])
    assert exact == pytest.approx(formula, rel=1e-9)  # same samples: algebraically equal


def test_conformal_quantile_rank():
    x = np.arange(1, 20)                               # n = 19, level 0.9 -> ceil(20*0.9)=18th
    assert conformal_quantile(x, 0.9) == 18
    assert conformal_quantile(np.arange(5), 0.99) == np.inf


# ---------- small real instance shared by the remaining tests ------------------------------------
@pytest.fixture(scope="module")
def inst():
    C, ss, _ = data.load_carbon()
    jobs = data.load_jobs(ss)
    test = data.split(jobs, "test", len(C)).iloc[:600].reset_index(drop=True)
    calib = data.split(jobs, "calib", len(C))
    ratios = (calib.w / calib.w_hat).to_numpy()
    return C, test, ratios


def make_sim(C, jobs, ratios, D=50.0):
    F, Q = forecast.seasonal_naive(C)
    return Sim(C, jobs, F, Q, ratios, beta=0.05, D=D)


# ---------- V5: no leak -- observations ignore hidden values ------------------------------------
def _record(sim, policy):
    seen = []

    def rec(obs, hold_ok, start_ok):
        seen.append((obs.t, obs.job, obs.F.tobytes(), obs.Q.tobytes(), obs.C_past.tobytes(),
                     obs.free.tobytes(), hold_ok, start_ok.tobytes()))
        return policy(obs, hold_ok, start_ok)
    run_policy(sim, rec)
    return seen


@pytest.mark.parametrize("name", ["place_now", "greedy_ua"])
def test_v5_no_leak_future_carbon(inst, name):
    C, jobs, ratios = inst
    t0 = int(jobs.a.iloc[len(jobs) // 2])
    C2 = C.copy(); C2[t0:] *= 3.0; C2[t0:] += 77.0              # change present and future carbon
    A = _record(make_sim(C, jobs, ratios), POLICIES[name])
    B = _record(make_sim(C2, jobs, ratios), POLICIES[name])      # forecaster rebuilt from C2
    # a decision at slot t may use C[:t] only, so every decision at t <= t0 must be identical
    a = [x for x in A if x[0] <= t0]; b = [x for x in B if x[0] <= t0]
    assert len(a) > 100 and any(x[0] == t0 for x in a) and a == b


@pytest.mark.parametrize("name", ["place_now", "greedy_ua", "greedy_point", "threshold_home"])
def test_v5_no_leak_true_runtime(inst, name):
    """Capacity is made unlimited, so true runtimes cannot reach a policy even through observed
    completions. Then true runtimes are changed arbitrarily (x0.2 .. x5): every observation must be
    identical (free capacity, which legitimately reflects past completions, is excluded)."""
    C, jobs, ratios = inst
    j2 = jobs.copy()
    j2["w"] = jobs.w * np.random.default_rng(3).uniform(0.2, 5.0, len(jobs))
    F, Q = forecast.seasonal_naive(C)

    def rec_run(jj):
        seen = []

        def rec(obs, hold_ok, start_ok):
            seen.append((obs.t, obs.job, obs.F.tobytes(), obs.Q.tobytes(), obs.C_past.tobytes(),
                         hold_ok, start_ok.tobytes()))
            return POLICIES[name](obs, hold_ok, start_ok)
        run_policy(Sim(C, jj, F, Q, ratios, beta=0.05, D=50.0, capacity=10**9), rec)
        return seen
    A, B = rec_run(jobs), rec_run(j2)
    assert len(A) > 500 and A == B


# ---------- V6: hindsight bound <= every policy; safety mask respected ----------------------------
def test_v6_bound_and_mask(inst):
    C, jobs, ratios = inst
    for D in (0.0, 170.0):
        sim = make_sim(C, jobs, ratios, D)
        lb = hindsight_bound(sim)
        for name, pol in POLICIES.items():
            res = run_policy(make_sim(C, jobs, ratios, D), pol)
            assert (res["start"] >= 0).all()
            assert (res["E"] >= lb - 1e-6).all(), name                 # per job
            starts = res["start"]; a = jobs.a.to_numpy(); sh = np.array([j.s_hat for j in sim.jobs])
            assert (starts >= a).all() and (starts <= np.maximum(a, sh)).all(), name
