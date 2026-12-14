"""Dashboard view builders: pure functions from (trace, hour index, snapshot) to HTML or Altair charts.

Kept free of Streamlit so tests can check that every component shows the same hour and the same numbers
(requirement R11, dashboard/tests/test_components.py). app.py only places these on the page.
Data attributes (data-kpi, data-running, ...) carry the shown values for those tests.
"""
import html

import altair as alt
import numpy as np
import pandas as pd

import backend as be

esc = html.escape
REGIONS = be.REGIONS
COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]       # categorical slots 1-5, fixed order
RCOL = dict(zip(REGIONS, COLORS))
RNAME = {"CISO": "California ISO", "ERCO": "ERCOT, Texas", "ISNE": "ISO New England",
         "NYIS": "NYISO, New York", "TVA": "Tennessee Valley"}
POLICY_COLOR, REF_COLOR = "#6a4ce2", "#8a8a8a"
FONT = "system-ui, -apple-system, Segoe UI, sans-serif"
QUEUE_SHOWN = 30


# ---- small HTML builders -----------------------------------------------------------------------------
def badge(kind, icon, text):
    return f'<span class="badge {kind}">{icon} {esc(text)}</span>'


def fmt_co2(g):
    """Per-job emission: grams below 1 kg so small jobs do not read as 0.00 kg."""
    if 0 < g < 1:
        return "< 1 g"
    return f"{g:,.0f} g" if g < 1000 else f"{g / 1000:,.2f} kg"


def region_legend():
    items = "".join(f'<span class="lg"><span class="lg-line" style="--c:{RCOL[r]}"></span>{r}</span>'
                    for r in REGIONS)
    return f'<div class="legend" aria-label="Region colours">{items}</div>'


def fmt_kg(g):
    return f"{g / 1000:,.1f}"


def kpi_tiles(s, tr, k):
    tot = tr.totals
    sav = 100 * (1 - s["co2_g"] / s["co2_ref_g"]) if s["co2_ref_g"] > 0 else 0.0
    done = s["finished"]
    return f"""
<div class="kpis">
  <div class="kpi"><div class="lab">Simulation time</div>
    <div class="val" data-kpi="time" data-v="{s['time']}">{s['time']:%d %b %H:%M}</div>
    <div class="sub">{s['time']:%A} · hour {k} since window start</div></div>
  <div class="kpi"><div class="lab">Jobs in this window ({tot['jobs']:,} in total)</div>
    <div class="split">
      <div><div class="lab">Arrived</div><div class="val" data-kpi="arrived" data-v="{s['arrived']}">{s['arrived']:,}</div></div>
      <div><div class="lab">Waiting</div><div class="val" data-kpi="waiting" data-v="{s['waiting']}">{s['waiting']:,}</div></div>
      <div><div class="lab">Running</div><div class="val" data-kpi="running" data-v="{s['running']}">{s['running']:,}</div></div>
      <div><div class="lab">Finished</div><div class="val" data-kpi="finished" data-v="{done}">{done:,}</div></div>
    </div></div>
  <div class="kpi"><div class="lab">CO₂ so far</div>
    <div class="val" data-kpi="co2_g" data-v="{s['co2_g']!r}">{fmt_kg(s['co2_g'])}<small>kg</small></div>
    <div class="sub" data-kpi="co2_ref_g" data-v="{s['co2_ref_g']!r}">place_now: {fmt_kg(s['co2_ref_g'])} kg</div></div>
  <div class="kpi"><div class="lab">Saving vs place_now</div>
    <div class="val">{sav:+.2f}<small>%</small></div>
    <div class="sub">so far · window end {tot['saving_pct']:+.2f} %</div></div>
  <div class="kpi"><div class="lab">Deadline misses</div>
    <div class="val" data-kpi="misses" data-v="{s['misses']}">{s['misses']}</div>
    <div class="sub">window end: {tot['misses']} of {tot['jobs']:,} jobs</div></div>
  <div class="kpi"><div class="lab">Overflow starts</div>
    <div class="val" data-kpi="overflow" data-v="{s['overflow']}">{s['overflow']}</div>
    <div class="sub">window end: {tot['overflow']}</div></div>
</div>"""


