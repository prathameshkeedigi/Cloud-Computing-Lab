"""Non-learned policies. Each is a function (obs, hold_ok, start_ok) -> action (HOLD or region index).
They read ONLY the Obs object (public information); none can see true runtimes or present/future carbon.

  run_now_home     carbon-agnostic: start at home now.
  place_now        carbon-aware placement (P31 reference): start now in the region with the lowest
                   forecast emission over the estimated runtime, + transfer cost D off home.
  threshold_home   temporal rule in the style of P01: at home, start when the forecast for this hour is
                   at or below the 30th percentile of the home region's past week; else hold.
  greedy_point     when + where with POINT estimates: forecast F and runtime = w_hat.
  greedy_ua        when + where with UNCERTAINTY: runtime as the distribution w_hat * ratio samples
                   (expected overlap, identity P1) and carbon as the upper band F + Q (G-U1, G-U2).
Fallback when the preferred action is masked: hold if allowed, else the allowed region with the lowest
forecast cost.
"""
import math
import numpy as np
from sim import HOLD, overlap


def _carbon_path(F, n):
    """Forecast path of length n per region: F for the first H slots, then the H-slot mean (stated)."""
    H = F.shape[0]
    if n <= H:
        return F[:n]
    return np.vstack([F, np.repeat(F.mean(axis=0, keepdims=True), n - H, axis=0)])


def _fallback(obs, hold_ok, start_ok, cost=None):
    if hold_ok:
        return HOLD
    c = cost if cost is not None else obs.F[0]
    c = np.where(start_ok, c, np.inf)
    return int(np.argmin(c))


def _cost_now(obs, weights):
    """(R,) estimated gCO2 if started now in each region, using overlap weights over slots."""
    path = _carbon_path(obs.F, len(weights))
    off = np.where(np.arange(obs.F.shape[1]) != obs.job.home, obs.D, 0.0)
    return obs.job.p_kw * (weights @ path) + off


def run_now_home(obs, hold_ok, start_ok):
    h = obs.job.home
    return h if start_ok[h] else _fallback(obs, hold_ok, start_ok)


def place_now(obs, hold_ok, start_ok):
    n = max(1, math.ceil(obs.job.w_hat))
    c = np.where(start_ok, _cost_now(obs, overlap(obs.job.w_hat, n)), np.inf)
    return int(np.argmin(c)) if np.isfinite(c).any() else _fallback(obs, hold_ok, start_ok)


def threshold_home(obs, hold_ok, start_ok):
    h = obs.job.home
    thr = np.percentile(obs.C_past[:, h], 30)
    if obs.F[0, h] <= thr or not hold_ok:
        return h if start_ok[h] else _fallback(obs, hold_ok, start_ok)
    return HOLD


def _greedy(obs, hold_ok, start_ok, weights, F):
    """Choose (s, m) with s in [t, min(s_hat, t+H-1)] minimising estimated cost; start now only if s=t is best."""
    H, R = F.shape
    n = len(weights)
    last = min(obs.job.s_hat, obs.t + H - 1) - obs.t if hold_ok else 0
    off = np.where(np.arange(R) != obs.job.home, obs.D, 0.0)
    best, best_s, best_m = np.inf, 0, 0
    for ds in range(0, max(0, last) + 1):
        path = _carbon_path(F[ds:], n)
        c = obs.job.p_kw * (weights @ path) + off
        if ds == 0:
            c = np.where(start_ok, c, np.inf)
        m = int(np.argmin(c))
        if c[m] < best - 1e-12:
            best, best_s, best_m = c[m], ds, m
    if best_s == 0 and np.isfinite(best):
        return best_m
    return HOLD if hold_ok else _fallback(obs, hold_ok, start_ok)


def greedy_point(obs, hold_ok, start_ok):
    n = max(1, math.ceil(obs.job.w_hat))
    return _greedy(obs, hold_ok, start_ok, overlap(obs.job.w_hat, n), obs.F)


_EO_CACHE = {}


def expected_overlap(w_hat, ratios, n=None):
    """E[clip(W - k, 0, 1)] for W = w_hat * ratio, ratio ~ empirical samples (identity P1).
    Exact for slots k < n; by default n covers W up to its 99th percentile (stated truncation)."""
    key = (id(ratios), float(w_hat), n)
    if key in _EO_CACHE:
        return _EO_CACHE[key]
    W = w_hat * np.asarray(ratios)
    n = n if n is not None else max(1, math.ceil(np.quantile(W, 0.99)))
    out = np.clip(W[:, None] - np.arange(n)[None, :], 0.0, 1.0).mean(axis=0)
    _EO_CACHE[key] = out
    return out


def greedy_ua(obs, hold_ok, start_ok):
    wts = expected_overlap(obs.job.w_hat, obs.ratios)
    return _greedy(obs, hold_ok, start_ok, wts, obs.F + obs.Q)


POLICIES = {"run_now_home": run_now_home, "place_now": place_now, "threshold_home": threshold_home,
            "greedy_point": greedy_point, "greedy_ua": greedy_ua}
