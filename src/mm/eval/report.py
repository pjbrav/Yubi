"""Report writers: results.json, summary.md and a self-contained HTML dashboard
(hand-rolled inline SVG -> zero runtime dependencies, opens offline)."""

from __future__ import annotations

import html
import json
from pathlib import Path

COLORS = {
    "aegis": "#0f766e",
    "naive": "#d97706",
    "avellaneda": "#6366f1",
    "aegis_no_toxicity": "#be123c",
    "aegis_no_alpha": "#0284c7",
    "aegis_no_join": "#65a30d",
}
FALLBACK = ["#7c3aed", "#db2777", "#475569"]


def _color(name: str, i: int = 0) -> str:
    return COLORS.get(name, FALLBACK[i % len(FALLBACK)])


def _fmt(x: float, nd: int = 0) -> str:
    return f"{x:,.{nd}f}"


# ------------------------------------------------------------------ markdown
def summary_markdown(agg: dict) -> str:
    L = ["# Evaluation summary", ""]
    L.append(f"* runs: **{agg['total_runs']}**, simulated steps: **{agg['sim_steps_total']:,}**, "
             f"wall time: **{agg['elapsed_s']:.1f}s** on {agg['workers']} worker(s)")
    L.append(f"* invariant violations across all runs: **{agg['total_violations']}**")
    L.append("* PnL in tick-lots, marked to the true fundamental at session end; "
             "mean +/- 95% CI across seeds")
    L.append("")
    for suite, data in agg["suites"].items():
        L.append(f"## Suite `{suite}` ({data['mode']})")
        L.append("")
        L.append("| scenario | strategy | PnL mean +/- CI | Sharpe | MaxDD | edge/lot | toxic share | "
                 "max abs inv / limit | P(PnL>0) |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for sc, per in data["summary"].items():
            for name, s in per.items():
                L.append(
                    f"| {sc} | {name} | {_fmt(s['pnl_mean'])} +/- {_fmt(s['pnl_ci95'])} | "
                    f"{s['sharpe_mean']:.2f} | {_fmt(s['max_dd_mean'])} | {s['edge_per_lot']:.2f} | "
                    f"{s['toxic_share']:.2f} | {s['max_abs_inv']}/{s['limit']} | "
                    f"{s['win_frac_positive']:.2f} |")
        tests = data.get("paired_vs_aegis") or {}
        if tests:
            L.append("")
            L.append("Paired test, Aegis minus other (common random numbers):")
            L.append("")
            L.append("| vs | scope | mean diff +/- CI | t-stat | Aegis win rate | n |")
            L.append("|---|---|---|---|---|---|")
            for other, per in tests.items():
                for sc, t in per.items():
                    scope = "**pooled**" if sc == "__pooled__" else sc
                    L.append(f"| {other} | {scope} | {_fmt(t['mean_diff'])} +/- {_fmt(t['ci95'])} | "
                             f"{t['t_stat']:.2f} | {t['win_rate']:.2f} | {t['n']} |")
        L.append("")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------------- svg
def svg_lines(series: dict[str, list[float]], title: str, w: int = 560, h: int = 220,
              dashed: tuple[str, ...] = ()) -> str:
    pad_l, pad_r, pad_t, pad_b = 64, 12, 26, 24
    vals = [v for s in series.values() for v in s]
    if not vals:
        return ""
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-9:
        hi = lo + 1
    n = max(len(s) for s in series.values())
    iw, ih = w - pad_l - pad_r, h - pad_t - pad_b

    def X(i: int) -> float:
        return pad_l + iw * i / max(1, n - 1)

    def Y(v: float) -> float:
        return pad_t + ih * (1 - (v - lo) / (hi - lo))

    parts = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img" aria-label="{html.escape(title)}">',
             f'<text x="{pad_l}" y="16" class="ct">{html.escape(title)}</text>']
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        y = Y(v)
        parts.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>')
        parts.append(f'<text x="{pad_l - 6}" y="{y + 4:.1f}" class="ax" text-anchor="end">{_fmt(v)}</text>')
    if lo < 0 < hi:
        parts.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" class="zero"/>')
    for i, (name, s) in enumerate(series.items()):
        pts = " ".join(f"{X(j):.1f},{Y(v):.1f}" for j, v in enumerate(s))
        dash = ' stroke-dasharray="4 3"' if name in dashed else ""
        col = "#94a3b8" if name in dashed else _color(name, i)
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.8"{dash}>'
                     f'<title>{html.escape(name)}</title></polyline>')
    parts.append("</svg>")
    return "".join(parts)


