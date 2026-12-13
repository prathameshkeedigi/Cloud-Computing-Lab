"""Step 4 tests: RL features leak nothing; the reward equals the simulator's emission accounting."""
import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import data
import forecast
from sim import Sim, run_policy, realised_emission
from policies import POLICIES
from rl_env import featurize, DispatchEnv, action_to_region


@pytest.fixture(scope="module")
def inst():
    C, ss, _ = data.load_carbon()
    te, ce = data.split_slots(ss)
    jobs = data.load_jobs(ss)
    test = data.split(jobs, "test", len(C)).iloc[:600].reset_index(drop=True)
    calib = data.split(jobs, "calib", len(C))
    ratios = (calib.w / calib.w_hat).to_numpy()
    return C, te, ce, test, ratios, jobs


FREE_IDX = [4 * r + 1 for r in range(5)]   # free-capacity features: legitimately reflect past completions


def _feats(sim, variant, drop_free=False):
    seen = []

    def rec(obs, hold_ok, start_ok):
        x, mask, order = featurize(obs, hold_ok, start_ok, variant)
        if drop_free:
            x = np.delete(x, FREE_IDX)
        seen.append((obs.t, obs.job.idx, x.tobytes(), mask.tobytes(), order.tobytes()))
        return POLICIES["greedy_ua"](obs, hold_ok, start_ok)
    run_policy(sim, rec)
    return seen


@pytest.mark.parametrize("variant", ["ua", "point"])
def test_rl_features_ignore_true_runtime(inst, variant):
    C, te, ce, test, ratios, _ = inst
    F, Q = forecast.ridge_conformal(C, te, ce, method="aci")
    j2 = test.copy(); j2["w"] = test.w * np.random.default_rng(5).uniform(0.2, 5.0, len(test))
    # free capacity legitimately reflects completions; unlimited capacity removes that channel
    A = _feats(Sim(C, test, F, Q, ratios, D=170.0, capacity=10**9), variant, drop_free=True)
    B = _feats(Sim(C, j2, F, Q, ratios, D=170.0, capacity=10**9), variant, drop_free=True)
    assert len(A) > 500 and A == B


@pytest.mark.parametrize("variant", ["ua", "point"])
def test_rl_features_ignore_future_carbon(inst, variant):
    C, te, ce, test, ratios, _ = inst
    t0 = int(test.a.iloc[len(test) // 2])
    C2 = C.copy(); C2[t0:] = C2[t0:] * 3.0 + 77.0
    A = _feats(Sim(C, test, *forecast.ridge_conformal(C, te, ce, method="aci"), ratios, D=170.0), variant)
    B = _feats(Sim(C2, test, *forecast.ridge_conformal(C2, te, ce, method="aci"), ratios, D=170.0), variant)
    a = [x for x in A if x[0] <= t0]; b = [x for x in B if x[0] <= t0]
    assert len(a) > 100 and any(x[0] == t0 for x in a) and a == b


def test_reward_matches_simulator(inst):
    """Sum of rewards = -(sum E over env-chosen starts - sum E_ref)/1000, using the simulator's own E."""
    C, te, ce, test, ratios, jobs = inst
    F, Q = forecast.ridge_conformal(C, te, ce, method="aci")
    tr = data.split(jobs, "train", len(C)); tr = tr[tr.a >= forecast.LAGS].reset_index(drop=True)
    env = DispatchEnv(C, tr, F, Q, ratios, "ua", seed=3)
    rng = np.random.default_rng(0)
    for _ in range(2):
        env.reset(); total, chosen, done = 0.0, set(), False
        while not done:
            m = env.action_masks(); a = int(rng.choice(np.flatnonzero(m)))
            reg = action_to_region(a, env.order)
            if reg >= 0:
                chosen.add(env.cur[0].job.idx)
            _, r, done, _, _ = env.step(a); total += r
        res, sim = env.result, env.sim
        idx = np.array(sorted(chosen))
        e_ref = sum(realised_emission(C, sim.jobs[i].a, sim.jobs[i].home, sim._w[i], sim.jobs[i].p_kw) for i in idx)
        assert np.isclose(total, -(res["E"][idx].sum() - e_ref) / 1000.0, rtol=1e-9, atol=1e-9)
