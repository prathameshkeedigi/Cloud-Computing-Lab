"""Acceptance tests R6, R8, R10 for the Streamlit front end (docs/dashboard_requirements.md).
Uses Streamlit's own headless test runner (AppTest); written before dashboard/app.py (TDD)."""
import re
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

DASH = Path(__file__).resolve().parents[1]
APP = str(DASH / "app.py")
REGIONS = ["CISO", "ERCO", "ISNE", "NYIS", "TVA"]


@pytest.fixture(scope="module")
def at():
    a = AppTest.from_file(APP, default_timeout=300)
    a.run()
    assert not a.exception, a.exception
    return a


def _html(a):
    return "\n".join(m.value for m in a.markdown)


def test_r6_sections_present(at):
    html = _html(at)
    for r in REGIONS:
        assert f'data-region="{r}"' in html                       # region card per region
    for label in ["Arrived", "Waiting", "Running", "Finished", "CO₂ so far", "Saving vs place_now",
                  "Deadline misses", "Overflow starts"]:
        assert label in html, label
    assert 'class="queue' in html                                  # job queue panel
    assert "capacity" in html.lower()
    keys = {w.key for w in at.slider} | {w.key for w in at.button} | {w.key for w in at.selectbox}
    for k in ["hour", "back", "fwd", "play", "policy", "D"]:
        assert k in keys, k
    assert len(at.tabs) >= 2                                       # Live replay + Evidence
    assert any("greedy_ua" in str(df.value.to_string()) for df in at.dataframe)  # evidence table


def test_r6_step_forward_and_back(at):
    h0 = at.session_state["hour"]
    at.button(key="fwd").click().run()
    assert not at.exception
    assert at.session_state["hour"] == h0 + 1
    at.button(key="back").click().run()
    assert at.session_state["hour"] == h0


def test_r6_slider_moves_state(at):
    lo, hi = at.slider(key="hour").min, at.slider(key="hour").max
    at.slider(key="hour").set_value(hi).run()
    assert not at.exception
    assert "Finished" in _html(at)
    at.slider(key="hour").set_value(lo).run()
    assert not at.exception


@pytest.mark.parametrize("policy", ["rl_ua_s0", "place_now"])
def test_r6_change_policy_runs(policy):
    a = AppTest.from_file(APP, default_timeout=300)
    a.run()
    a.selectbox(key="policy").set_value(policy)
    a.button(key="run").click().run()
    assert not a.exception, a.exception
    assert a.session_state["scenario"]["policy"] == policy


def test_r8_no_external_urls():
    for f in list(DASH.glob("*.py")) + list(DASH.glob("*.css")) + list(DASH.glob(".streamlit/*.toml")):
        txt = f.read_text(encoding="utf-8")
        assert not re.search(r"https?://", txt), f
        assert "@import" not in txt, f
    cfg = (DASH / ".streamlit/config.toml").read_text(encoding="utf-8")
    assert re.search(r"gatherUsageStats\s*=\s*false", cfg)


def test_r10_status_has_text(at):
    html = _html(at)
    badges = re.findall(r'<span class="badge[^"]*"[^>]*>(.*?)</span>', html, flags=re.S)
    assert badges, "no status badges rendered"
    for b in badges:
        text = re.sub(r"<[^>]+>", "", b)
        assert re.search(r"[A-Za-z]{3,}", text), b                 # a word, not colour or icon alone


def test_r11_rendered_page_matches_simulator(at):
    """End to end: what the running app shows at an hour equals the simulator snapshot at that hour."""
    import sys
    sys.path.insert(0, str(DASH))
    import backend as be
    sc = at.session_state["scenario"]
    tr = be.build_trace(be.load_context(), sc["policy"], sc["D"], sc["start"], sc["days"])
    for k in [0, 7, len(tr.hours) // 2, len(tr.hours) - 1]:
        at.slider(key="hour").set_value(k).run()
        assert not at.exception
        html = _html(at)
        s = be.snapshot(tr, k)
        for key in ["arrived", "waiting", "running", "finished", "misses", "overflow"]:
            assert re.search(rf'data-kpi="{key}" data-v="{s[key]}"', html), (k, key)
        run = [int(v) for v in re.findall(r'data-running="(\d+)"', html)]
        assert sum(run) == s["running"]
        assert re.search(rf'<div class="panel-head" data-count="{s["waiting"]}">', html)


def test_r6_scenario_from_url():
    """?policy=..&D=..&start=..&days=.. opens that scenario; a bad value is refused with a message."""
    a = AppTest.from_file(APP, default_timeout=300)
    a.query_params.update({"policy": "threshold_home", "D": "510", "start": "2024-12-22", "days": "1"})
    a.run()
    assert not a.exception
    assert a.session_state["scenario"] == {"policy": "threshold_home", "D": 510.0, "start": "2024-12-22", "days": 1}
    b = AppTest.from_file(APP, default_timeout=300)
    b.query_params.update({"start": "2024-10-01"})
    b.run()
    assert not b.exception
    assert b.session_state["scenario"]["start"] == "2024-11-04"          # default kept
    assert any("URL" in e.value for e in b.error)


# R12: Kubernetes words would suggest Kubernetes was used; the project is a simulation and does not use it.
# "Node.js" (the JavaScript runtime for the optional layout check) is allowed in the README.
K8S = re.compile(r"kubernetes|k8s|\bpods?\b|\bnodes?\b|\btaint(?:s|ed)?\b|noschedule", re.I)
ALLOWED = re.compile(r"Node\.js|\bnode tests\\layout_check\.js", re.I)


def _k8s_hits(text):
    return K8S.findall(ALLOWED.sub("", text))


def test_r12_no_kubernetes_terms(at):
    shown = [_html(at)] + [df.value.to_string() for df in at.dataframe] + [t.label for t in at.tabs]
    shown += [w.label for w in list(at.slider) + list(at.selectbox) + list(at.button)]
    assert not _k8s_hits("\n".join(shown)), _k8s_hits("\n".join(shown))
    for f in [*DASH.glob("*.py"), DASH / "style.css", DASH / "README.md"]:
        hits = _k8s_hits(f.read_text(encoding="utf-8"))
        assert not hits, (f.name, hits)
