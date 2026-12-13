"""RL environment (step 4): MaskablePPO dispatcher on top of Sim.episode.

Observation = featurize(obs, ...) built ONLY from the public Obs object (already leak-tested), so the
agent cannot see true runtimes or present/future carbon.
Actions are region-agnostic (G-C): 0 = HOLD, j = 1..K = START in the region ranked j-th by estimated
start-now cost. Mask = Sim's safety mask (HOLD masked at t >= s_hat) and capacity mask.
Reward on START of job i: -(E_i - E_i^ref) / 1000, where E_i = realised gCO2 (+D off home) and
E_i^ref = realised gCO2 of the same job started at home at its arrival slot. E_i^ref does not depend
on the policy, so the sum of rewards = -(total gCO2) + constant: the objective is unchanged; centring
removes the bias that discounting would otherwise give towards holding.

Variants: "point" (forecast F, runtime w_hat) and "ua" (band F + Q, expected overlap from calibration
ratios, identity P1).
"""
import math
import numpy as np
import gymnasium as gym
from gymnasium import spaces

from sim import Sim, HOLD, overlap, realised_emission
from policies import expected_overlap, _carbon_path

K = 5                 # action slots for regions (max regions)
N_FEAT = 4 * K + 10
SCALE = 500.0         # g/kWh scale for intensities


def featurize(obs, hold_ok, start_ok, variant):
    j = obs.job
    H, R = obs.F.shape
    if variant == "ua":
        wts = expected_overlap(j.w_hat, obs.ratios); Fv = obs.F + obs.Q
    else:
        wts = overlap(j.w_hat, max(1, math.ceil(j.w_hat))); Fv = obs.F
    energy = j.p_kw * wts.sum()
    off = np.where(np.arange(R) != j.home, obs.D, 0.0)
    last = min(j.s_hat, obs.t + H - 1) - obs.t if hold_ok else 0
    best_f, best_ds = np.inf, 0
    for ds in range(0, max(0, last) + 1):
        c = (j.p_kw * (wts @ _carbon_path(Fv[ds:], len(wts))) + off) / energy / SCALE
        if ds == 0:
            now = c
        elif c.min() < best_f:
            best_f, best_ds = c.min(), ds
    order = np.argsort(now, kind="stable")
    x = np.zeros(N_FEAT, dtype=np.float32)
    for r, m in enumerate(order):
        x[4 * r:4 * r + 4] = [now[m], obs.free[m] / 128.0, float(m == j.home), float(start_ok[m])]
    g = 4 * K
    slack = j.s_hat - obs.t
    unc = (obs.Q[:, j.home].mean() / max(obs.F[:, j.home].mean(), 1.0)) if variant == "ua" else 0.0
    x[g:g + 10] = [np.clip(slack, -1, 24) / 24.0, float(hold_ok),
                   (best_f if np.isfinite(best_f) else now.min()), best_ds / 24.0,
                   min(j.w_hat / 24.0, 2.0), j.procs / 128.0, obs.D / SCALE,
                   math.sin(2 * math.pi * (obs.t % 24) / 24), math.cos(2 * math.pi * (obs.t % 24) / 24),
                   unc]
    mask = np.zeros(K + 1, dtype=bool)
    mask[0] = hold_ok
    for r, m in enumerate(order):
        mask[1 + r] = start_ok[m]
    return x, mask, order


def action_to_region(a, order):
    return HOLD if a == 0 else int(order[a - 1])


class DispatchEnv(gym.Env):
    """One episode = jobs arriving in a random 7-day window of the training period (stated).
    Each episode starts with empty regions (stated simplification)."""

    def __init__(self, C, jobs, F, Q, ratios, variant, D_choices=(0.0, 170.0, 510.0), week=168,
                 capacity=128, seed=0):
        super().__init__()
        self.C, self.jobs, self.F, self.Q, self.ratios = C, jobs, F, Q, ratios
        self.variant, self.D_choices, self.week, self.cap = variant, D_choices, week, capacity
        self.rng = np.random.default_rng(seed)
        self.observation_space = spaces.Box(-np.inf, np.inf, (N_FEAT,), np.float32)
        self.action_space = spaces.Discrete(K + 1)
        self.a_lo, self.a_hi = int(jobs.a.min()), int(jobs.a.max()) - week

    def _advance(self, act):
        try:
            item = self.gen.send(act) if act is not None else next(self.gen)
        except StopIteration as e:
            self.result = e.value                      # simulator's own accounting (for tests)
            return True
        self.cur = item
        obs, hold_ok, start_ok = item
        self.x, self.mask, self.order = featurize(obs, hold_ok, start_ok, self.variant)
        return False

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        while True:
            a0 = int(self.rng.integers(self.a_lo, self.a_hi))
            sub = self.jobs[(self.jobs.a >= a0) & (self.jobs.a < a0 + self.week)].reset_index(drop=True)
            if len(sub) > 0:
                break
        D = float(self.rng.choice(self.D_choices))
        self.sim = Sim(self.C, sub, self.F, self.Q, self.ratios, D=D, capacity=self.cap)
        self.gen = self.sim.episode()
        self._advance(None)
        return self.x, {}

    def action_masks(self):
        return self.mask

    def step(self, a):
        obs = self.cur[0]
        m = action_to_region(int(a), self.order)
        reward = 0.0
        if m != HOLD:
            j = obs.job
            w = self.sim._w[j.idx]                     # reward only (environment side), never observed
            E = realised_emission(self.C, obs.t, m, w, j.p_kw) + (self.sim.D if m != j.home else 0.0)
            E_ref = realised_emission(self.C, j.a, j.home, w, j.p_kw)
            reward = -(E - E_ref) / 1000.0
        done = self._advance(m)
        return self.x, reward, done, False, {}


def make_rl_policy(model, variant):
    """Policy function (obs, hold_ok, start_ok) -> action for run_policy, same interface as baselines."""
    def pol(obs, hold_ok, start_ok):
        x, mask, order = featurize(obs, hold_ok, start_ok, variant)
        a, _ = model.predict(x, action_masks=mask, deterministic=True)
        return action_to_region(int(a), order)
    return pol
