"""R11: every component shows the same hour and the same numbers.

For every policy and every hour of a scenario, the KPI tiles, region cards, job queue, started
list and both charts are built exactly as app.py builds them, and must agree with each other and with
the simulator snapshot. A change in one component that is not matched in the others fails here."""
import math
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

DASH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DASH))
import backend as be
import components as cp

SCENARIOS = {"quiet": ("2024-11-04", 2), "busy": ("2024-12-22", 1)}   # busy: up to 157 jobs waiting, 206 forced starts
D = 170.0


@pytest.fixture(scope="module")
def traces():
    ctx = be.load_context()
    return {(sc, p): be.build_trace(ctx, p, D, *SCENARIOS[sc]) for sc in SCENARIOS for p in be.POLICY_CHOICES}


def attrs(html, name):
    return [float(v) for v in re.findall(rf'{name}="([-0-9.eE+]+)"', html)]


def kpi(html, key):
    v = re.findall(rf'data-kpi="{key}" data-v="([^"]+)"', html)
    assert len(v) == 1, (key, v)
    return v[0]


def check_hour(tr, k):
    s = be.snapshot(tr, k)
    K = cp.kpi_tiles(s, tr, k)
    N = cp.region_cards(tr, k, s)
    Qp = cp.queue_panel(s, tr)
    Sp = cp.started_panel(s)

    # KPI tiles = snapshot
    for key in ["arrived", "waiting", "running", "finished", "misses", "overflow"]:
        assert int(kpi(K, key)) == s[key], key
    assert math.isclose(float(kpi(K, "co2_g")), s["co2_g"], rel_tol=1e-9, abs_tol=1e-9)
    assert math.isclose(float(kpi(K, "co2_ref_g")), s["co2_ref_g"], rel_tol=1e-9, abs_tol=1e-9)
    assert kpi(K, "time") == str(s["time"])

    # region cards agree with KPI tiles and with the trace
    run, used, started, carbon = (attrs(N, n) for n in ["data-running", "data-used", "data-started", "data-carbon"])
    assert len(run) == len(used) == len(started) == len(carbon) == 5
    assert sum(run) == s["running"]
    np.testing.assert_array_equal(used, tr.usage[k]); np.testing.assert_array_equal(run, tr.running[k])
    np.testing.assert_allclose(carbon, tr.carbon[k])
    assert N.count("Cleanest now") == 1
    clean = re.search(r'data-region="(\w+)"[^>]*>(?:(?!data-region).)*Cleanest now', N, flags=re.S).group(1)
    assert clean == be.REGIONS[int(np.argmin(tr.carbon[k]))]

    # job queue agrees with the KPI "Waiting" tile
    assert attrs(Qp, "data-count") == [s["waiting"]]
    shown = Qp.count('class="job"')
    assert shown == min(s["waiting"], cp.QUEUE_SHOWN)
    more = re.findall(r"\+ (\d+) more waiting", Qp)
    assert (int(more[0]) if more else 0) == s["waiting"] - shown

    # started list agrees with the region cards
    assert attrs(Sp, "data-count") == [len(s["started_now"])] == [sum(started)]
    assert Sp.count('class="job"') == len(s["started_now"])
    return s


@pytest.mark.parametrize("sc", list(SCENARIOS))
@pytest.mark.parametrize("policy", list(be.POLICY_CHOICES))
def test_r11_html_components_agree_every_hour(traces, sc, policy):
    tr = traces[(sc, policy)]
    prev = None
    for k in range(len(tr.hours)):
        s = check_hour(tr, k)
        if prev is not None:                       # time moves forward consistently
            assert s["arrived"] >= prev["arrived"] and s["finished"] >= prev["finished"]
            assert s["co2_g"] >= prev["co2_g"] - 1e-9
        prev = s


@pytest.mark.parametrize("sc", list(SCENARIOS))
@pytest.mark.parametrize("policy", list(be.POLICY_CHOICES))
def test_r11_charts_agree_with_tiles(traces, sc, policy):
    tr = traces[(sc, policy)]
    n = len(tr.hours)
    for k in sorted({0, 1, n // 3, n // 2, n - 2, n - 1}):
        s = be.snapshot(tr, k)
        cc = cp.carbon_chart(tr, k)
        past, cursor = cc.layer[0].data, cc.layer[-1].data
        assert pd.Timestamp(cursor.time.iat[0]) == s["time"]
        assert pd.Timestamp(past.time.max()) == s["time"]          # solid lines end at the cursor
        last = past[past.time == past.time.max()].set_index("Region").g
        np.testing.assert_allclose(last[be.REGIONS].to_numpy(), tr.carbon[k])   # = region cards

        co = cp.co2_chart(tr, k)
        lines, cur = co.layer[0].data, co.layer[-1].data
        assert pd.Timestamp(cur.time.iat[0]) == s["time"]
        end = lines[lines.time == lines.time.max()].set_index("Series").kg
        assert pd.Timestamp(lines.time.max()) == s["time"]
        assert math.isclose(end["place_now (reference)"] * 1000, s["co2_ref_g"], rel_tol=1e-9, abs_tol=1e-6)
        pol = [x for x in end.index if x != "place_now (reference)"][0]
        assert math.isclose(end[pol] * 1000, s["co2_g"], rel_tol=1e-9, abs_tol=1e-6)   # = CO2 tile


def test_r11_busy_scenario_exercises_long_queue(traces):
    """Guard: the busy scenario must really overflow the 30-job queue view, else MU2-type bugs go unseen."""
    assert max(t.queue.max() for (sc, _), t in traces.items() if sc == "busy") > cp.QUEUE_SHOWN
    assert any(t.totals["forced"] > 0 for (sc, _), t in traces.items() if sc == "busy")