def svg_bars(groups: list[str], series: dict[str, list[tuple[float, float]]], title: str,
             w: int = 1120, h: int = 260) -> str:
    """Grouped bar chart with 95% CI whiskers. series: name -> [(mean, ci)] per group."""
    pad_l, pad_r, pad_t, pad_b = 70, 12, 28, 40
    vals = [m + c for s in series.values() for m, c in s] + [m - c for s in series.values() for m, c in s] + [0]
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-9:
        hi = lo + 1
    iw, ih = w - pad_l - pad_r, h - pad_t - pad_b
    gw = iw / max(1, len(groups))
    k = len(series)
    bw = gw * 0.8 / max(1, k)

    def Y(v: float) -> float:
        return pad_t + ih * (1 - (v - lo) / (hi - lo))

    parts = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img" aria-label="{html.escape(title)}">',
             f'<text x="{pad_l}" y="18" class="ct">{html.escape(title)}</text>']
    for t in range(5):
        v = lo + (hi - lo) * t / 4
        parts.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid"/>')
        parts.append(f'<text x="{pad_l - 6}" y="{Y(v) + 4:.1f}" class="ax" text-anchor="end">{_fmt(v)}</text>')
    parts.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" class="zero"/>')
    for gi, g in enumerate(groups):
        gx = pad_l + gi * gw + gw * 0.1
        parts.append(f'<text x="{pad_l + gi * gw + gw / 2:.1f}" y="{h - 14}" class="ax" '
                     f'text-anchor="middle">{html.escape(g)}</text>')
        for si, (name, s) in enumerate(series.items()):
            if gi >= len(s):
                continue
            m, c = s[gi]
            x = gx + si * bw
            y0, y1 = Y(max(m, 0)), Y(min(m, 0))
            col = _color(name, si)
            parts.append(f'<rect x="{x:.1f}" y="{y0:.1f}" width="{bw - 2:.1f}" height="{max(1, y1 - y0):.1f}" '
                         f'fill="{col}" rx="2"><title>{html.escape(name)} {html.escape(g)}: '
                         f'{_fmt(m)} +/- {_fmt(c)}</title></rect>')
            cx = x + (bw - 2) / 2
            parts.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{Y(m + c):.1f}" y2="{Y(m - c):.1f}" class="err"/>')
    parts.append("</svg>")
    return "".join(parts)


def _legend(names: list[str]) -> str:
    return '<div class="legend">' + "".join(
        f'<span><i style="background:{_color(n, i)}"></i>{html.escape(n)}</span>' for i, n in enumerate(names)
    ) + "</div>"


CSS = """
:root{--bg:#f8fafc;--card:#fff;--ink:#0f172a;--mute:#64748b;--line:#e2e8f0}
*{box-sizing:border-box}body{margin:0;font:14px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
background:var(--bg);color:var(--ink)}main{max-width:1180px;margin:0 auto;padding:28px 20px 60px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:34px 0 10px}p.sub{color:var(--mute);margin:0 0 20px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
.kpi b{display:block;font-size:22px}.kpi span{color:var(--mute);font-size:12px}
.ok b{color:#0f766e}.bad b{color:#be123c}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.chart{width:100%;height:auto}.ct{font-size:13px;font-weight:600;fill:var(--ink)}
.ax{font-size:10px;fill:var(--mute)}.grid{stroke:var(--line)}.zero{stroke:#94a3b8;stroke-width:1}
.err{stroke:#0f172a;stroke-width:1}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--mute);margin:6px 0}
.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-2px}
table{border-collapse:collapse;width:100%;font-size:12.5px;background:var(--card)}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:right}th{color:var(--mute);font-weight:600}
td:first-child,th:first-child,td:nth-child(2),th:nth-child(2){text-align:left}
.pos{color:#0f766e}.neg{color:#be123c}
"""


