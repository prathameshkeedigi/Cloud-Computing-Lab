"""Discrete-time (1 h) simulator for carbon-aware temporal + spatial dispatch of batch jobs.

Information split (the core rule of this project):
  PUBLIC (policies see it, through Obs only): job arrival a, deadline d, runtime estimate w_hat,
         processors, home region, latest safe start s_hat; past carbon C[:t]; forecasts F[t], widths Q[t];
         free capacity; runtime-ratio samples from an EARLIER period (calibration jobs).
  HIDDEN (only the simulator uses it): true runtime w; carbon C[t:] (present and future).

Decision: at each slot t, for each waiting job (FIFO by arrival): HOLD, or START in region m.
A started job runs to completion in m (no migration).

Safety layer (applies to every policy):
  s_hat = floor(d - Q_beta * w_hat), Q_beta = conformal (1-beta) quantile of w/w_hat on calibration jobs.
  HOLD is masked at t >= s_hat. START m is masked if m lacks free processors.
  If HOLD is masked and no region has capacity, the job starts at home anyway (counted as overflow).
Realised emissions of job i started at s in m:
  E_i = p_i * sum_k clip(w_i - k, 0, 1) * C[s + k, m]  +  D * 1[m != home_i]      (gCO2)
"""
from dataclasses import dataclass
import math
import numpy as np

HOLD = -1


@dataclass(frozen=True)
class JobPublic:
    idx: int
    a: int
    d: int
    w_hat: float
    procs: int
    home: int
    s_hat: int
    p_kw: float


@dataclass
class Obs:
    t: int
    job: JobPublic
    F: np.ndarray        # (H, R) forecast for slots t..t+H-1
    Q: np.ndarray        # (H, R) band half-widths
    C_past: np.ndarray   # (L, R) last L observed slots, ending at t-1
    free: np.ndarray     # (R,) free processors
    ratios: np.ndarray   # runtime ratio samples w/w_hat (public, calibration period)
    D: float             # transfer cost gCO2 (public parameter)


def conformal_quantile(x, level):
    """ceil((n+1)*level)-th smallest of x (split-conformal quantile). Returns inf if n too small."""
    x = np.sort(np.asarray(x))
    n = len(x)
    k = math.ceil((n + 1) * level)
    return np.inf if k > n else float(x[k - 1])


def overlap(w, n):
    """Fraction of each slot k = 0..n-1 that a job of length w hours occupies."""
    return np.clip(w - np.arange(n), 0.0, 1.0)


def realised_emission(C, s, m, w, p_kw):
    n = int(math.ceil(w))
    return p_kw * float(np.dot(overlap(w, n), C[s:s + n, m]))


class Sim:
    def __init__(self, C, jobs, F, Q, ratios_calib, beta=0.05, D=0.0, capacity=128, p_proc=0.1,
                 past_len=168):
        self._C = C                                   # hidden beyond t
        self._w = jobs["w"].to_numpy(float)           # hidden
        self.F, self.Q = F, Q
        self.ratios = np.asarray(ratios_calib, float)
        self.Qb = conformal_quantile(self.ratios, 1 - beta)
        self.D, self.cap, self.past_len = D, capacity, past_len
        self.R = C.shape[1]
        a = jobs["a"].to_numpy(int); d = jobs["d"].to_numpy(int)
        wh = jobs["w_hat"].to_numpy(float)
        s_hat = np.floor(d - self.Qb * wh).astype(int)
        self.jobs = [JobPublic(i, int(a[i]), int(d[i]), float(wh[i]), int(jobs["procs"].iat[i]),
                               int(jobs["home"].iat[i]), int(s_hat[i]),
                               p_proc * int(jobs["procs"].iat[i])) for i in range(len(jobs))]

    # ---- public view -------------------------------------------------------------------------
    def _obs(self, t, j, free):
        return Obs(t, j, self.F[t], self.Q[t], self._C[max(0, t - self.past_len):t].copy(), free.copy(),
                   self.ratios, self.D)

    def _mask(self, t, j, free):
        start_ok = free >= j.procs
        hold_ok = t < j.s_hat
        return hold_ok, start_ok

    # ---- episode as a generator: yields (obs, hold_ok, start_ok), receives action ---------------
    def episode(self):
        order = sorted(range(len(self.jobs)), key=lambda i: (self.jobs[i].a, i))
        nxt, queue = 0, []
        free = np.full(self.R, self.cap, dtype=int)
        running = []                                  # (end_slot, region, procs)
        res = {"start": np.full(len(self.jobs), -1), "region": np.full(len(self.jobs), -1),
               "E": np.zeros(len(self.jobs)), "miss": np.zeros(len(self.jobs), bool),
               "overflow": 0, "forced": 0}
        t = self.jobs[order[0]].a if order else 0
        while nxt < len(order) or queue:
            still = []
            for (e, m, p) in running:
                if e <= t:
                    free[m] += p
                else:
                    still.append((e, m, p))
            running = still
            while nxt < len(order) and self.jobs[order[nxt]].a <= t:
                queue.append(order[nxt]); nxt += 1
            waiting = []
            for i in queue:
                j = self.jobs[i]
                hold_ok, start_ok = self._mask(t, j, free)
                if not hold_ok and not start_ok.any():
                    m = j.home; res["overflow"] += 1
                else:
                    act = yield self._obs(t, j, free), hold_ok, start_ok
                    if act == HOLD and hold_ok:
                        waiting.append(i); continue
                    if act == HOLD or not start_ok[act]:
                        raise ValueError(f"illegal action {act} at t={t} for job {i}")
                    m = act
                    res["forced"] += int(not hold_ok)
                w = self._w[i]
                res["start"][i], res["region"][i] = t, m
                res["E"][i] = realised_emission(self._C, t, m, w, j.p_kw) + (self.D if m != j.home else 0.0)
                res["miss"][i] = t + w > j.d + 1e-9
                free[m] -= j.procs
                running.append((t + int(math.ceil(w)), m, j.procs))
            queue = waiting
            t += 1
        return res


def run_policy(sim, policy):
    gen = sim.episode()
    try:
        obs, hold_ok, start_ok = next(gen)
        while True:
            obs, hold_ok, start_ok = gen.send(policy(obs, hold_ok, start_ok))
    except StopIteration as e:
        return e.value


def hindsight_bound(sim):
    """Per job: min over m and s in [a, max(a, s_hat)] of the TRUE emission (+D off home).
    Capacity is ignored (relaxation), so the sum is <= the emissions of every policy run in sim.
    LABELLED UPPER BOUND ON SAVINGS: uses hidden values; never a policy."""
    tot = np.zeros(len(sim.jobs))
    for j in sim.jobs:
        w = sim._w[j.idx]
        n = int(math.ceil(w)); ov = overlap(w, n)
        best = np.inf
        for s in range(j.a, max(j.a, j.s_hat) + 1):
            e = j.p_kw * (ov @ sim._C[s:s + n]) + np.where(np.arange(sim.R) != j.home, sim.D, 0.0)
            best = min(best, e.min())
        tot[j.idx] = best
    return tot
