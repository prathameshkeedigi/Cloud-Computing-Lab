"""Carbon forecasts. Every forecaster returns F with F[t, k, m] = forecast for slot t+k in region m,
made at the start of slot t using only C[:t] (strictly past slots). Widths Q[t, k, m] >= 0 give the
uncertainty band (zeros = point forecast only).

No-leak rule: F[t] may read C[0..t-1] only. tests/test_sim.py checks this by perturbing C[t:].
"""
import numpy as np

H = 24  # forecast horizon (slots)


def seasonal_naive(C):
    """F[t, k] = C[t + k - 24]: the same hour yesterday. Uses only past values for k < 24."""
    T, R = C.shape
    F = np.full((T, H, R), np.nan)
    for t in range(24, T):
        F[t] = C[t - 24:t - 24 + H]
    return F, np.zeros_like(F)


# ---------------------------------------------------------------------------------------------
# Ridge forecaster + split-conformal bands (G-U1).
# Stated choices: one ridge model per region; features at slot t are C[t-24:t] (last day),
# C[t-168:t-144] (same 24 hours one week earlier, aligned with the 24 targets) and the hour of day
# of slot t (sin, cos; known in advance). Targets C[t+k], k = 0..H-1. Ridge penalty lam = 1.0 is
# fixed, not tuned (tuning on the calibration period would reuse the data the bands need).
# Fit: rows whose targets end before train_end. Bands: |residual| on rows whose targets lie in
# [train_end, calib_end); Q[., k, m] = conformal (1 - alpha) quantile for that horizon and region.
# Hence for t >= calib_end, F[t] and Q[t] depend only on C[:t] (tested in tests/test_forecast.py).
# ---------------------------------------------------------------------------------------------
LAGS = 168


def _features(C, m):
    """Row i describes decision slot t = i + LAGS and uses C[t-168:t, m] only."""
    from numpy.lib.stride_tricks import sliding_window_view
    W = sliding_window_view(C[:, m], LAGS)[:-1]          # W[i] = C[i:i+168], t = i+168 <= T-1
    t = np.arange(LAGS, C.shape[0])
    hod = 2 * np.pi * (t % 24) / 24.0
    return np.column_stack([W[:, -24:], W[:, :24], np.sin(hod), np.cos(hod)]), t


def ridge_conformal(C, train_end, calib_end, alpha=0.10, lam=1.0, return_info=False, method="split",
                    gamma=0.05):
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sim import conformal_quantile
    T, R = C.shape
    F = np.full((T, H, R), np.nan)
    Q = np.full((T, H, R), np.nan)
    q_tab = np.zeros((H, R))
    res_cal = []
    for m in range(R):
        X, t = _features(C, m)
        tr = t + H <= train_end
        Y = np.stack([C[tt:tt + H, m] for tt in t[tr]])
        model = make_pipeline(StandardScaler(), Ridge(alpha=lam)).fit(X[tr], Y)
        P = model.predict(X)
        F[t, :, m] = P
        cal = (t >= train_end) & (t + H <= calib_end)
        Yc = np.stack([C[tt:tt + H, m] for tt in t[cal]])
        res = np.abs(Yc - P[cal])
        for k in range(H):
            q_tab[k, m] = conformal_quantile(res[:, k], 1 - alpha)
        Q[t, :, m] = q_tab[:, m]
        res_cal.append(np.sort(res, axis=0))
    Q_raw = Q.copy()
    if method == "aci":
        for m in range(R):
            for k in range(H):
                Q_raw[calib_end:, k, m] = _aci(C[:, m], F[:, k, m], res_cal[m][:, k], k, calib_end,
                                               alpha, gamma)
        cap = np.stack([r[-1] for r in res_cal], axis=1)          # (H, R) largest calib residual
        Q = np.minimum(Q_raw, cap[None])                          # policy view: finite band
    elif method != "split":
        raise ValueError(method)
    if return_info:
        return F, Q, q_tab if method == "split" else Q_raw
    return F, Q


def _width(sorted_res, a):
    """Conformal half-width at miscoverage a: inf if a <= 0 (or too few points), 0 if a >= 1."""
    n = len(sorted_res)
    if a >= 1:
        return 0.0
    if a <= 0:
        return np.inf
    r = int(np.ceil((n + 1) * (1 - a)))
    return np.inf if r > n else float(sorted_res[max(r, 1) - 1])


def _aci(c, f, sorted_res, k, start, alpha, gamma):
    """Adaptive conformal inference (Gibbs & Candes 2021) under delayed feedback.
    The outcome C[t+k] of the forecast made at slot t is known only from slot t+k+1 (no leak).
    Delay is removed by the standard reduction (Joulani et al. 2013): k+1 independent ACI copies,
    copy i serves origins t = i (mod k+1). The update for origin s arrives at slot s+k+1, which
    belongs to the same copy, so every copy is ordinary ACI with immediate feedback:
        alpha_i <- alpha_i + gamma * (alpha_target - err_s).
    Per copy with n_i bands: |mean(err) - alpha| <= (max(alpha, 1-alpha) + gamma) / (gamma * n_i)."""
    T = len(c)
    out = np.empty(T - start)
    a = np.full(k + 1, alpha)
    for t in range(start, T):
        i = t % (k + 1)
        s = t - k - 1                                   # origin whose outcome just became known
        if s >= start:
            err = float(abs(c[s + k] - f[s]) > out[s - start])
            a[i] += gamma * (alpha - err)               # s = t (mod k+1): same copy
        out[t - start] = _width(sorted_res, a[i])
    return out
