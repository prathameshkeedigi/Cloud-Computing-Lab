"""Load the carbon matrix and the job list used by the simulator.

Stated choices (each one is a modelling decision, not a measurement):
  REGIONS        the contested 5-set from contested.py (C13).
  Slot           1 hour. Slot k covers [start+k h, start+k+1 h). EIA timestamps are end-of-hour,
                 so the value stamped H is used for the slot that ends at H.
  Missing hours  filled by linear interpolation (count printed by summary()).
  Jobs           SDSC-SP2 cleaned log (PWA). Valid = run > 0, requested time > 0, procs > 0.
                 Submit times are shifted so the first job maps to the first carbon slot
                 (the 1998 trace is replayed on the 2024 carbon year).
  Home region    drawn uniformly at random per job (seed 0); the trace has no region.
  Deadline       d = a + ceil(w_hat) + WINDOW hours (the trace has no deadlines).
  Power          P_PROC kW per processor (assumption; results are reported as % change,
                 which does not depend on it, except through the transfer cost).
  Splits         by arrival time: train Jan-Aug, calib Sep-Oct, test Nov-Dec 2024.
"""
from pathlib import Path
import gzip
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REGIONS = ["CISO", "ERCO", "ISNE", "NYIS", "TVA"]
WINDOW = 12          # hours of permitted waiting beyond the requested runtime
P_PROC = 0.1         # kW per processor (assumption)
CAPACITY = 128       # processors per region (SDSC-SP2 had 128, see log header)
SPLITS = {"train": ("2024-01-01", "2024-09-01"),
          "calib": ("2024-09-01", "2024-11-01"),
          "test": ("2024-11-01", "2025-01-01")}


def load_carbon(regions=REGIONS):
    w = pd.read_csv(ROOT / "data/processed/carbon_2024.csv", index_col=0, parse_dates=True)[regions]
    w = w.loc[w.notna().all(axis=1).idxmax():]           # start at first complete hour
    w = w.loc[:w.notna().all(axis=1)[::-1].idxmax()]      # end at last complete hour
    n_missing = int(w.isna().sum().sum())
    w = w.interpolate(limit_direction="both")
    slot_start = w.index - pd.Timedelta(hours=1)          # end-of-hour stamp -> slot start
    return w.to_numpy(dtype=np.float64), slot_start, n_missing


def load_jobs(slot_start, seed=0):
    rows = [l.split() for l in gzip.open(ROOT / "data/raw/SDSC-SP2-1998-4.2-cln.swf.gz", "rt")
            if l.strip() and not l.startswith(";")]
    d = pd.DataFrame([r[:9] for r in rows], dtype=float,
                     columns=["id", "submit", "wait", "run", "procs", "cpu", "mem", "req_procs", "req_time"])
    d = d[(d.run > 0) & (d.req_time > 0) & (d.procs > 0)].copy()
    d["arr_h"] = (d.submit - d.submit.min()) / 3600.0
    d["a"] = np.ceil(d.arr_h).astype(int)                 # first slot boundary at/after submit
    d["w_hat"] = d.req_time / 3600.0                     # estimate (public), hours
    d["w"] = d.run / 3600.0                              # true runtime (hidden), hours
    d["d"] = d.a + np.ceil(d.w_hat).astype(int) + WINDOW
    rng = np.random.default_rng(seed)
    d["home"] = rng.integers(0, len(REGIONS), len(d))
    d["procs"] = d.procs.astype(int)
    d["arr_time"] = slot_start[0] + pd.to_timedelta(d.a, unit="h")
    return d.reset_index(drop=True)


def split(jobs, name, T, horizon_margin=None):
    lo, hi = (pd.Timestamp(x) for x in SPLITS[name])
    m = (jobs.arr_time >= lo) & (jobs.arr_time < hi)
    j = jobs[m].copy()
    # drop jobs whose latest possible finish runs past the carbon data (stated)
    j = j[(j.d + np.ceil(j.w).astype(int) + 2) < T]
    return j.reset_index(drop=True)


def summary():
    C, ss, nm = load_carbon()
    jobs = load_jobs(ss)
    print("carbon slots", C.shape, "from", ss[0], "to", ss[-1], "interpolated values", nm)
    for s in SPLITS:
        j = split(jobs, s, len(C))
        print(s, "jobs", len(j))


if __name__ == "__main__":
    summary()


def split_slots(slot_start):
    """Slot indices where the calibration and test periods start (carbon side of SPLITS)."""
    train_end = int(np.searchsorted(slot_start, pd.Timestamp(SPLITS["train"][1])))
    calib_end = int(np.searchsorted(slot_start, pd.Timestamp(SPLITS["calib"][1])))
    return train_end, calib_end
