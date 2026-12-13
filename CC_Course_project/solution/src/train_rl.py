"""Train and evaluate one MaskablePPO dispatcher (step 4).

python src/train_rl.py --variant ua|point --seed 0 [--exclude CISO] [--steps 400000]

Stated choices:
  Training data   train split (Jan-Aug), jobs arriving at slot >= 168 (forecaster warm-up).
  Forecast        ridge + ACI bands (method="aci"); on the train period F is in-sample (the ridge was
                  fitted there) and Q is the split-conformal width: a train/test difference, disclosed.
  Validation      every CHUNK steps, total gCO2 on the CALIBRATION period (Sep-Oct) at D = 170 g;
                  the best checkpoint is kept. The test period is used once, at the end.
  Test            Nov-Dec, all 5 regions, D in {0, 170, 510}, same Sim and run_policy as the baselines.
  --exclude R     leave-one-region-out (G-C): region R is removed from training (its jobs get a random
                  home among the other 4, seed fixed); the test still uses all 5 regions.
  Hyper-parameters fixed, not tuned: n_steps 2048, batch 256, 10 epochs, lr 3e-4, gamma 0.99,
                  GAE 0.95, entropy 0.01, MLP 64x64, reward normalisation (VecNormalize, obs not normalised).
"""
import argparse
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from sb3_contrib import MaskablePPO
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

import data
import forecast
from sim import Sim, run_policy, hindsight_bound
from policies import POLICIES
from rl_env import DispatchEnv, make_rl_policy

ROOT = Path(__file__).resolve().parents[1]
CHUNK = 50_000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["ua", "point"], required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--exclude", default="none")
    ap.add_argument("--steps", type=int, default=400_000)
    args = ap.parse_args()
    torch.set_num_threads(1)
    name = f"{args.variant}_s{args.seed}" + ("" if args.exclude == "none" else f"_loro_{args.exclude}")
    out = ROOT / "results/rl"; (out / "models").mkdir(parents=True, exist_ok=True)

    C, ss, _ = data.load_carbon()
    te, ce = data.split_slots(ss)
    T = len(C)
    jobs = data.load_jobs(ss)
    train = data.split(jobs, "train", T); train = train[train.a >= forecast.LAGS].reset_index(drop=True)
    calib = data.split(jobs, "calib", T)
    test = data.split(jobs, "test", T)
    ratios = (calib.w / calib.w_hat).to_numpy()
    F, Q = forecast.ridge_conformal(C, te, ce, method="aci")

    keep = list(range(C.shape[1]))
    Ct, Ft, Qt, tr = C, F, Q, train
    if args.exclude != "none":
        x = data.REGIONS.index(args.exclude)
        keep = [m for m in keep if m != x]
        Ct, Ft, Qt = C[:, keep], F[:, :, keep], Q[:, :, keep]
        tr = train.copy()
        rng = np.random.default_rng(100)
        h = tr.home.to_numpy()
        new = np.array([keep.index(v) if v != x else -1 for v in h])
        new[new < 0] = rng.integers(0, len(keep), (new < 0).sum())
        tr["home"] = new

    env = DispatchEnv(Ct, tr, Ft, Qt, ratios, args.variant, seed=args.seed)
    venv = VecNormalize(DummyVecEnv([lambda: Monitor(env, str(out / f"monitor_{name}"))]),
                        norm_obs=False, norm_reward=True, gamma=0.99)
    model = MaskablePPO("MlpPolicy", venv, n_steps=2048, batch_size=256, n_epochs=10, learning_rate=3e-4,
                        gamma=0.99, gae_lambda=0.95, ent_coef=0.01, policy_kwargs=dict(net_arch=[64, 64]),
                        seed=args.seed, device="cpu", verbose=0)

    # validation on the calibration period (Ct/Ft/Qt: training regions only, so LORO stays unseen)
    cal_v = calib.copy()
    if args.exclude != "none":
        h = calib.home.to_numpy()
        newc = np.array([keep.index(v) if v != x else -1 for v in h])
        newc[newc < 0] = np.random.default_rng(101).integers(0, len(keep), (newc < 0).sum())
        cal_v["home"] = newc
    curve, best, t0 = [], np.inf, time.time()
    for k in range(max(1, args.steps // CHUNK)):
        model.learn(CHUNK if args.steps >= CHUNK else args.steps, reset_num_timesteps=False)
        e = run_policy(Sim(Ct, cal_v, Ft, Qt, ratios, D=170.0), make_rl_policy(model, args.variant))["E"].sum()
        curve.append({"steps": model.num_timesteps, "calib_E_kg_D170": e / 1000, "mins": (time.time() - t0) / 60})
        if e < best:
            best = e; model.save(out / "models" / name)
        print(name, curve[-1], flush=True)
    pd.DataFrame(curve).to_csv(out / f"curve_{name}.csv", index=False)
    # reference: greedy_ua on the same calibration setting
    g = run_policy(Sim(Ct, cal_v, Ft, Qt, ratios, D=170.0), POLICIES["greedy_ua"])["E"].sum()

    model = MaskablePPO.load(out / "models" / name, device="cpu")
    rows = []
    for D in (0.0, 170.0, 510.0):
        mk = lambda: Sim(C, test, F, Q, ratios, D=D)
        r = run_policy(mk(), make_rl_policy(model, args.variant))
        ref = run_policy(mk(), POLICIES["place_now"])["E"].sum()
        lb = hindsight_bound(mk()).sum()
        assert lb <= r["E"].sum() + 1e-6, "hindsight bound violated"
        rows.append({"model": name, "variant": args.variant, "seed": args.seed, "excluded": args.exclude,
                     "D_g": D, "E_kg": r["E"].sum() / 1000, "saving_vs_place_now_%": 100 * (1 - r["E"].sum() / ref),
                     "miss_rate": r["miss"].mean(), "overflow": r["overflow"], "forced": r["forced"],
                     "off_home_share": float((r["region"] != test.home.to_numpy()).mean()),
                     "mean_delay_h": float((r["start"] - test.a.to_numpy()).mean())})
    pd.DataFrame(rows).round(4).to_csv(out / f"eval_{name}.csv", index=False)
    json.dump({"best_calib_E_kg": best / 1000, "greedy_ua_calib_E_kg": g / 1000, "steps": args.steps},
              open(out / f"summary_{name}.json", "w"))
    print(pd.DataFrame(rows).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
