"""Dashboard back end: replays the real simulator and policies on a window of test-period jobs.

Nothing here decides anything. The policy sees only the simulator's public Obs (see sim.py); this
module only records what the simulator did and lays it out per hour for display. The per-hour view
uses the true runtime and observed carbon (choice S5 in docs/dashboard_requirements.md): it shows what
happened, after the fact.
"""
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "solution" / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import data                                         # noqa: E402
from sim import Sim, HOLD, overlap, hindsight_bound  # noqa: E402
from policies import POLICIES                       # noqa: E402
from run_baselines import get_forecaster            # noqa: E402

REGIONS = list(data.REGIONS)
CAPACITY = data.CAPACITY
D_CHOICES = (0.0, 170.0, 510.0)
MAX_DAYS = 7
TEST_LO, TEST_HI = (pd.Timestamp(x) for x in data.SPLITS["test"])
MODEL_DIR = ROOT / "solution" / "results" / "rl" / "models"

POLICY_CHOICES = {
    "greedy_ua": "Greedy, uncertainty-aware (ours)",
    "rl_ua_s0": "RL agent, uncertainty-aware (MaskablePPO, seed 0)",
    "rl_point_s0": "RL agent, point forecast (MaskablePPO, seed 0)",
    "greedy_point": "Greedy, point forecast",
    "place_now": "Place now in cleanest region (P31 reference)",
    "threshold_home": "Threshold rule at home (P01 style)",
    "run_now_home": "Run now at home (carbon-blind)",
}


@dataclass
class Context:
    C: np.ndarray            # (T, R) observed carbon intensity, g/kWh
    slot_start: pd.DatetimeIndex
    test: pd.DataFrame       # all test-period jobs
    ratios: np.ndarray       # calibration runtime ratios w / w_hat (public)
    F: np.ndarray            # (T, H, R) ridge forecast
    Q: np.ndarray            # (T, H, R) ACI band half-width (policy view)


def load_context():
    C, ss, _ = data.load_carbon()
    jobs = data.load_jobs(ss)
    test = data.split(jobs, "test", len(C))
    calib = data.split(jobs, "calib", len(C))
    ratios = (calib.w / calib.w_hat).to_numpy()
    F, Q = get_forecaster("aci", C, ss)                # same F, Q as results/baselines_aci.csv
    return Context(C, ss, test, ratios, F, Q)


_MODELS = {}


def get_policy(name):
    if name in POLICIES:
        return POLICIES[name]
    if name in ("rl_ua_s0", "rl_point_s0"):
        from sb3_contrib import MaskablePPO
        from rl_env import make_rl_policy
        variant, fname = name.split("_")[1], name[3:]
        if fname not in _MODELS:
            _MODELS[fname] = MaskablePPO.load(MODEL_DIR / f"{fname}.zip", device="cpu")
        return make_rl_policy(_MODELS[fname], variant)
    raise ValueError(f"unknown policy '{name}'")


def validate(policy, D, start, days):
    if policy not in POLICY_CHOICES:
        raise ValueError(f"unknown policy '{policy}'; choose one of {list(POLICY_CHOICES)}")
    if float(D) not in D_CHOICES:
        raise ValueError(f"transfer cost D must be one of {D_CHOICES} g")
    if not isinstance(days, (int, np.integer)) or not 1 <= days <= MAX_DAYS:
        raise ValueError(f"window length must be 1 to {MAX_DAYS} days")
    try:
        t = pd.Timestamp(start).normalize()
    except (ValueError, TypeError):
        raise ValueError(f"'{start}' is not a date")
    if t < TEST_LO or t + pd.Timedelta(days=days) > TEST_HI:
        raise ValueError(f"window must lie inside the test period {TEST_LO.date()} to "
                         f"{(TEST_HI - pd.Timedelta(days=1)).date()}")
    return t


def window_jobs(ctx, start, days):
    t = pd.Timestamp(start).normalize()
    m = (ctx.test.arr_time >= t) & (ctx.test.arr_time < t + pd.Timedelta(days=days))
    return ctx.test[m].reset_index(drop=True)


def replay(sim, policy):
    """run_policy with a logger. The policy receives exactly what the simulator yields."""
    log = []
    gen = sim.episode()
    try:
        obs, hold_ok, start_ok = next(gen)
        while True:
            act = policy(obs, hold_ok, start_ok)
            log.append((obs.t, obs.job.idx, int(act), bool(hold_ok)))
            obs, hold_ok, start_ok = gen.send(act)
    except StopIteration as e:
        return e.value, log


@dataclass
class Trace:
    policy: str
    D: float
    start: pd.Timestamp
    days: int
    jobs: pd.DataFrame
    ref_jobs: pd.DataFrame
    hours: np.ndarray        # absolute slot indices shown
    times: pd.DatetimeIndex  # start time of each shown hour
    usage: np.ndarray        # (n, R) processors in use
    running: np.ndarray      # (n, R) running jobs
    queue: np.ndarray        # (n,) jobs waiting after the hour's decisions
    co2: np.ndarray          # (n,) gCO2 emitted in the hour by the policy
    co2_ref: np.ndarray      # (n,) same for place_now on the same jobs
    carbon: np.ndarray       # (n, R) observed carbon intensity
    decisions: pd.DataFrame
    totals: dict = field(default_factory=dict)


