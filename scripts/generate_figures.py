#!/usr/bin/env python3
"""Generate publication-grade vector SVG figures from results/pgfplots_data.json."""

from __future__ import annotations

import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "results" / "pgfplots_data.json"
ASSETS = ROOT / "assets"

FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

C_BG = "#ffffff"
C_BORDER = "#d0d7de"
C_TEXT = "#1f2328"
C_MUTED = "#57606a"
C_GRID = "#eaeef2"
C_BLUE = "#1b4f72"
C_TEAL = "#117864"
C_RED = "#c0392b"
C_ORANGE = "#d35400"
C_PURPLE = "#6c3483"
C_GRAY = "#566573"


def esc(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def svg_wrap(w: int, h: int, body: list[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" font-family="{FONT}">\n'
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" '
        f'fill="{C_BG}" stroke="{C_BORDER}" stroke-width="1"/>\n'
        + "\n".join(body)
        + "\n</svg>\n"
    )


def marker_svg(kind: str, cx: float, cy: float, color: str, r: float = 3.8) -> str:
    if kind == "circle":
        return f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{color}"/>'
    if kind == "ocircle":
        return (
            f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{C_BG}" '
            f'stroke="{color}" stroke-width="1.8"/>'
        )
    if kind == "square":
        s = r * 1.75
        return (
            f'  <rect x="{cx - s/2:.2f}" y="{cy - s/2:.2f}" '
            f'width="{s:.2f}" height="{s:.2f}" fill="{color}"/>'
        )
    if kind == "tri":
        pts = f"{cx:.2f},{cy - r*1.25:.2f} {cx - r*1.15:.2f},{cy + r*0.95:.2f} {cx + r*1.15:.2f},{cy + r*0.95:.2f}"
        return f'  <polygon points="{pts}" fill="{color}"/>'
    if kind == "otri":
        pts = f"{cx:.2f},{cy - r*1.25:.2f} {cx - r*1.15:.2f},{cy + r*0.95:.2f} {cx + r*1.15:.2f},{cy + r*0.95:.2f}"
        return f'  <polygon points="{pts}" fill="{C_BG}" stroke="{color}" stroke-width="1.6"/>'
    if kind == "diamond":
        pts = f"{cx:.2f},{cy - r*1.35:.2f} {cx + r*1.15:.2f},{cy:.2f} {cx:.2f},{cy + r*1.35:.2f} {cx - r*1.15:.2f},{cy:.2f}"
        return f'  <polygon points="{pts}" fill="{color}"/>'
    if kind == "star":
        # 5-point star
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + k * math.pi / 5
            rad = r * 1.55 if k % 2 == 0 else r * 0.65
            pts.append(f"{cx + rad * math.cos(ang):.2f},{cy + rad * math.sin(ang):.2f}")
        return f'  <polygon points="{" ".join(pts)}" fill="{color}"/>'
    if kind == "x":
        return (
            f'  <path d="M {cx-r:.2f} {cy-r:.2f} L {cx+r:.2f} {cy+r:.2f} '
            f'M {cx-r:.2f} {cy+r:.2f} L {cx+r:.2f} {cy-r:.2f}" '
            f'stroke="{color}" stroke-width="1.8"/>'
        )
    return ""


def draw_legend(
    x0: float,
    y0: float,
    cols: int,
    col_w: float,
    row_h: float,
    items: list[tuple[str, str, str, str, str]],
) -> list[str]:
    """items: (label, color, dash, marker_kind, kind='line'|'box'|'mark')"""
    out: list[str] = []
    rows = math.ceil(len(items) / cols)
    box_w = cols * col_w + 14
    box_h = rows * row_h + 10
    out.append(
        f'  <rect x="{x0:.1f}" y="{y0:.1f}" width="{box_w:.1f}" height="{box_h:.1f}" '
        f'rx="5" fill="#f6f8fa" stroke="{C_BORDER}" stroke-width="0.9"/>'
    )
    for idx, (label, color, dash, mkind, mode) in enumerate(items):
        r, c = divmod(idx, cols)
        lx = x0 + 9 + c * col_w
        ly = y0 + 13 + r * row_h
        if mode == "box":
            out.append(
                f'  <rect x="{lx:.1f}" y="{ly - 5.5:.1f}" width="14" height="9" '
                f'rx="1.5" fill="{color}"/>'
            )
        elif mode == "line":
            da = f' stroke-dasharray="{dash}"' if dash else ""
            out.append(
                f'  <line x1="{lx:.1f}" y1="{ly - 1:.1f}" x2="{lx + 20:.1f}" y2="{ly - 1:.1f}" '
                f'stroke="{color}" stroke-width="2.2"{da}/>'
            )
            if mkind:
                out.append(marker_svg(mkind, lx + 10, ly - 1, color, 3.2))
        elif mode == "mark":
            out.append(marker_svg(mkind, lx + 10, ly - 1, color, 3.6))
        out.append(
            f'  <text x="{lx + 25:.1f}" y="{ly + 2.5:.1f}" font-size="10.5" '
            f'fill="{C_TEXT}">{esc(label)}</text>'
        )
    return out


def make_hero_adversarial(data: dict) -> str:
    w, h = 1040, 445
    body: list[str] = []
    body.append(
        f'  <text x="{w/2:.1f}" y="27" text-anchor="middle" font-size="15.5" '
        f'font-weight="700" fill="{C_TEXT}">Adversarial Competitive Breakthroughs: Weight-Skew Immunity &amp; O(1) Scaling</text>'
    )

    # ---------------- Panel (a): Weight Skew ----------------
    ax, ay, aw, ah = 72.0, 148.0, 415.0, 232.0
    body.append(
        f'  <text x="{ax + aw/2:.1f}" y="52" text-anchor="middle" font-size="12.5" '
        f'font-weight="600" fill="{C_TEXT}">(a) Adversarial Weight-Skew Stress (N=2 Core / N=8 Padded)</text>'
    )
    leg_a = [
        ("Linear Greedy (1 + √W collapse)", C_RED, "", "square", "line"),
        ("Det. All-N UB (3 + 2√2 ≈ 5.83)", C_BLUE, "6,4", "", "line"),
        ("SqrtW-MA-CSIT (measured)", C_BLUE, "", "circle", "line"),
        ("SqrtW-WF UB (2 + √3 ≈ 3.73)", C_TEAL, "2.5,3", "", "line"),
        ("SqrtW-WF (measured)", C_TEAL, "", "tri", "line"),
        ("Exact N=2 Det. UB (2.00)", C_GRAY, "6,3,2,3", "", "line"),
    ]
    body.extend(draw_legend(ax - 8, 62, 2, 208, 19, leg_a))

    def map_xa(val: float) -> float:
        return ax + (math.log10(val) - 0.0) / 4.0 * aw

    def map_ya(val: float) -> float:
        lo, hi = math.log10(1.0), math.log10(140.0)
        return ay + ah - (math.log10(val) - lo) / (hi - lo) * ah

    # Grid & frame
    body.append(f'  <rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" fill="#fafbfc" stroke="{C_BORDER}" stroke-width="1"/>')
    for xv in [1, 10, 100, 1000, 10000]:
        px = map_xa(xv)
        body.append(f'  <line x1="{px:.1f}" y1="{ay}" x2="{px:.1f}" y2="{ay+ah}" stroke="{C_GRID}" stroke-width="1"/>')
        lbl = {1: "1", 10: "10", 100: "10²", 1000: "10³", 10000: "10⁴"}[xv]
        body.append(f'  <text x="{px:.1f}" y="{ay+ah+16}" text-anchor="middle" font-size="10.5" fill="{C_MUTED}">{lbl}</text>')
    for yv in [1, 2, 4, 10, 30, 100]:
        py = map_ya(yv)
        body.append(f'  <line x1="{ax}" y1="{py:.1f}" x2="{ax+aw}" y2="{py:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        body.append(f'  <text x="{ax-8}" y="{py+3.5:.1f}" text-anchor="end" font-size="10.5" fill="{C_MUTED}">{yv}×</text>')

    body.append(f'  <text x="{ax+aw/2:.1f}" y="{ay+ah+38}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{C_TEXT}">Weight skew W = max wᵢ / min wᵢ</text>')
    body.append(f'  <text x="20" y="{ay+ah/2:.1f}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{C_TEXT}" transform="rotate(-90 20 {ay+ah/2:.1f})">Cost / Exact Offline OPT</text>')

    # Horizontal ceilings
    for yv, col, dash in [(5.828427, C_BLUE, "6,4"), (3.732051, C_TEAL, "2.5,3"), (2.0, C_GRAY, "6,3,2,3")]:
        py = map_ya(yv)
        body.append(f'  <line x1="{ax}" y1="{py:.2f}" x2="{ax+aw}" y2="{py:.2f}" stroke="{col}" stroke-width="1.8" stroke-dasharray="{dash}"/>')

    meas = data["figure_2a"]["measurements"]["N=2"]
    for key, col, mk in [("Linear", C_RED, "square"), ("SqrtW-MA-CSIT", C_BLUE, "circle"), ("SqrtW-WF", C_TEAL, "tri")]:
        pts = [(map_xa(x), map_ya(y)) for x, y in meas[key]]
        d = " ".join(f"{'M' if i == 0 else 'L'} {x:.2f} {y:.2f}" for i, (x, y) in enumerate(pts))
        body.append(f'  <path d="{d}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        for x, y in pts:
            body.append(marker_svg(mk, x, y, col, 3.8))

    # Crisp callout annotations
    p_lin = (map_xa(10000), map_ya(101.0))
    body.append(f'  <text x="{p_lin[0]-8:.1f}" y="{p_lin[1]-7:.1f}" text-anchor="end" font-size="10.5" font-weight="700" fill="{C_RED}">101.00× OPT</text>')
    p_sq = (map_xa(10000), map_ya(1.50))
    body.append(f'  <text x="{p_sq[0]-8:.1f}" y="{p_sq[1]+14:.1f}" text-anchor="end" font-size="10" font-weight="700" fill="{C_BLUE}">1.50× (SqrtW)</text>')

    # ---------------- Panel (b): Scaling vs N ----------------
    bx, by, bw, bh = 586.0, 148.0, 415.0, 232.0
    body.append(
        f'  <text x="{bx + bw/2:.1f}" y="52" text-anchor="middle" font-size="12.5" '
        f'font-weight="600" fill="{C_TEXT}">(b) Competitive Ratio Scaling Across Network Size N</text>'
    )
    leg_b = [
        ("No-CSIT Ref. (2N²)", C_RED, "6,4", "", "line"),
        ("SqrtW-MA-CSIT All-N UB", C_BLUE, "", "", "line"),
        ("SqrtW-WF UB (2+√3; -36%)", C_TEAL, "", "", "line"),
        ("Halving Det. LB Lₘ", C_BLUE, "2.5,3", "ocircle", "line"),
        ("Rand. Asymptotic LB (>2.79)", C_PURPLE, "6,3,2,3", "", "line"),
        ("Exact d₂=2, d₃=2.477 / r₄<3.099", C_ORANGE, "", "diamond", "mark"),
    ]
    body.extend(draw_legend(bx - 8, 62, 2, 208, 19, leg_b))

    def map_xb(val: float) -> float:
        return bx + (math.log2(val) - 1.0) / 5.0 * bw

    def map_yb(val: float) -> float:
        lo, hi = math.log10(1.4), math.log10(13000.0)
        return by + bh - (math.log10(val) - lo) / (hi - lo) * bh

    body.append(f'  <rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#fafbfc" stroke="{C_BORDER}" stroke-width="1"/>')
    for xv in [2, 4, 8, 16, 32, 64]:
        px = map_xb(xv)
        body.append(f'  <line x1="{px:.1f}" y1="{by}" x2="{px:.1f}" y2="{by+bh}" stroke="{C_GRID}" stroke-width="1"/>')
        body.append(f'  <text x="{px:.1f}" y="{by+bh+16}" text-anchor="middle" font-size="10.5" fill="{C_MUTED}">{xv}</text>')
    for yv, lbl in [(2, "2"), (5, "5"), (10, "10"), (100, "10²"), (1000, "10³"), (10000, "10⁴")]:
        py = map_yb(yv)
        body.append(f'  <line x1="{bx}" y1="{py:.1f}" x2="{bx+bw}" y2="{py:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        body.append(f'  <text x="{bx-8}" y="{py+3.5:.1f}" text-anchor="end" font-size="10.5" fill="{C_MUTED}">{lbl}</text>')

    body.append(f'  <text x="{bx+bw/2:.1f}" y="{by+bh+38}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{C_TEXT}">Number of users N</text>')
    body.append(f'  <text x="{bx-48:.1f}" y="{by+bh/2:.1f}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{C_TEXT}" transform="rotate(-90 {bx-48:.1f} {by+bh/2:.1f})">Competitive ratio</text>')

    # No-CSIT 2N^2
    pts_no = [(map_xb(n), map_yb(2 * n * n)) for n in [2, 4, 8, 16, 32, 64]]
    d_no = " ".join(f"{'M' if i==0 else 'L'} {x:.2f} {y:.2f}" for i, (x, y) in enumerate(pts_no))
    body.append(f'  <path d="{d_no}" fill="none" stroke="{C_RED}" stroke-width="2.3" stroke-dasharray="6,4"/>')
    body.append(f'  <text x="{pts_no[-1][0]-6:.1f}" y="{pts_no[-1][1]+16:.1f}" text-anchor="end" font-size="10" font-weight="700" fill="{C_RED}">8,192× (No CSIT)</text>')

    # Det UB 3+2sqrt2
    y_det = map_yb(5.828427)
    body.append(f'  <line x1="{bx}" y1="{y_det:.2f}" x2="{bx+bw}" y2="{y_det:.2f}" stroke="{C_BLUE}" stroke-width="2.3"/>')
    body.append(f'  <text x="{bx+bw-4:.1f}" y="{y_det-5:.1f}" text-anchor="end" font-size="9.8" font-weight="700" fill="{C_BLUE}">3+2√2 ≈ 5.83</text>')

    # WF UB
    pts_wf = [(map_xb(2), map_yb(2.21525)), (map_xb(3), map_yb(3.732051)), (map_xb(64), map_yb(3.732051))]
    d_wf = " ".join(f"{'M' if i==0 else 'L'} {x:.2f} {y:.2f}" for i, (x, y) in enumerate(pts_wf))
    body.append(f'  <path d="{d_wf}" fill="none" stroke="{C_TEAL}" stroke-width="2.3"/>')
    body.append(f'  <text x="{bx+bw-4:.1f}" y="{map_yb(3.732051)-5:.1f}" text-anchor="end" font-size="9.8" font-weight="700" fill="{C_TEAL}">2+√3 ≈ 3.73</text>')

    # Rand LB
    y_rlb = map_yb(2.790372)
    body.append(f'  <line x1="{bx}" y1="{y_rlb:.2f}" x2="{bx+bw}" y2="{y_rlb:.2f}" stroke="{C_PURPLE}" stroke-width="1.9" stroke-dasharray="6,3,2,3"/>')

    # Halving LB
    hl = dict(data["figure_2b"]["unweighted_halving_lower"])
    pts_hl = [(map_xb(n), map_yb(hl[n])) for n in [2, 4, 8, 16, 32, 64]]
    d_hl = " ".join(f"{'M' if i==0 else 'L'} {x:.2f} {y:.2f}" for i, (x, y) in enumerate(pts_hl))
    body.append(f'  <path d="{d_hl}" fill="none" stroke="{C_BLUE}" stroke-width="1.9" stroke-dasharray="2.5,3"/>')
    for x, y in pts_hl:
        body.append(marker_svg("ocircle", x, y, C_BLUE, 3.3))

    # Exact d2, d3, r4
    body.append(marker_svg("diamond", map_xb(2), map_yb(2.0), C_ORANGE, 4.4))
    body.append(marker_svg("diamond", map_xb(3), map_yb(2.477033), C_ORANGE, 4.4))
    body.append(marker_svg("star", map_xb(4), map_yb(3.099266), C_TEXT, 4.4))

    return svg_wrap(w, h, body)


def make_wireless_tradeoff(data: dict) -> str:
    w, h = 1040, 425
    body: list[str] = []
    body.append(
        f'  <text x="{w/2:.1f}" y="27" text-anchor="middle" font-size="15.5" '
        f'font-weight="700" fill="{C_TEXT}">Realistic Nonstationary Wireless Performance &amp; Honest Robustness–Efficiency Frontier</text>'
    )

    # ---------------- Panel (a): GE Fading W=1000 ----------------
    ax, ay, aw, ah = 72.0, 128.0, 415.0, 232.0
    body.append(
        f'  <text x="{ax+aw/2:.1f}" y="52" text-anchor="middle" font-size="12.5" '
        f'font-weight="600" fill="{C_TEXT}">(a) Gilbert–Elliott Bursty Fading (W=1000, 20 Seeds)</text>'
    )
    leg_a = [
        ("RR-CSIT", C_GRAY, "6,4", "x", "line"),
        ("SqrtW-WF", C_TEAL, "2.5,3", "tri", "line"),
        ("MA-CSIT", C_PURPLE, "", "diamond", "line"),
        ("Linear", C_RED, "", "square", "line"),
        ("Max-Weight-CSIT", C_ORANGE, "5,3", "ocircle", "line"),
        ("SqrtW-MA-CSIT", C_BLUE, "", "circle", "line"),
    ]
    body.extend(draw_legend(ax - 8, 62, 3, 138, 19, leg_a))

    def map_xa(n: float) -> float:
        return ax + (n - 2.0) / 51.0 * aw

    def map_ya(v: float) -> float:
        return ay + ah - (v - 5.0) / 48.0 * ah

    body.append(f'  <rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" fill="#fafbfc" stroke="{C_BORDER}" stroke-width="1"/>')
    for xv in [5, 10, 20, 50]:
        px = map_xa(xv)
        body.append(f'  <line x1="{px:.1f}" y1="{ay}" x2="{px:.1f}" y2="{ay+ah}" stroke="{C_GRID}" stroke-width="1"/>')
        body.append(f'  <text x="{px:.1f}" y="{ay+ah+16}" text-anchor="middle" font-size="10.5" fill="{C_MUTED}">{xv}</text>')
    for yv in [10, 20, 30, 40, 50]:
        py = map_ya(yv)
        body.append(f'  <line x1="{ax}" y1="{py:.1f}" x2="{ax+aw}" y2="{py:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        body.append(f'  <text x="{ax-8}" y="{py+3.5:.1f}" text-anchor="end" font-size="10.5" fill="{C_MUTED}">{yv}</text>')

    body.append(f'  <text x="{ax+aw/2:.1f}" y="{ay+ah+38}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{C_TEXT}">Number of users N</text>')
    body.append(f'  <text x="20" y="{ay+ah/2:.1f}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{C_TEXT}" transform="rotate(-90 20 {ay+ah/2:.1f})">Normalized Weighted Mean AoI (slots)</text>')

    ge_rows = {
        t["N"]: t["policies"]
        for t in data["figure_3a"]["traces"]
        if t["family"] == "GE" and t["W"] == 1000
    }
    ns = [5, 10, 20, 50]
    series_spec = [
        ("RR-CSIT", C_GRAY, "6,4", "x"),
        ("SqrtW-WF", C_TEAL, "2.5,3", "tri"),
        ("MA-CSIT", C_PURPLE, "", "diamond"),
        ("Linear", C_RED, "", "square"),
        ("Max-Weight-CSIT", C_ORANGE, "5,3", "ocircle"),
        ("SqrtW-MA-CSIT", C_BLUE, "", "circle"),
    ]
    for pol, col, dash, mk in series_spec:
        pts = [(map_xa(n), map_ya(ge_rows[n][pol]["mean"])) for n in ns]
        d = " ".join(f"{'M' if i==0 else 'L'} {x:.2f} {y:.2f}" for i, (x, y) in enumerate(pts))
        da = f' stroke-dasharray="{dash}"' if dash else ""
        body.append(f'  <path d="{d}" fill="none" stroke="{col}" stroke-width="2.2"{da}/>')
        for x, y in pts:
            body.append(marker_svg(mk, x, y, col, 3.6))

    # Annotation -21.6% vs Linear
    p_lin50 = (map_xa(50), map_ya(ge_rows[50]["Linear"]["mean"]))
    p_sq50 = (map_xa(50), map_ya(ge_rows[50]["SqrtW-MA-CSIT"]["mean"]))
    body.append(f'  <text x="{p_sq50[0]-12:.1f}" y="{p_sq50[1]+16:.1f}" text-anchor="end" font-size="10" font-weight="700" fill="{C_BLUE}">-21.6% vs. Linear</text>')

    # ---------------- Panel (b): Paired Delta vs Max-Weight ----------------
    bx, by, bw, bh = 586.0, 128.0, 415.0, 232.0
    body.append(
        f'  <text x="{bx+bw/2:.1f}" y="52" text-anchor="middle" font-size="12.5" '
        f'font-weight="600" fill="{C_TEXT}">(b) Paired Δ vs. Same-CSIT Max-Weight (N=50)</text>'
    )
    leg_b = [
        ("SqrtW-MA-CSIT (≤ 0.26%)", C_BLUE, "", "", "box"),
        ("Linear Greedy", C_RED, "", "", "box"),
        ("SqrtW-WF (tradeoff)", C_TEAL, "", "", "box"),
    ]
    body.extend(draw_legend(bx - 8, 62, 3, 138, 19, leg_b))

    def map_yb(v: float) -> float:
        return by + bh - (v - 0.0) / 100.0 * bh

    body.append(f'  <rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#fafbfc" stroke="{C_BORDER}" stroke-width="1"/>')
    for yv in [0, 20, 40, 60, 80, 100]:
        py = map_yb(yv)
        body.append(f'  <line x1="{bx}" y1="{py:.1f}" x2="{bx+bw}" y2="{py:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        body.append(f'  <text x="{bx-8}" y="{py+3.5:.1f}" text-anchor="end" font-size="10.5" fill="{C_MUTED}">+{yv}%</text>')

    body.append(f'  <text x="{bx-48:.1f}" y="{by+bh/2:.1f}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{C_TEXT}" transform="rotate(-90 {bx-48:.1f} {by+bh/2:.1f})">Paired Δ vs. Max-Weight (%)</text>')

    groups = [
        ("Stationary\n(W=16)", 0.020, 12.918, 90.000),
        ("GE Fading\n(W=1000)", 0.259, 27.858, 64.107),
        ("Jam Low\n(W=1000)", 0.138, 50.444, 82.068),
        ("Jam High\n(W=1000)", 0.174, 2.379, 50.870),
    ]
    bar_w = 24.0
    gap = 4.0
    for gi, (lbl, v_sq, v_lin, v_wf) in enumerate(groups):
        cx = bx + (gi + 0.5) * (bw / len(groups))
        vals = [(v_sq, C_BLUE, f"+{v_sq:.2f}%"), (v_lin, C_RED, f"+{v_lin:.1f}%"), (v_wf, C_TEAL, f"+{v_wf:.1f}%")]
        for bi, (val, col, txt) in enumerate(vals):
            x_left = cx + (bi - 1) * (bar_w + gap) - bar_w / 2
            y_top = map_yb(val)
            bh_px = max(2.2, by + bh - y_top)
            body.append(f'  <rect x="{x_left:.1f}" y="{by+bh-bh_px:.1f}" width="{bar_w:.1f}" height="{bh_px:.1f}" rx="2" fill="{col}"/>')
            body.append(f'  <text x="{x_left+bar_w/2:.1f}" y="{by+bh-bh_px-4:.1f}" text-anchor="middle" font-size="8.6" font-weight="600" fill="{col}">{txt}</text>')
        for li, part in enumerate(lbl.split("\n")):
            body.append(f'  <text x="{cx:.1f}" y="{by+bh+15+li*13:.1f}" text-anchor="middle" font-size="10" fill="{C_TEXT}">{esc(part)}</text>')

    return svg_wrap(w, h, body)


def make_latency(data: dict) -> str:
    w, h = 760, 390
    body: list[str] = []
    body.append(
        f'  <text x="{w/2:.1f}" y="27" text-anchor="middle" font-size="14.5" '
        f'font-weight="700" fill="{C_TEXT}">Compiled C++17 (-O3) Scheduling Kernel Latency (N = 2 … 1024)</text>'
    )
    ax, ay, aw, ah = 78.0, 108.0, 646.0, 224.0
    leg = [
        ("SqrtW-MA-CSIT (p = 0.55)", C_BLUE, "", "circle", "line"),
        ("SqrtW-MA-CSIT (dense)", C_BLUE, "6,4", "ocircle", "line"),
        ("SqrtW-WF (p = 0.55)", C_TEAL, "", "tri", "line"),
        ("SqrtW-WF (dense)", C_TEAL, "6,4", "otri", "line"),
    ]
    body.extend(draw_legend(ax + 30, 42, 2, 275, 19, leg))

    def map_x(n: float) -> float:
        return ax + (math.log2(n) - 1.0) / 9.0 * aw

    def map_y(v: float) -> float:
        lo, hi = math.log10(0.004), math.log10(800.0)
        return ay + ah - (math.log10(v) - lo) / (hi - lo) * ah

    body.append(f'  <rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" fill="#fafbfc" stroke="{C_BORDER}" stroke-width="1"/>')
    for n in [2, 4, 8, 16, 32, 64, 128, 256, 512, 1024]:
        px = map_x(n)
        body.append(f'  <line x1="{px:.1f}" y1="{ay}" x2="{px:.1f}" y2="{ay+ah}" stroke="{C_GRID}" stroke-width="1"/>')
        body.append(f'  <text x="{px:.1f}" y="{ay+ah+16}" text-anchor="middle" font-size="10.5" fill="{C_MUTED}">{n}</text>')
    for yv, lbl in [(0.01, "0.01"), (0.1, "0.1"), (1, "1"), (10, "10"), (100, "100"), (500, "500")]:
        py = map_y(yv)
        body.append(f'  <line x1="{ax}" y1="{py:.1f}" x2="{ax+aw}" y2="{py:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        body.append(f'  <text x="{ax-8}" y="{py+3.5:.1f}" text-anchor="end" font-size="10.5" fill="{C_MUTED}">{lbl}</text>')

    body.append(f'  <text x="{ax+aw/2:.1f}" y="{ay+ah+38}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{C_TEXT}">Number of users N</text>')
    body.append(f'  <text x="22" y="{ay+ah/2:.1f}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{C_TEXT}" transform="rotate(-90 22 {ay+ah/2:.1f})">Median host kernel latency (µs / slot)</text>')

    # 5G NR 30 kHz slot reference = 500 us
    y5g = map_y(500.0)
    body.append(f'  <line x1="{ax}" y1="{y5g:.2f}" x2="{ax+aw}" y2="{y5g:.2f}" stroke="{C_ORANGE}" stroke-width="1.6" stroke-dasharray="5,4"/>')
    body.append(f'  <text x="{ax+8:.1f}" y="{y5g+13:.1f}" font-size="10" font-weight="600" fill="{C_ORANGE}">5G NR 30 kHz slot reference (500 µs) — &gt;280× kernel headroom at N=1024</text>')

    cpp = data["figure_4"]["cpp"]
    specs = [
        ("p=.55", "SqrtW-MA-CSIT", C_BLUE, "", "circle"),
        ("dense", "SqrtW-MA-CSIT", C_BLUE, "6,4", "ocircle"),
        ("p=.55", "SqrtW-WF", C_TEAL, "", "tri"),
        ("dense", "SqrtW-WF", C_TEAL, "6,4", "otri"),
    ]
    for load, pol, col, dash, mk in specs:
        pts = [(map_x(n), map_y(v)) for n, v in cpp[load][pol]]
        d = " ".join(f"{'M' if i==0 else 'L'} {x:.2f} {y:.2f}" for i, (x, y) in enumerate(pts))
        da = f' stroke-dasharray="{dash}"' if dash else ""
        body.append(f'  <path d="{d}" fill="none" stroke="{col}" stroke-width="2.3"{da}/>')
        for x, y in pts:
            body.append(marker_svg(mk, x, y, col, 3.6))

    # End callouts at N=1024
    v_ma_lo = cpp["p=.55"]["SqrtW-MA-CSIT"][-1][1]
    v_ma_hi = cpp["dense"]["SqrtW-MA-CSIT"][-1][1]
    v_wf_lo = cpp["dense"]["SqrtW-WF"][-1][1]
    v_wf_hi = cpp["p=.55"]["SqrtW-WF"][-1][1]
    body.append(f'  <text x="{map_x(1024)-10:.1f}" y="{map_y(v_ma_lo)+16:.1f}" text-anchor="end" font-size="10" font-weight="700" fill="{C_BLUE}">{v_ma_lo:.2f}–{v_ma_hi:.2f} µs (4.2 KB)</text>')
    body.append(f'  <text x="{map_x(1024)-10:.1f}" y="{map_y(v_wf_hi)-8:.1f}" text-anchor="end" font-size="10" font-weight="700" fill="{C_TEAL}">{v_wf_lo:.2f}–{v_wf_hi:.2f} µs (28.8 KB)</text>')

    return svg_wrap(w, h, body)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    outputs = {
        "fig_adversarial_breakthrough.svg": make_hero_adversarial(data),
        "fig_wireless_tradeoff.svg": make_wireless_tradeoff(data),
        "fig_kernel_latency.svg": make_latency(data),
    }
    for name, content in outputs.items():
        ET.fromstring(content)  # validate well-formed XML
        (ASSETS / name).write_text(content, encoding="utf-8")
        print(f"Generated valid SVG: assets/{name} ({len(content):,} bytes)")


if __name__ == "__main__":
    main()
