"""Contested-regime check (definition from P31.md line 252).

A region set is *contested* when no region is the cleanest in more than 90 % of hours.
Run on every subset of size 2..5 of the 12 largest balancing authorities, 2024, hours where all are present.
Output: results/contested_subsets.csv and the chosen set's leader shares.
"""
from pathlib import Path
import itertools
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CHOSEN = ["CISO", "ERCO", "ISNE", "NYIS", "TVA"]

if __name__ == "__main__":
    w = pd.read_csv(ROOT / "data/processed/carbon_2024.csv", index_col=0, parse_dates=True).dropna()
    rows = []
    for k in range(2, 6):
        for s in itertools.combinations(w.columns, k):
            lead = w[list(s)].idxmin(axis=1).value_counts(normalize=True)
            rows.append({"k": k, "set": "+".join(s), "max_leader_share": round(lead.max(), 4),
                         "contested": lead.max() <= 0.90})
    r = pd.DataFrame(rows)
    (ROOT / "results").mkdir(exist_ok=True)
    r.to_csv(ROOT / "results/contested_subsets.csv", index=False)
    print("hours used:", len(w))
    print(r.groupby("k")["contested"].mean().round(3).rename("contested fraction").to_string())
    print("all 12 regions, leader share:")
    print(w.idxmin(axis=1).value_counts(normalize=True).round(3).to_string())
    sub = w[CHOSEN]
    print("chosen set", CHOSEN, "leader share:")
    print(sub.idxmin(axis=1).value_counts(normalize=True).round(3).to_string())
    print("mean spread max-min (g/kWh):", round((sub.max(axis=1) - sub.min(axis=1)).mean(), 1))
    print("leader changes:", int((sub.idxmin(axis=1) != sub.idxmin(axis=1).shift()).sum() - 1))