def _job_table(sim, jobs, res):
    w = jobs.w.to_numpy(float)
    j = pd.DataFrame({
        "name": "job-" + jobs.id.astype(int).astype(str),
        "a": [x.a for x in sim.jobs], "d": [x.d for x in sim.jobs], "s_hat": [x.s_hat for x in sim.jobs],
        "w_hat": jobs.w_hat.to_numpy(float), "w": w, "procs": jobs.procs.to_numpy(int),
        "home": jobs.home.to_numpy(int), "p_kw": [x.p_kw for x in sim.jobs],
        "start": res["start"].astype(int), "region": res["region"].astype(int),
        "E_g": res["E"].astype(float), "miss": res["miss"].astype(bool),
    })
    j["end"] = j.start + np.ceil(w).astype(int)
    return j


def _hourly(C, j, hours, D):
    """Spread each job's emission over the hours it runs, as realised; D is booked at the start hour."""
    t0, n = hours[0], len(hours)
    out = np.zeros(n)
    for r in j.itertuples():
        k = int(math.ceil(r.w))
        e = r.p_kw * overlap(r.w, k) * C[r.start:r.start + k, r.region]
        out[r.start - t0:r.start - t0 + k] += e
        if r.region != r.home:
            out[r.start - t0] += D
    return out


def build_trace(ctx, policy, D, start, days):
    t = validate(policy, D, start, days)
    D = float(D)
    jobs = window_jobs(ctx, t, days)
    if len(jobs) == 0:
        raise ValueError("no jobs arrive in this window")
    mk = lambda: Sim(ctx.C, jobs, ctx.F, ctx.Q, ctx.ratios, D=D)
    sim = mk()
    res, log = replay(sim, get_policy(policy))
    j = _job_table(sim, jobs, res)
    ref_sim = mk()
    ref_res, _ = replay(ref_sim, get_policy("place_now"))
    rj = _job_table(ref_sim, jobs, ref_res)

    dec = pd.DataFrame(log, columns=["hour", "job", "action", "hold_allowed"])
    started_by_policy = set(dec.loc[dec.action != HOLD, "job"])
    j["overflow"] = ~j.index.isin(list(started_by_policy))
    forced = set(dec.loc[(dec.action != HOLD) & ~dec.hold_allowed, "job"])
    j["forced"] = j.index.isin(list(forced))
    dec["name"] = j["name"].to_numpy()[dec.job]
    dec["decision"] = [("HOLD" if a == HOLD else f"START in {REGIONS[a]}") for a in dec.action]

    t0 = int(np.searchsorted(ctx.slot_start, t))
    t1 = int(max(j.end.max(), rj.end.max()))
    hours = np.arange(t0, t1)
    n, R = len(hours), len(REGIONS)
    usage = np.zeros((n, R), int)
    running = np.zeros((n, R), int)
    for r in j.itertuples():
        usage[r.start - t0:r.end - t0, r.region] += r.procs
        running[r.start - t0:r.end - t0, r.region] += 1
    queue = np.zeros(n, int)
    for r in j.itertuples():
        queue[r.a - t0:r.start - t0] += 1
    co2, co2_ref = _hourly(ctx.C, j, hours, D), _hourly(ctx.C, rj, hours, D)

    totals = {"jobs": len(j), "E_g": float(j.E_g.sum()), "E_ref_g": float(rj.E_g.sum()),
              "overflow": int(res["overflow"]), "forced": int(res["forced"]),
              "misses": int(j.miss.sum()), "bound_g": float(hindsight_bound(mk()).sum())}
    totals["saving_pct"] = 100 * (1 - totals["E_g"] / totals["E_ref_g"])
    totals["bound_pct"] = 100 * (1 - totals["bound_g"] / totals["E_ref_g"])
    return Trace(policy, D, t, days, j, rj, hours, ctx.slot_start[t0:t1], usage, running, queue,
                 co2, co2_ref, ctx.C[t0:t1], dec, totals)


def snapshot(tr, k):
    """State shown at hour index k (the hour starting at tr.times[k]), after that hour's decisions.
    A miss is counted once its deadline has passed with the job unfinished."""
    h = int(tr.hours[k])
    j = tr.jobs
    arrived = j.a <= h
    waiting = arrived & (h < j.start)
    running = (j.start <= h) & (h < j.end)
    q = j[waiting].copy()
    q["slack_h"] = q.s_hat - h                         # hours of HOLD still allowed
    q = q.sort_values(["slack_h", "a"])
    return {"hour": h, "time": tr.times[k], "arrived": int(arrived.sum()), "waiting": int(waiting.sum()),
            "running": int(running.sum()), "finished": int((j.end <= h).sum()),
            "co2_g": float(tr.co2[:k + 1].sum()), "co2_ref_g": float(tr.co2_ref[:k + 1].sum()),
            "misses": int((j.miss & (j.d <= h)).sum()), "overflow": int((j.overflow & (j.start <= h)).sum()),
            "queue": q, "started_now": j[j.start == h],
            "decisions": tr.decisions[tr.decisions.hour == h]}
