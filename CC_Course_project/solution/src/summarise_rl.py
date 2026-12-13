"""Collect results/rl/eval_*.csv into results/rl/rl_summary.csv and print the comparison table.
Seeds are summarised as mean and sample standard deviation (n = 3); no significance test is claimed.
The 4,096-step smoke-test model (seed 99) is excluded."""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results/rl"


def main():
    ev = pd.concat([pd.read_csv(p) for p in sorted(R.glob("eval_*.csv"))], ignore_index=True)
    ev = ev[ev.seed != 99]
    main_ = ev[ev.excluded == "none"]
    agg = (main_.groupby(["variant", "D_g"])["saving_vs_place_now_%"]
           .agg(["mean", "std", "count"]).reset_index())
    base = pd.read_csv(ROOT / "results/baselines_aci.csv")
    base = base[base.policy.isin(["greedy_point", "greedy_ua"]) | base.policy.str.startswith("HINDSIGHT")]
    print("RL (test, mean/std over seeds), saving vs place_now %")
    print(agg.round(3).to_string(index=False))
    print("\nRule baselines with ACI bands (test)")
    print(base[["D_g", "policy", "saving_vs_place_now_%"]].round(3).to_string(index=False))
    loro = ev[ev.excluded != "none"][["excluded", "D_g", "saving_vs_place_now_%", "miss_rate", "overflow"]]
    print("\nLeave-one-region-out (ua, seed 0; test uses all 5 regions)")
    print(loro.round(3).to_string(index=False))
    s = [dict(model=p.stem.replace("summary_", ""), **json.load(open(p))) for p in sorted(R.glob("summary_*.json"))]
    s = pd.DataFrame(s); s = s[~s.model.str.contains("s99")]
    print("\nValidation (calibration period, D = 170): best RL checkpoint vs greedy_ua, kg")
    print(s.round(1).to_string(index=False))
    ev.round(4).to_csv(R / "rl_eval_all.csv", index=False)
    agg.round(4).to_csv(R / "rl_summary.csv", index=False)


if __name__ == "__main__":
    main()
