#!/usr/bin/env python3
"""
Quick DOT node text-fit checker for fixed-size Graphviz nodes.

What it does:
1) Parse global node defaults + per-node attributes from .dot.
2) Estimate if label text is too empty / balanced / likely overflow.
3) Check whether font size is in an A4-friendly range.

Default A4-friendly font range:
- min: 10.5 pt (Wuhao / around 5th-size Chinese print)
- max: 12.0 pt (Xiaosi / around 4th-size Chinese print)
"""

from __future__ import annotations

import argparse
import os
import re
from typing import Dict, Iterable, List, Optional, Tuple


RESERVED_IDS = {"node", "edge", "graph", "digraph", "subgraph", "strict"}


def read_text_with_fallback(path: str) -> str:
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def get_attr(attrs_str: str, key: str) -> Optional[str]:
    # Use word boundary so `width` does not match `penwidth`.
    pat = rf"\b{re.escape(key)}\b\s*=\s*(?:\"([^\"]*)\"|([^,\]\s]+))"
    m = re.search(pat, attrs_str)
    if not m:
        return None
    return m.group(1) if m.group(1) is not None else m.group(2)


def parse_margin(raw: Optional[str]) -> Tuple[float, float]:
    # Graphviz default node margin is close to 0.11,0.055 inches.
    if not raw:
        return 0.11, 0.055
    raw = raw.strip()
    if "," in raw:
        x, y = raw.split(",", 1)
        try:
            return float(x), float(y)
        except ValueError:
            return 0.11, 0.055
    try:
        v = float(raw)
        return v, v
    except ValueError:
        return 0.11, 0.055


def parse_dot_file(path: str) -> Tuple[Dict[str, str], List[Dict[str, str]]]:
    text = read_text_with_fallback(path)

    global_attrs: Dict[str, str] = {}
    m_global = re.search(r"(?ms)^\s*node\s*\[(.*?)\]\s*;?", text)
    if m_global:
        attrs = m_global.group(1)
        for k in ("fontsize", "width", "height", "fixedsize", "margin"):
            v = get_attr(attrs, k)
            if v is not None:
                global_attrs[k] = v

    nodes: List[Dict[str, str]] = []
    node_stmt = re.compile(r"(?ms)^\s*([A-Za-z_]\w*)\s*\[(.*?)\]\s*;?")
    for m in node_stmt.finditer(text):
        node_id = m.group(1)
        if node_id in RESERVED_IDS:
            continue

        attrs = m.group(2)
        label = get_attr(attrs, "label")
        if label is None:
            continue

        node: Dict[str, str] = {"name": node_id, "label": label}
        for k in ("fontsize", "width", "height", "fixedsize", "margin"):
            v = get_attr(attrs, k)
            if v is not None:
                node[k] = v
        nodes.append(node)

    return global_attrs, nodes


def estimate_fill_ratio(
    label: str,
    fontsize_pt: float,
    width_in: float,
    height_in: float,
    margin_x_in: float,
    margin_y_in: float,
) -> Tuple[float, float, float, Optional[str]]:
    lines = label.replace("\\n", "\n").split("\n")

    max_line_width_pt = 0.0
    for line in lines:
        w = 0.0
        for ch in line:
            # Roughly: CJK ~1em, Latin/punct ~0.55em
            w += fontsize_pt * (1.0 if ord(ch) > 0x7F else 0.55)
        max_line_width_pt = max(max_line_width_pt, w)

    text_height_pt = len(lines) * fontsize_pt * 1.3

    text_width_in = max_line_width_pt / 72.0
    text_height_in = text_height_pt / 72.0

    usable_w = width_in - 2.0 * margin_x_in
    usable_h = height_in - 2.0 * margin_y_in
    if usable_w <= 0 or usable_h <= 0:
        return 1.0, text_width_in, text_height_in, "non-positive usable area"

    width_ratio = text_width_in / usable_w
    height_ratio = text_height_in / usable_h
    fill_ratio = max(width_ratio, height_ratio)

    return fill_ratio, text_width_in, text_height_in, None


def classify_fill(fill_ratio: float) -> str:
    if fill_ratio < 0.35:
        return "TOO_EMPTY"
    if fill_ratio < 0.50:
        return "SPARSE"
    if fill_ratio <= 0.80:
        return "GOOD"
    if fill_ratio <= 1.00:
        return "TIGHT"
    return "OVERFLOW"


