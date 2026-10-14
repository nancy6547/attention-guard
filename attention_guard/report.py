"""A one-page daily report you can open in a browser (and share).

Timeline of what was on screen, focus streaks, where the time went, and your
own check-in answers next to the model's distraction score.
"""
from __future__ import annotations

import datetime as dt
import html
from collections import Counter

from . import features as F
from .categorize import DISTRACTING
from .samples import Sample

COLORS = {
    "work": "#7ee2a8", "chat": "#8ab4f8", "other": "#6b6b6b",
    "video": "#ff6b6b", "social": "#ff9f6b", "news": "#f0c674", "shopping": "#d79bff",
}


def _fmt_min(m: float) -> str:
    return f"{int(m // 60)}h {int(m % 60):02d}m" if m >= 60 else f"{int(m)}m"


def streaks(samples: list[Sample], gap: float = 120) -> list[float]:
    """Lengths (minutes) of stretches spent on work, allowing <gap s of interruption."""
    out, cur, away = [], 0.0, 0.0
    for s in samples:
        if s.category == "work":
            cur += s.seconds + away
            away = 0.0
        else:
            away += s.seconds
            if away > gap:
                if cur:
                    out.append(cur / 60)
                cur, away = 0.0, 0.0
    if cur:
        out.append(cur / 60)
    return out


def render(samples: list[Sample], labels: list[tuple[float, str]], model=None, title: str = "", demo: bool = False) -> str:
    if not samples:
        return "<p>No data for this day yet.</p>"
    samples = sorted(samples, key=lambda s: s.ts)
    t0, t1 = samples[0].ts, samples[-1].ts
    span = max(t1 - t0, 1)
    W = 1000
    x = lambda t: (t - t0) / span * W  # noqa: E731

    by_cat = Counter()
    by_place = Counter()
    for s in samples:
        by_cat[s.category] += s.seconds / 60
        by_place[s.site or s.app] += s.seconds / 60
    total = sum(by_cat.values())
    work = by_cat["work"]
    distracted = sum(v for k, v in by_cat.items() if k in DISTRACTING)
    st = streaks(samples)
    places = [f"{s.app}|{s.site}" for s in samples]
    switches = sum(1 for a, b in zip(places, places[1:]) if a != b)

    # timeline bars
    bars = []
    run_start, run_cat, run_end = None, None, None
    for s in samples + [None]:  # merge back-to-back samples of the same category into one bar
        if s is not None and s.category == run_cat and s.ts - s.seconds - run_end < 5:
            run_end = s.ts
            continue
        if run_cat is not None:
            bars.append(f'<rect x="{x(run_start):.1f}" y="0" width="{max(x(run_end) - x(run_start), 0.6):.1f}" height="44" fill="{COLORS.get(run_cat, "#6b6b6b")}"/>')
        if s is not None:
            run_start, run_cat, run_end = s.ts - s.seconds, s.category, s.ts
    # distraction score every 5 minutes
    lines, pts = [], []
    t = t0 + F.WINDOW_SECONDS
    while t <= t1:
        f = F.compute(F.window(samples, t))
        if f:
            score = F.rule_score(f) if model is None else float(model["model"].predict_proba([F.vector(f)])[0][1])
            pts.append(f"{x(t):.1f},{120 - score * 60:.1f}")
        elif pts:  # no data (e.g. lunch): break the line instead of drawing across the gap
            lines.append(pts)
            pts = []
        t += 120
    if pts:
        lines.append(pts)
    marks = []
    lab_colors = {"focused": "#7ee2a8", "drifting": "#f0c674", "distracted": "#ff6b6b", "break": "#8ab4f8"}
    for ts, lab in labels:
        if t0 <= ts <= t1:
            marks.append(f'<g><line x1="{x(ts):.1f}" x2="{x(ts):.1f}" y1="52" y2="128" stroke="{lab_colors.get(lab, "#999")}" stroke-dasharray="3 3"/><circle cx="{x(ts):.1f}" cy="52" r="5" fill="{lab_colors.get(lab, "#999")}"><title>{lab} at {dt.datetime.fromtimestamp(ts):%H:%M}</title></circle></g>')
    hours = []
    h = dt.datetime.fromtimestamp(t0).replace(minute=0, second=0, microsecond=0) + dt.timedelta(hours=1)
    while h.timestamp() < t1:
        hx = x(h.timestamp())
        hours.append(f'<line x1="{hx:.1f}" x2="{hx:.1f}" y1="0" y2="128" stroke="#2a2a2a"/><text x="{hx:.1f}" y="146" fill="#a3a3a3" font-size="12" text-anchor="middle">{h:%H:%M}</text>')
        h += dt.timedelta(hours=1)

    legend = "".join(f'<span><i style="background:{c}"></i>{k}</span>' for k, c in COLORS.items())
    top = "".join(f"<tr><td>{html.escape(k)}</td><td>{_fmt_min(v)}</td><td><div class='bar' style='width:{v / max(by_place.values()) * 100:.0f}%'></div></td></tr>" for k, v in by_place.most_common(8))
    day = dt.datetime.fromtimestamp(t0)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title or f"Attention report · {day:%d %b %Y}")}</title>
