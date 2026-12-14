"""Acceptance tests R1-R5, R9 for the dashboard back end (docs/dashboard_requirements.md).
Written before dashboard/backend.py and dashboard/evidence.py (TDD)."""
import math
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

DASH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DASH))
import backend as tr
import evidence
from sim import Sim, run_policy, Obs

START, DAYS, D = "2024-11-04", 2, 170.0


@pytest.fixture(scope="module")
def ctx():
    return tr.load_context()


@pytest.fixture(scope="module")
def traces(ctx):
    return {p: tr.build_trace(ctx, p, D, START, DAYS) for p in tr.POLICY_CHOICES}


def _plain(ctx, policy, D_=D, start=START, days=DAYS):
    jobs = tr.window_jobs(ctx, start, days)
    sim = Sim(ctx.C, jobs, ctx.F, ctx.Q, ctx.ratios, D=D_)
    return run_policy(sim, tr.get_policy(policy)), jobs


@pytest.mark.parametrize("policy", list(tr.POLICY_CHOICES))
def test_r1_replay_equals_run_policy(ctx, traces, policy):
    res, jobs = _plain(ctx, policy)
    t = traces[policy]
    assert len(t.jobs) == len(jobs) > 0
    np.testing.assert_array_equal(t.jobs.start.to_numpy(), res["start"])
    np.testing.assert_array_equal(t.jobs.region.to_numpy(), res["region"])
    np.testing.assert_allclose(t.jobs.E_g.to_numpy(), res["E"])
    assert t.totals["overflow"] == res["overflow"] and t.totals["forced"] == res["forced"]
    ref, _ = _plain(ctx, "place_now")
    np.testing.assert_allclose(t.ref_jobs.E_g.to_numpy(), ref["E"])


def test_r2_logger_is_transparent(ctx):
    jobs = tr.window_jobs(ctx, START, DAYS)
    seen = {"plain": [], "logged": []}

    def spy(key):
        def pol(obs, hold_ok, start_ok):
            assert type(obs) is Obs
            seen[key].append((obs.t, obs.job.idx, bool(hold_ok), tuple(start_ok), obs.F.tobytes(),
                              obs.Q.tobytes(), obs.free.tobytes(), obs.C_past.tobytes()))
            return tr.get_policy("greedy_ua")(obs, hold_ok, start_ok)
        return pol

    run_policy(Sim(ctx.C, jobs, ctx.F, ctx.Q, ctx.ratios, D=D), spy("plain"))
    res, log = tr.replay(Sim(ctx.C, jobs, ctx.F, ctx.Q, ctx.ratios, D=D), spy("logged"))
    assert seen["plain"] == seen["logged"]
    assert len(log) == len(seen["logged"])


def test_r3_capacity(traces):
    for p, t in traces.items():
        over_hours = set(t.jobs.loc[t.jobs.overflow, "start"])
        for k in range(len(t.hours)):
            if t.hours[k] in over_hours:
                continue
            assert (t.usage[k] <= 128).all(), (p, t.hours[k])


def test_r3_start_window(traces):
    for t in traces.values():
        j = t.jobs
        assert (j.start >= j.a).all()
        assert (j.start <= np.maximum(j.a, j.s_hat)).all()
        assert (j.start >= 0).all() and j.index.is_unique


def test_r3_queue(traces):
    for t in traces.values():
        j = t.jobs
        for k, h in enumerate(t.hours):
            assert t.queue[k] == int(((j.a <= h) & (h < j.start)).sum())


def test_r3_running(traces):
    for t in traces.values():
        j = t.jobs
        for k, h in enumerate(t.hours):
            on = (j.start <= h) & (h < j.end)
            for m in range(5):
                assert t.running[k, m] == int((on & (j.region == m)).sum())
                assert t.usage[k, m] == int(j.procs[on & (j.region == m)].sum())


def test_r4_hourly_co2_sums(traces):
    for t in traces.values():
        assert math.isclose(t.co2.sum(), t.jobs.E_g.sum(), rel_tol=1e-9)
        assert math.isclose(t.co2_ref.sum(), t.ref_jobs.E_g.sum(), rel_tol=1e-9)
        assert (t.co2 >= 0).all()


def test_r4_bound_below_every_policy(traces):
    for t in traces.values():
        assert t.totals["bound_g"] <= t.jobs.E_g.sum() + 1e-6


@pytest.mark.parametrize("args", [
    ("no_such_policy", 170.0, START, 2),
    ("greedy_ua", 100.0, START, 2),
    ("greedy_ua", 170.0, "2024-10-20", 2),     # calibration period, not test
    ("greedy_ua", 170.0, "2024-12-30", 3),     # runs past the end of the test period
    ("greedy_ua", 170.0, START, 0),
    ("greedy_ua", 170.0, START, 8),
    ("greedy_ua", 170.0, "not a date", 2),
])
def test_r5_validation(ctx, args):
    with pytest.raises(ValueError):
        tr.build_trace(ctx, *args)


def test_r9_evidence_matches_csv():
    root = DASH.parent / "solution/results"
    b = pd.read_csv(root / "baselines_aci.csv")
    tab = evidence.savings_table()
    for _, r in b.iterrows():
        got = tab.loc[(tab.policy == r.policy) & (tab.D_g == r.D_g), "saving_%"]
        assert len(got) == 1 and math.isclose(got.iat[0], r["saving_vs_place_now_%"], abs_tol=1e-9)
    s = pd.read_csv(root / "rl/rl_summary.csv")
    for _, r in s.iterrows():
        got = tab.loc[(tab.policy == f"RL-{r.variant} (mean of 3 seeds)") & (tab.D_g == r.D_g)]
        assert len(got) == 1
        assert math.isclose(got["saving_%"].iat[0], r["mean"], abs_tol=1e-9)
        assert math.isclose(got["std_%"].iat[0], r["std"], abs_tol=1e-9)
    cov = evidence.coverage_by_region()
    a = pd.read_csv(root / "step3_aci_coverage.csv")
    for reg, g in a.groupby("region"):
        assert math.isclose(cov.loc[reg], g.coverage.mean(), abs_tol=1e-9)
    # headline numbers quoted in docs/solution_approach.md
    pick = lambda p, d: round(tab.loc[(tab.policy == p) & (tab.D_g == d), "saving_%"].iat[0], 2)
    assert pick("greedy_ua", 510.0) == 6.67 and pick("greedy_ua", 0.0) == 2.01


def test_r6_snapshot_counts(traces):
    """KPI tiles: arrived = waiting + running + finished at every hour; last hour shows the totals."""
    for t in traces.values():
        j = t.jobs
        for k in range(len(t.hours)):
            s = tr.snapshot(t, k)
            assert s["arrived"] == s["waiting"] + s["running"] + s["finished"]
            assert s["waiting"] == t.queue[k] == len(s["queue"])
            assert s["running"] == t.running[k].sum()
            assert set(s["started_now"].index) == set(j.index[j.start == t.hours[k]])
            assert (s["queue"].slack_h >= 1).all()          # a waiting job still has HOLD allowed
        last = tr.snapshot(t, len(t.hours) - 1)
        assert last["arrived"] == len(j) and math.isclose(last["co2_g"], j.E_g.sum(), rel_tol=1e-9)
        assert math.isclose(last["co2_ref_g"], t.ref_jobs.E_g.sum(), rel_tol=1e-9)
        assert last["misses"] == int(j.miss.sum()) and last["overflow"] == int(j.overflow.sum())