def region_cards(tr, k, s):
    c_now = tr.carbon[k]
    cleanest = int(np.argmin(c_now))
    started = s["started_now"]
    waiting_home = s["queue"].home.value_counts()
    cards = []
    for m, r in enumerate(REGIONS):
        used = int(tr.usage[k, m])
        pct = min(100.0, 100 * used / be.CAPACITY)
        over = used > be.CAPACITY
        badges = []
        if m == cleanest:
            badges.append(badge("good", "✓", "Cleanest now"))
        if over:
            badges.append(badge("crit", "▲", "Over capacity"))
        elif used >= be.CAPACITY:
            badges.append(badge("serious", "■", "Full"))
        if not badges:
            badges.append(badge("neutral", "○", "Available" if used < be.CAPACITY else "Full"))
        cards.append(f"""
<div class="region" data-region="{r}" data-carbon="{float(c_now[m])!r}" data-used="{used}" data-running="{int(tr.running[k, m])}"
     data-started="{int((started.region == m).sum())}" style="--c:{RCOL[r]}">
  <div class="region-head"><span class="region-name">{r}</span><span class="region-sub">{RNAME[r]}</span></div>
  <div><div class="region-metric"><span class="big">{c_now[m]:.0f}</span><span class="unit">g CO₂/kWh</span></div></div>
  <div class="region-cap">
    <div class="bar"><div class="fill{' over' if over else ''}" style="width:{pct:.1f}%"></div></div>
    <div class="txt"><span>Capacity used</span><span><b>{used}</b> / {be.CAPACITY} CPUs</span></div>
  </div>
  <div class="region-stats">
    <div>Running jobs<b>{int(tr.running[k, m])}</b></div>
    <div>Started this hour<b>{int((started.region == m).sum())}</b></div>
  </div>
  <div class="region-badges">{''.join(badges)}</div>
  <div class="region-sub">Waiting jobs with this home: {int(waiting_home.get(m, 0))}</div>
</div>""")
    return f'<div class="regions">{"".join(cards)}</div>'


def queue_panel(s, tr):
    q = s["queue"]
    head = f'<div class="panel-head" data-count="{len(q)}"><div class="ph">Job queue</div><span>{len(q)} waiting · tightest slack first</span></div>'
    if len(q) == 0:
        return f'<div class="panel">{head}<div class="queue"><div class="empty">No jobs waiting at this hour.</div></div></div>'
    rows = []
    for r in q.head(QUEUE_SHOWN).itertuples():
        home = REGIONS[r.home]
        until = tr.times[0] + pd.Timedelta(hours=int(r.s_hat - tr.hours[0]))
        slack = int(r.slack_h)
        b = badge("warn", "⚠", f"Slack {slack} h") if slack <= 2 else badge("neutral", "◷", f"Slack {slack} h")
        rows.append(f"""
<div class="job">
  <div class="job-row"><span class="job-name">{esc(r.name)}</span>{b}</div>
  <div class="job-meta">{r.procs} CPUs · est. runtime {r.w_hat:.1f} h · home <span class="sw" style="--c:{RCOL[home]}"></span>{home}</div>
  <div class="job-deadline">Latest safe start {until:%d %b %H:%M}: must start by then</div>
</div>""")
    more = f'<div class="more">+ {len(q) - QUEUE_SHOWN} more waiting</div>' if len(q) > QUEUE_SHOWN else ""
    return f'<div class="panel">{head}<div class="queue">{"".join(rows)}</div>{more}</div>'


def started_panel(s):
    st_now = s["started_now"]
    head = f'<div class="panel-head" data-count="{len(st_now)}"><div class="ph">Started this hour</div><span>{len(st_now)} jobs started</span></div>'
    if len(st_now) == 0:
        return f'<div class="panel">{head}<div class="started"><div class="empty">No job started at this hour.</div></div></div>'
    rows = []
    for r in st_now.itertuples():
        home, reg = REGIONS[r.home], REGIONS[r.region]
        if r.overflow:
            b = badge("crit", "▲", "Overflow at home")
        elif r.forced:
            b = badge("serious", "■", "Forced by safety rule")
        elif r.start > r.a:
            b = badge("good", "✓", f"Delayed {r.start - r.a} h")
        else:
            b = badge("neutral", "→", "Started on arrival")
        where = (f'<span class="sw" style="--c:{RCOL[home]}"></span>{home} → '
                 f'<span class="sw" style="--c:{RCOL[reg]}"></span>{reg} (moved)') if reg != home else \
                f'<span class="sw" style="--c:{RCOL[reg]}"></span>{reg} (home)'
        rows.append(f"""
<div class="job">
  <div class="job-row"><span class="job-name">{esc(r.name)}</span>{b}</div>
  <div class="job-meta">{where} · {r.procs} CPUs · {fmt_co2(r.E_g)} CO₂</div>
</div>""")
    return f'<div class="panel">{head}<div class="started">{"".join(rows)}</div></div>'


