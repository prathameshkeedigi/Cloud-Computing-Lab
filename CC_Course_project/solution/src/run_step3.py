"""Step 3 measurements on REAL data (test period), written to results/step3_*.csv.

1. Forecast error: ridge vs seasonal naive (mean absolute error per horizon, g/kWh).
2. P2 measured: empirical coverage of the conformal band, per region and horizon (target 1 - alpha).
3. P3 measured: deadline-miss rate among admitted jobs (s_hat >= a) under tight windows, for the
   adversarial latest_start policy and for greedy_ua. Real runtimes, real capacity.
"""
import time
from pathlib import Path
import numpy as np
import pandas as pd
import data
import forecast
from sim import Sim, run_policy, HOLD
from policies import POLICIES

ROOT = Path(__file__).resolve().parents[1]
ALPHA, BETA = 0.10, 0.05


def latest_start(obs, hold_ok, start_ok):
    if hold_ok:
        return HOLD
    return obs.job.home if start_ok[obs.job.home] else int(np.flatnonzero(start_ok)[0])


def main():
    C, ss, _ = data.load_carbon()
    te, ce = data.split_slots(ss)
    T, R = C.shape
    H = forecast.H
    Fr, Qr = forecast.ridge_conformal(C, te, ce, alpha=ALPHA)
    Fs, _ = forecast.seasonal_naive(C)
    rows = np.arange(ce, T - H)
    Y = np.stack([C[r:r + H] for r in rows])
    out = []
    for name, F in (("ridge", Fr), ("seasonal_naive", Fs)):
        mae = np.abs(Y - F[rows]).mean(axis=0)            # (H, R)
        for k in range(H):
            for m in range(R):
                out.append({"forecaster": name, "k": k, "region": data.REGIONS[m], "mae": mae[k, m]})
    err = pd.DataFrame(out)
    cov = (np.abs(Y - Fr[rows]) <= Qr[rows]).mean(axis=0)
    covdf = pd.DataFrame([{"k": k, "region": data.REGIONS[m], "coverage": cov[k, m], "half_width": Qr[ce, k, m]}
                          for k in range(H) for m in range(R)])
    err.to_csv(ROOT / "results/step3_forecast_error.csv", index=False)
    covdf.round(4).to_csv(ROOT / "results/step3_coverage.csv", index=False)
    print("MAE mean over k,regions:", err.groupby("forecaster").mae.mean().round(2).to_dict())
    print("MAE k=0:", err[err.k == 0].groupby("forecaster").mae.mean().round(2).to_dict(),
          "k=23:", err[err.k == 23].groupby("forecaster").mae.mean().round(2).to_dict())
    print("coverage target", 1 - ALPHA, "overall %.4f min %.4f" % (cov.mean(), cov.min()))
    print(covdf.groupby("region").coverage.agg(["mean", "min"]).round(3).to_string())

    jobs = data.load_jobs(ss)
    calib = data.split(jobs, "calib", T)
    ratios = (calib.w / calib.w_hat).to_numpy()
    res = []
    for window in (0, 1, 2, 12):
        test = data.split(jobs, "test", T).copy()
        test["d"] = test.a + np.ceil(test.w_hat).astype(int) + window
        test = test.reset_index(drop=True)
        for pname, pol in (("latest_start (adversarial)", latest_start), ("greedy_ua", POLICIES["greedy_ua"])):
            sim = Sim(C, test, Fr, Qr, ratios, beta=BETA, D=0.0)
            s_hat = np.floor(test.d - sim.Qb * test.w_hat).astype(int).to_numpy()
            adm = s_hat >= test.a.to_numpy()
            t0 = time.time()
            r = run_policy(sim, pol)
            res.append({"window_h": window, "policy": pname, "jobs": len(test), "admitted": int(adm.sum()),
                        "miss_rate_admitted": r["miss"][adm].mean(), "miss_rate_all": r["miss"].mean(),
                        "overflow": r["overflow"], "beta": BETA, "Q_beta": sim.Qb,
                        "secs": round(time.time() - t0, 1)})
    p3 = pd.DataFrame(res)
    p3.round(4).to_csv(ROOT / "results/step3_p3_miss.csv", index=False)
    print(p3.round(4).to_string(index=False))
    # exchangeability diagnostic: share of jobs whose ratio exceeds Q_beta, calib vs test
    test = data.split(jobs, "test", T)
    qb = p3.Q_beta.iloc[0]
    print("share w/w_hat > Q_beta: calib %.4f test %.4f" %
          (((calib.w / calib.w_hat) > qb).mean(), ((test.w / test.w_hat) > qb).mean()))


if __name__ == "__main__":
    main()
