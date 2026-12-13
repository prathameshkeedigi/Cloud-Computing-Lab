"""Carbon-aware scheduler: live replay dashboard (Streamlit).

Start (from this folder, so .streamlit/config.toml is picked up):  streamlit run app.py
Requirements and tests: docs/dashboard_requirements.md, dashboard/tests/.
Every number on screen comes from backend.py (the real simulator) or evidence.py (result CSV files).
"""
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

DASH = Path(__file__).resolve().parent
if str(DASH) not in sys.path:
    sys.path.insert(0, str(DASH))
import backend as be     # noqa: E402
import evidence as ev    # noqa: E402

from components import (REGIONS, badge, fmt_kg, region_legend, kpi_tiles, node_cards, queue_panel,  # noqa: E402
                        started_panel, carbon_chart, co2_chart, esc)
DEFAULT = {"policy": "greedy_ua", "D": 170.0, "start": "2024-11-04", "days": 3}

st.set_page_config(page_title="Carbon-aware scheduler · live replay", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(f"<style>{(DASH / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


# ---- data (cached) -----------------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading carbon data, jobs and forecasts (first start only, about 20 s)…")
def context():
    return be.load_context()


@st.cache_resource(max_entries=24, show_spinner="Replaying the simulator for this scenario…")
def get_trace(policy, D, start, days):
    return be.build_trace(context(), policy, D, start, days)


# ---- state -------------------------------------------------------------------------------------------
ss = st.session_state


def scenario_from_url():
    """First load only: ?policy=..&D=..&start=YYYY-MM-DD&days=.. opens that scenario (validated)."""
    q = st.query_params
    if not any(k in q for k in DEFAULT):
        return dict(DEFAULT), None
    try:
        new = {"policy": q.get("policy", DEFAULT["policy"]), "D": float(q.get("D", DEFAULT["D"])),
               "start": q.get("start", DEFAULT["start"]), "days": int(q.get("days", DEFAULT["days"]))}
        new["start"] = be.validate(new["policy"], new["D"], new["start"], new["days"]).date().isoformat()
        return new, None
    except ValueError as e:
        return dict(DEFAULT), f"URL scenario ignored ({e}); showing the default scenario."


if "scenario" not in ss:
    ss.scenario, ss.url_error = scenario_from_url()
ss.setdefault("hour", 0)
ss.setdefault("playing", False)
ss.setdefault("speed", 1)
ss.setdefault("form_error", None)
for k in ("policy", "D", "days"):
    ss.setdefault(k, ss.scenario[k])
ss.setdefault("start", dt.date.fromisoformat(ss.scenario["start"]))


def apply_scenario():
    new = {"policy": ss.policy, "D": float(ss.D), "start": ss.start.isoformat(), "days": int(ss.days)}
    try:
        be.validate(new["policy"], new["D"], new["start"], new["days"])
    except ValueError as e:
        ss.form_error = str(e)
        return
    ss.form_error = None
    ss.scenario, ss.hour, ss.playing = new, 0, False


def step(delta):
    ss.playing = False
    ss.hour = int(np.clip(ss.hour + delta, 0, ss.n_hours - 1))


def toggle_play():
    if not ss.playing and ss.hour >= ss.n_hours - 1:
        ss.hour = 0
    ss.playing = not ss.playing


def section(title, note=""):
    st.markdown(f'<div class="sec"><div class="sec-t">{esc(title)}</div><span>{esc(note)}</span></div>',
                unsafe_allow_html=True)


# ---- page --------------------------------------------------------------------------------------------
st.markdown("""
<div class="app-head">
  <div><div class="h1">Carbon-aware cloud scheduler · live replay</div>
  <p>Jobs are pods, regions are nodes, and the deadline safety mask is a taint. Each frame is the
  real simulator running the chosen policy.</p></div>
  <div class="meta"><span class="chip">Test period · Nov–Dec 2024</span><span class="chip">5 US grid regions</span>
  <span class="chip">SDSC-SP2 job trace</span><span class="chip">Forecast · ridge + ACI bands</span></div>
</div>""", unsafe_allow_html=True)

tab_live, tab_ev, tab_rules = st.tabs(["Live replay", "Evidence · full test period", "Rules and mapping"])

with tab_live:
    with st.form("scenario_form", border=False):
        c = st.columns([3.4, 1.6, 1.5, 1.0, 1.2], vertical_alignment="bottom", gap="medium")
        c[0].selectbox("Policy", list(be.POLICY_CHOICES), key="policy",
                       format_func=lambda p: be.POLICY_CHOICES[p])
        c[1].selectbox("Transfer cost D (per moved job)", be.D_CHOICES, key="D",
                       format_func=lambda d: f"{d:.0f} g CO₂")
        c[2].date_input("Window start", key="start", min_value=dt.date(2024, 11, 1),
                        max_value=dt.date(2024, 12, 31), format="YYYY-MM-DD")
        c[3].number_input("Days (1–7)", min_value=1, max_value=be.MAX_DAYS, step=1, key="days")
        c[4].form_submit_button("Run replay", key="run", type="primary", on_click=apply_scenario, width="stretch")
    if ss.get("url_error"):
        st.error(ss.url_error, icon="⚠️")
    if ss.form_error:
        st.error(f"Scenario not run: {ss.form_error}", icon="⚠️")

    sc = ss.scenario
    try:
        tr = get_trace(sc["policy"], sc["D"], sc["start"], sc["days"])
    except ValueError as e:
        st.error(f"Scenario not run: {e}", icon="⚠️")
        st.stop()
    ss.n_hours = len(tr.hours)
    ss.hour = int(np.clip(ss.hour, 0, ss.n_hours - 1))

    def live_view(mode_playing):
        if ss.playing != mode_playing:           # play / pause pressed: restart with the new timer
            st.rerun()
        n = ss.n_hours
        if ss.playing:
            ss.hour = min(n - 1, ss.hour + int(ss.speed))
            if ss.hour >= n - 1:
                ss.playing = False
        p = st.columns([0.9, 1.1, 0.9, 1.5, 7.6], vertical_alignment="bottom", gap="small")
        p[0].button("◀  1 h", key="back", on_click=step, args=(-1,), width="stretch")
        p[1].button("Pause" if ss.playing else "Play", key="play", on_click=toggle_play, type="primary",
                    icon=":material/pause:" if ss.playing else ":material/play_arrow:", width="stretch")
        p[2].button("1 h  ▶", key="fwd", on_click=step, args=(1,), width="stretch")
        p[3].selectbox("Speed", [1, 2, 4, 8], key="speed", format_func=lambda v: f"{v} h per tick")
        p[4].slider("Simulation hour (drag to jump)", 0, n - 1, key="hour")
        k = ss.hour
        s = be.snapshot(tr, k)

        st.markdown(kpi_tiles(s, tr, k), unsafe_allow_html=True)
        section("Regions (nodes)", "Observed carbon intensity in this hour · capacity 128 CPUs per region")
        st.markdown(node_cards(tr, k, s), unsafe_allow_html=True)

        left, right = st.columns([2.05, 1], gap="medium")
        with left:
            section("Carbon intensity by region", "Faded part = after the cursor, not yet observed")
            st.markdown(region_legend(), unsafe_allow_html=True)
            st.altair_chart(carbon_chart(tr, k), theme=None, width="stretch")
            section("Cumulative CO₂: policy vs place_now", "Same jobs, same window, same simulator")
            st.altair_chart(co2_chart(tr, k), theme=None, width="stretch")
            section("Decision log", f"{len(s['decisions'])} policy calls this hour")
            d = s["decisions"]
            if len(d):
                st.dataframe(d.assign(hold=np.where(d.hold_allowed, "Yes", "No (taint)"))[
                    ["pod", "decision", "hold"]].rename(columns={"pod": "Pod", "decision": "Decision",
                                                                 "hold": "Hold allowed"}),
                    hide_index=True, height=min(212, 35 * (len(d) + 1) + 3), width="stretch")
            else:
                st.markdown('<div class="panel"><div class="empty">The policy was not asked anything this '
                            'hour (no pod waiting).</div></div>', unsafe_allow_html=True)
        with right:
            section("Pods (jobs)", "Slack = hours the pod may still wait")
            st.markdown(f'<div class="stack">{queue_panel(s, tr)}{started_panel(s)}</div>',
                        unsafe_allow_html=True)
        b = tr.totals
        st.markdown(
            f'<div class="note"><b>This window only.</b> {b["jobs"]:,} jobs arriving {sc["start"]} + '
            f'{sc["days"]} day(s), D = {sc["D"]:.0f} g, regions start empty. Policy total '
            f'{fmt_kg(b["E_g"])} kg vs place_now {fmt_kg(b["E_ref_g"])} kg ({b["saving_pct"]:+.2f} %). '
            f'Hindsight bound for this window (uses hidden true runtimes and future carbon, not a policy): '
            f'{b["bound_pct"]:+.2f} %. A short window is not the full test; full-test results are in the '
            f'Evidence tab.</div>', unsafe_allow_html=True)

    st.fragment(live_view, run_every=1.0 if ss.playing else None)(ss.playing)

with tab_ev:
    tab = ev.savings_table()
    p3 = ev.deadline_table()
    st.markdown(
        f'<div class="note"><b>Full test period</b> (1 Nov – 31 Dec 2024, {int(p3.jobs.iat[0]):,} jobs). '
        'Every number below is read from the result files in <code>solution/results/</code> when the page '
        'loads; none is typed in. Saving = 1 − policy CO₂ / place_now CO₂ on the same jobs. '
        'Single test period; RL is mean ± sd over 3 training seeds.</div>', unsafe_allow_html=True)
    order = ["greedy_ua", "RL-ua (mean of 3 seeds)", "RL-point (mean of 3 seeds)", "greedy_point",
             "threshold_home", "place_now", "run_now_home", "HINDSIGHT_BOUND (uses hidden values)"]
    names = {"greedy_ua": "greedy_ua · rule, uncertainty-aware (ours)",
             "RL-ua (mean of 3 seeds)": "RL-ua · MaskablePPO, uncertainty-aware",
             "RL-point (mean of 3 seeds)": "RL-point · MaskablePPO, point forecast",
             "greedy_point": "greedy_point · rule, point forecast",
             "threshold_home": "threshold_home · P01-style rule",
             "place_now": "place_now · P31 reference (0 by definition)",
             "run_now_home": "run_now_home · carbon-blind",
             "HINDSIGHT_BOUND (uses hidden values)": "Hindsight bound · not a policy (uses hidden values)"}
    rows = []
    for p in order:
        r = {"Policy": names[p], "Key": p}
        for D in be.D_CHOICES:
            x = tab[(tab.policy == p) & (tab.D_g == D)].iloc[0]
            r[f"D = {D:.0f} g"] = (f"{x['saving_%']:.2f} ± {x['std_%']:.2f}" if pd.notna(x["std_%"])
                                   else f"{x['saving_%']:.2f}")
        rows.append(r)
    section("CO₂ saving vs place_now, % (higher is better)",
            "Sources: results/baselines_aci.csv, results/rl/rl_summary.csv")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={"Policy": st.column_config.TextColumn(width="large"),
                                "Key": st.column_config.TextColumn("Key in CSV", width="medium")})
    e1, e2 = st.columns(2, gap="medium")
    with e1:
        section("Forecast band coverage (target 90 %)", "Source: results/step3_aci_coverage.csv")
        cov = ev.coverage_by_region()
        st.dataframe(pd.DataFrame({"Region": cov.index, "Coverage, mean over 24 lead hours":
                                   [f"{100 * v:.1f} %" for v in cov.values]}), hide_index=True, width="stretch")
        section("Forecast error, MAE (g CO₂/kWh)", "Source: results/step3_forecast_error.csv")
        mae = ev.forecast_mae()
        st.dataframe(pd.DataFrame({"Forecaster": mae.index, "Mean MAE over regions and lead hours":
                                   [f"{v:.2f}" for v in mae.values]}), hide_index=True, width="stretch")
    with e2:
        section("Deadline safety (β = 0.05)", "Source: results/step3_p3_miss.csv")
        st.dataframe(pd.DataFrame({
            "Waiting window": [f"{w} h" for w in p3.window_h], "Policy": p3.policy,
            "Admitted": p3.admitted, "Miss rate, admitted": [f"{100 * v:.2f} %" for v in p3.miss_rate_admitted],
            "Overflow": p3.overflow}), hide_index=True, width="stretch")
        section("RL trained without one region (tested on all 5)", "Source: results/rl/rl_eval_all.csv")
        lo = ev.loro_table()
        st.dataframe(pd.DataFrame({"Region left out": lo.index,
                                   **{f"D = {D:.0f} g": [f"{v:.2f} %" for v in lo[D]] for D in lo.columns}}),
                     hide_index=True, width="stretch")
        st.markdown('<div class="note"><b>Negative result, stated.</b> Without retraining, RL does not carry '
                    'over to an unseen region at D = 0 (all savings below zero). The rule greedy_ua needs no '
                    'training and is not affected.</div>', unsafe_allow_html=True)

with tab_rules:
    section("How the cluster ideas map to this project")
    st.markdown("""
<table class="rules">
<tr><th>Kubernetes idea</th><th>Here</th><th>Where in code</th></tr>
<tr><td>Pod</td><td>One batch job from the SDSC-SP2 trace: CPUs, estimated runtime, deadline, home region</td><td><code>sim.py · JobPublic</code></td></tr>
<tr><td>Node</td><td>A grid region (CISO, ERCO, ISNE, NYIS, TVA) with 128 CPUs and its own hourly carbon intensity</td><td><code>data.py · REGIONS, CAPACITY</code></td></tr>
<tr><td>Scheduler</td><td>The policy: each hour, for each waiting pod, HOLD or START in a region</td><td><code>policies.py</code>, <code>rl_env.py</code></td></tr>
<tr><td>Taint <code>hold=NoSchedule</code></td><td>From the latest safe start ŝ = ⌊d − Q<sub>β</sub>·ŵ⌋ the pod may not wait any longer; HOLD is masked</td><td><code>sim.py · _mask</code></td></tr>
<tr><td>Resource fit</td><td>START in a region is masked when it lacks free CPUs</td><td><code>sim.py · _mask</code></td></tr>
<tr><td>Overflow</td><td>Taint active and no region has room: the pod starts at home anyway and is counted</td><td><code>sim.py · episode</code></td></tr>
<tr><td>No migration</td><td>A started pod runs to the end in one region</td><td><code>sim.py · episode</code></td></tr>
</table>""", unsafe_allow_html=True)
    section("What the policy can and cannot see")
    st.markdown("""
<table class="rules">
<tr><th>Seen by every policy</th><th>Hidden from every policy</th></tr>
<tr><td style="font-weight:400;white-space:normal">Arrival, deadline, runtime <i>estimate</i>, CPUs, home region, latest safe start;
past carbon; 24-hour forecast and its uncertainty band; free CPUs; runtime ratios from an earlier period</td>
<td>True runtime; carbon of the current and future hours. The dashboard uses these only to draw what
happened (running pods, CO₂ per hour), after the policy has decided.</td></tr>
</table>""", unsafe_allow_html=True)
    st.markdown('<div class="note"><b>Emission of a pod</b> started at hour s in region m: '
                'p · Σ<sub>k</sub> clip(w − k, 0, 1) · C[s + k, m], plus D if m is not its home region. '
                'Tests for every rule: <code>solution/tests/</code> and <code>dashboard/tests/</code>.</div>',
                unsafe_allow_html=True)