def analyze_file(path: str, font_min: float, font_max: float) -> Dict[str, object]:
    print("\n" + "=" * 72)
    print(f"File: {os.path.basename(path)}")
    print("=" * 72)

    g, nodes = parse_dot_file(path)

    d_font = float(g.get("fontsize", "14"))
    d_width = float(g.get("width", "0.75"))
    d_height = float(g.get("height", "0.5"))
    d_fixed = g.get("fixedsize", "false").lower()
    d_margin = parse_margin(g.get("margin"))

    print(
        f"Global node defaults: fontsize={d_font}, width={d_width}, "
        f"height={d_height}, fixedsize={d_fixed}, margin={d_margin[0]},{d_margin[1]}"
    )
    print(
        f"{'Node':<10} {'Ln':>3} {'MaxCh':>5} {'Fs':>5} {'W':>5} {'H':>5} "
        f"{'Fill':>7} {'Fit':>8} {'Font':>9}"
    )
    print("-" * 72)

    issues: List[Tuple[str, str, str]] = []
    fixed_nodes = 0

    for n in nodes:
        fs = float(n.get("fontsize", str(d_font)))
        w = float(n.get("width", str(d_width)))
        h = float(n.get("height", str(d_height)))
        fixed = n.get("fixedsize", d_fixed).lower() == "true"
        mx, my = parse_margin(n.get("margin", g.get("margin")))

        if not fixed:
            continue
        fixed_nodes += 1

        label = n["label"]
        lines = label.replace("\\n", "\n").split("\n")
        max_chars = max((len(x) for x in lines), default=0)

        fill, _, _, err = estimate_fill_ratio(label, fs, w, h, mx, my)
        fit = "ERR" if err else classify_fill(fill)

        if fs < font_min:
            font_state = "SMALL"
            issues.append((n["name"], "FONT", f"fontsize {fs:.1f} < {font_min:.1f}"))
        elif fs > font_max:
            font_state = "LARGE"
            issues.append((n["name"], "FONT", f"fontsize {fs:.1f} > {font_max:.1f}"))
        else:
            font_state = "OK"

        if fit in ("TOO_EMPTY", "SPARSE", "TIGHT", "OVERFLOW", "ERR"):
            issues.append((n["name"], "FIT", fit if not err else err))

        print(
            f"{n['name']:<10} {len(lines):>3} {max_chars:>5} {fs:>5.1f} "
            f"{w:>5.2f} {h:>5.2f} {fill:>6.0%} {fit:>8} {font_state:>9}"
        )

    if fixed_nodes == 0:
        print("No fixedsize=true nodes found.")

    if d_font < font_min:
        scale = font_min / d_font
        print(
            f"\nA4 suggestion: increase global node fontsize to {font_min:.1f}pt; "
            f"if you want similar fit, scale width/height by ~x{scale:.2f}."
        )

    return {
        "file": os.path.basename(path),
        "issues": issues,
        "fixed_nodes": fixed_nodes,
    }


def iter_dot_files(target: str) -> Iterable[str]:
    if os.path.isfile(target) and target.lower().endswith(".dot"):
        yield target
        return
    if os.path.isdir(target):
        for name in sorted(os.listdir(target)):
            if name.lower().endswith(".dot"):
                yield os.path.join(target, name)


def main() -> int:
    ap = argparse.ArgumentParser(description="Check Graphviz node text fit.")
    ap.add_argument("target", nargs="?", default=".", help="DOT file or folder")
    ap.add_argument("--font-min", type=float, default=10.5, help="A4 min font size")
    ap.add_argument("--font-max", type=float, default=12.0, help="A4 max font size")
    args = ap.parse_args()

    files = list(iter_dot_files(args.target))
    if not files:
        print("No .dot files found.")
        return 1

    all_issues: Dict[str, int] = {}
    for f in files:
        res = analyze_file(f, args.font_min, args.font_max)
        if res["issues"]:
            all_issues[res["file"]] = len(res["issues"])

    print("\n" + "=" * 72)
    print("Summary")
    print("=" * 72)
    if not all_issues:
        print("All checked nodes are within target font range and fit window.")
    else:
        for k, v in all_issues.items():
            print(f"- {k}: {v} flagged items")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