<style>
:root{{--bg:#070707;--panel:#101010;--edge:#262626;--fg:#f2f2f2;--muted:#a3a3a3}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 "Segoe UI",system-ui,sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:28px 16px 48px}} h1{{font-size:clamp(24px,4vw,36px);letter-spacing:-.02em;margin:6px 0}}
.muted{{color:var(--muted)}} .demo{{display:inline-block;background:#f0c67422;color:#f0c674;border-radius:999px;padding:3px 10px;font-size:12px;font-family:ui-monospace,monospace}}
.stats{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:20px 0}} .stat{{background:var(--panel);border:1px solid var(--edge);border-radius:14px;padding:14px 16px}}
.stat b{{display:block;font-size:26px;letter-spacing:-.02em}} .card{{background:var(--panel);border:1px solid var(--edge);border-radius:14px;padding:16px;margin-top:14px;overflow-x:auto}}
.legend{{display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px;color:var(--muted);margin-top:8px}} .legend i{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}}
table{{width:100%;border-collapse:collapse}} td{{padding:7px 8px;border-bottom:1px solid var(--edge);font-size:14px}} td:nth-child(2){{white-space:nowrap;color:var(--muted)}} .bar{{height:8px;border-radius:4px;background:#8ab4f8}}
@media(max-width:760px){{.stats{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
</style></head><body><main>
{'<span class="demo">demo data · generated, not a real day</span>' if demo else ''}
<h1>{html.escape(title or f"Your attention, {day:%A %d %b}")}</h1>
<p class="muted">{day:%H:%M} to {dt.datetime.fromtimestamp(t1):%H:%M} · everything here was computed on this computer.</p>
<div class="stats">
<div class="stat"><b>{_fmt_min(work)}</b><span class="muted">on work apps and sites ({work / total:.0%})</span></div>
<div class="stat"><b>{_fmt_min(distracted)}</b><span class="muted">on video, social, news, shopping</span></div>
<div class="stat"><b>{_fmt_min(max(st, default=0))}</b><span class="muted">longest focus streak</span></div>
<div class="stat"><b>{switches / max(total / 60, 1e-9):.0f}</b><span class="muted">app/site switches per hour</span></div>
</div>
<div class="card"><b>Timeline</b> <span class="muted">· top: what was on screen · bottom: distraction score (line) and your check-ins (dots)</span>
<svg viewBox="-10 -6 {W + 20} 160" style="width:100%;min-width:640px;display:block;margin-top:10px" role="img" aria-label="Timeline of the day">
{''.join(hours)}{''.join(bars)}
<line x1="0" x2="{W}" y1="90" y2="90" stroke="#2a2a2a" stroke-dasharray="2 4"/>
{''.join(f'<polyline points="{" ".join(p)}" fill="none" stroke="#f2f2f2" stroke-width="1.6"/>' for p in lines)}
{''.join(marks)}
</svg>
<div class="legend">{legend}</div></div>
<div class="card"><b>Where the time went</b><table>{top}</table></div>
<p class="muted" style="margin-top:18px">Attention-Guard · <a style="color:inherit" href="https://github.com/nancy6547/attention-guard">github.com/nancy6547/attention-guard</a></p>
</main></body></html>"""