# ---- charts (Altair; ink roles and 2 px lines from the dataviz rules) --------------------------------
def _style(ch, height):
    return (ch.properties(height=height, padding={"left": 4, "right": 8, "top": 4, "bottom": 2})
            .configure(font=FONT, background="#ffffff")
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor="#666666", titleColor="#666666", gridColor="#e7e7e7",
                            domainColor="#c2c2c2", tickColor="#c2c2c2", labelFontSize=11, titleFontSize=11,
                            titleFontWeight=500, labelPadding=6, titlePadding=8)
            .configure_legend(labelColor="#191919", labelFontSize=12, titleColor="#666666", symbolStrokeWidth=2,
                              orient="top", direction="horizontal", columnPadding=16, symbolSize=120, padding=0,
                              offset=10, labelLimit=260))


def carbon_chart(tr, k):
    df = pd.DataFrame(tr.carbon, columns=REGIONS)
    df["time"] = tr.times
    long = df.melt("time", var_name="Region", value_name="g")
    now = tr.times[k]
    long["seen"] = long.time <= now
    x = alt.X("time:T", title=None, axis=alt.Axis(format="%d %b %H:%M", labelAngle=0, tickCount=6,
                                                   labelOverlap=True))
    y = alt.Y("g:Q", title="g CO₂ per kWh", scale=alt.Scale(zero=False, nice=True))
    col = alt.Color("Region:N", scale=alt.Scale(domain=REGIONS, range=COLORS), legend=None)  # HTML legend: region_legend()
    future = alt.Chart(long).mark_line(strokeWidth=2, opacity=0.22).encode(x=x, y=y, color=col)
    past = alt.Chart(long[long.seen]).mark_line(strokeWidth=2).encode(x=x, y=y, color=col)
    hover = alt.selection_point(fields=["time"], nearest=True, on="pointermove", empty=False, clear="pointerout")
    tips = [alt.Tooltip("time:T", title="Hour", format="%a %d %b %H:%M")] + \
           [alt.Tooltip(f"{r}:Q", title=f"{r} (g/kWh)", format=".0f") for r in REGIONS]
    rule = alt.Chart(df).mark_rule(color="#c2c2c2", strokeWidth=1).encode(
        x="time:T", opacity=alt.condition(hover, alt.value(1), alt.value(0)), tooltip=tips).add_params(hover)
    cursor = alt.Chart(pd.DataFrame({"time": [now]})).mark_rule(color="#191919", strokeWidth=1.5,
                                                                strokeDash=[4, 3]).encode(x="time:T")
    return _style(alt.layer(past, future, rule, cursor), 230)      # first layer styles the legend


def co2_chart(tr, k):
    n = len(tr.hours)
    df = pd.DataFrame({"time": tr.times, "Policy": np.cumsum(tr.co2) / 1000,
                       "place_now (reference)": np.cumsum(tr.co2_ref) / 1000})
    df.loc[k + 1:, ["Policy", "place_now (reference)"]] = np.nan
    label = f"{be.POLICY_CHOICES[tr.policy].split(' (')[0]}"
    df = df.rename(columns={"Policy": label})
    series = [label, "place_now (reference)"]
    long = df.melt("time", value_vars=series, var_name="Series", value_name="kg").dropna()
    x = alt.X("time:T", title=None, scale=alt.Scale(domain=[tr.times[0], tr.times[n - 1]]),
              axis=alt.Axis(format="%d %b %H:%M", labelAngle=0, tickCount=6, labelOverlap=True))
    ymax = max(float(np.sum(tr.co2)), float(np.sum(tr.co2_ref))) / 1000
    y = alt.Y("kg:Q", title="Cumulative kg CO₂", scale=alt.Scale(domain=[0, ymax * 1.04]))
    col = alt.Color("Series:N", scale=alt.Scale(domain=series, range=[POLICY_COLOR, REF_COLOR]),
                    legend=alt.Legend(title=None))
    dash = alt.StrokeDash("Series:N", scale=alt.Scale(domain=series, range=[[1, 0], [5, 3]]), legend=None)
    lines = alt.Chart(long).mark_line(strokeWidth=2).encode(x=x, y=y, color=col, strokeDash=dash)
    wide = df.iloc[:k + 1]
    hover = alt.selection_point(fields=["time"], nearest=True, on="pointermove", empty=False, clear="pointerout")
    tips = [alt.Tooltip("time:T", title="Hour", format="%a %d %b %H:%M")] + \
           [alt.Tooltip(f"{c}:Q", title=f"{c} (kg)", format=",.1f") for c in series]
    rule = alt.Chart(wide).mark_rule(color="#c2c2c2", strokeWidth=1).encode(
        x="time:T", opacity=alt.condition(hover, alt.value(1), alt.value(0)), tooltip=tips).add_params(hover)
    cursor = alt.Chart(pd.DataFrame({"time": [tr.times[k]]})).mark_rule(color="#191919", strokeWidth=1.5,
                                                                         strokeDash=[4, 3]).encode(x="time:T")
    return _style(alt.layer(lines, rule, cursor), 230)
