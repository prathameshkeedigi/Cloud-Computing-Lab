"""Build hourly carbon intensity (gCO2/kWh) per US balancing authority from EIA-930.

Source data : EIA-930 six-month BALANCE files, 2024 (data/raw/).
Factors     : P25 (CarbonCast) Table 1, "Direct" row (P25.md lines 91-95), in gCO2/kWh:
              coal 760, oil 406, natural gas 370, nuclear 0, solar 0, wind 0, hydro 0, other 575.
Stated choices:
  - EIA "Adjusted" columns are used (EIA's cleaned values).
  - Negative fuel values (storage charging / pumping) are clipped to 0: they are consumption, not generation.
  - "Unknown Fuel Sources" has no factor in P25 and is excluded from numerator and denominator;
    its share is reported by report().
  - Direct (operational) factors, because our objective is operational emissions (scope 2, P25.md line 105).
  - Intensity = sum_f g_f * EF_f / sum_f g_f  (production-based; imports are not traced).
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "carbon_2024.csv"
FILES = ["EIA930_BALANCE_2024_Jan_Jun.csv", "EIA930_BALANCE_2024_Jul_Dec.csv"]

# P25.md line 95 (Direct row). Keys are EIA-930 fuel names.
EF = {
    "Coal": 760.0,
    "All Petroleum Products": 406.0,
    "Natural Gas": 370.0,
    "Nuclear": 0.0,
    "Solar": 0.0,
    "Wind": 0.0,
    "Hydropower and Pumped Storage": 0.0,
    "Other Fuel Sources": 575.0,
}
UNKNOWN = "Unknown Fuel Sources"


def col(fuel):
    return f"Net Generation (MW) from {fuel} (Adjusted)"


def load_raw():
    d = pd.concat([pd.read_csv(RAW / f, thousands=",", low_memory=False) for f in FILES])
    d["utc"] = pd.to_datetime(d["UTC Time at End of Hour"], format="%m/%d/%Y %I:%M:%S %p")
    return d


def intensity(d):
    g = {f: d[col(f)].fillna(0).clip(lower=0) for f in EF}
    num = sum(g[f] * EF[f] for f in EF)
    den = sum(g.values())
    out = pd.DataFrame({"ba": d["Balancing Authority"], "utc": d["utc"],
                        "ci": np.where(den > 0, num / den.replace(0, np.nan), np.nan),
                        "gen_known": den,
                        "gen_unknown": d[col(UNKNOWN)].fillna(0).clip(lower=0) if col(UNKNOWN) in d else 0.0})
    return out


def build(bas):
    d = load_raw()
    d = d[d["Balancing Authority"].isin(bas)]
    ci = intensity(d)
    wide = ci.pivot_table(index="utc", columns="ba", values="ci")
    full = pd.date_range(wide.index.min(), wide.index.max(), freq="h")
    wide = wide.reindex(full)
    return wide, ci


if __name__ == "__main__":
    import sys
    bas = sys.argv[1].split(",")
    wide, ci = build(bas)
    missing = wide.isna().sum()
    print("hours:", len(wide), "missing per BA:\n", missing.to_string())
    share = ci.groupby("ba").apply(lambda g: g["gen_unknown"].sum() / (g["gen_known"].sum() + g["gen_unknown"].sum()),
                                   include_groups=False)
    print("unknown-fuel share:\n", share.round(4).to_string())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wide.index.name = "utc"
    wide.round(3).to_csv(OUT)
    print("wrote", OUT)