def dashboard_html(agg: dict, curves: list[dict]) -> str:
    suites = agg["suites"]
    kpis = []
    viol = agg["total_violations"]
    kpis.append(("ok" if viol == 0 else "bad", str(viol), "invariant violations"))
    kpis.append(("", f"{agg['total_runs']}", "simulation runs"))
    kpis.append(("", f"{agg['sim_steps_total']:,}", "simulated steps"))
    oos = suites.get("out_of_sample", {}).get("paired_vs_aegis", {})
    for other in ("naive", "avellaneda"):
        t = oos.get(other, {}).get("__pooled__")
        if t:
            kpis.append(("ok" if t["win_rate"] > 0.5 else "bad", f"{t['win_rate']:.0%}",
                         f"out-of-sample win rate vs {other}"))
    lat = [s["latency_p99_us"] for d in suites.values() for per in d["summary"].values()
           for n, s in per.items() if n == "aegis" and s["latency_p99_us"] > 0]
    if lat:
        kpis.append(("", f"{max(lat):.0f} us", "Aegis worst p99 decision latency"))

    out = ["<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>",
           "<meta name='viewport' content='width=device-width,initial-scale=1'>",
           "<title>Aegis market-making evaluation</title><style>", CSS, "</style></head><body><main>",
           "<h1>Aegis: adversarial market-making evaluation</h1>",
           f"<p class='sub'>{agg['n_jobs']} jobs in {agg['elapsed_s']:.1f}s on {agg['workers']} workers. "
           "PnL in tick-lots, marked to the true fundamental value. Error bars are 95% CIs across seeds.</p>",
           "<div class='kpis'>"]
    for cls, v, label in kpis:
        out.append(f"<div class='kpi {cls}'><b>{html.escape(v)}</b><span>{html.escape(label)}</span></div>")
    out.append("</div>")

    for suite, data in suites.items():
        summ = data["summary"]
        groups = list(summ)
        names: list[str] = []
        for per in summ.values():
            for n in per:
                if n not in names:
                    names.append(n)
        series = {n: [(summ[g][n]["pnl_mean"], summ[g][n]["pnl_ci95"]) if n in summ[g] else (0.0, 0.0)
                      for g in groups] for n in names}
        out.append(f"<h2>Suite: {html.escape(suite)} <small style='color:#64748b'>({data['mode']})</small></h2>")
        out.append(_legend(names))
        out.append(f"<div class='card'>{svg_bars(groups, series, 'Mean PnL by scenario (95% CI)')}</div>")
        out.append("<div class='card' style='margin-top:12px;overflow-x:auto'><table><tr><th>scenario</th>"
                   "<th>strategy</th><th>PnL mean</th><th>+/- CI</th><th>Sharpe</th><th>MaxDD</th>"
                   "<th>edge/lot</th><th>toxic share</th><th>max abs inv</th><th>P(PnL&gt;0)</th></tr>")
        for sc, per in summ.items():
            for n, s in per.items():
                cls = "pos" if s["pnl_mean"] >= 0 else "neg"
                out.append(f"<tr><td>{html.escape(sc)}</td><td>{html.escape(n)}</td>"
                           f"<td class='{cls}'>{_fmt(s['pnl_mean'])}</td><td>{_fmt(s['pnl_ci95'])}</td>"
                           f"<td>{s['sharpe_mean']:.2f}</td><td>{_fmt(s['max_dd_mean'])}</td>"
                           f"<td>{s['edge_per_lot']:.2f}</td><td>{s['toxic_share']:.2f}</td>"
                           f"<td>{s['max_abs_inv']}/{s['limit']}</td><td>{s['win_frac_positive']:.2f}</td></tr>")
        out.append("</table></div>")

        cs = [c for c in curves if c["suite"] == suite]
        if cs:
            out.append("<div class='grid2' style='margin-top:12px'>")
            shown = set()
            for c in cs:
                key = c["scenario"]
                if c["mode"] == "isolated":
                    # merge isolated runs of the same scenario/seed into one chart
                    if key in shown:
                        continue
                    shown.add(key)
                    same = [x for x in cs if x["scenario"] == key and x["seed"] == c["seed"]]
                    pnl = {k[4:]: v for x in same for k, v in x["curves"].items() if k.startswith("pnl:")}
                    inv = {k[4:]: v for x in same for k, v in x["curves"].items() if k.startswith("inv:")}
                else:
                    pnl = {k[4:]: v for k, v in c["curves"].items() if k.startswith("pnl:")}
                    inv = {k[4:]: v for k, v in c["curves"].items() if k.startswith("inv:")}
                price = {"fundamental": c["curves"]["fundamental"], "mid": c["curves"]["mid"]}
                title = "%s (seed %d): equity curve, mid-marked" % (key, c["seed"])
                out.append(f"<div class='card'>{svg_lines(pnl, title)}"
                           f"{svg_lines(inv, 'inventory (lots)', h=150)}"
                           f"{svg_lines(price, 'fundamental (dashed) vs mid', h=130, dashed=('fundamental',))}"
                           "</div>")
            out.append("</div>")
    out.append("</main></body></html>")
    return "".join(out)


def write_reports(agg: dict, curves: list[dict], spec: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = dict(agg)
    payload["spec"] = spec
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    (out_dir / "summary.md").write_text(summary_markdown(agg), encoding="utf-8")
    (out_dir / "dashboard.html").write_text(dashboard_html(agg, curves), encoding="utf-8")
