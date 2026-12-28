#!/usr/bin/env python3
"""Check the generated files: numbers, SVG safety, text fit, links and motion."""
import datetime as dt
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from fetch_data import parse_calendar, streaks  # noqa: E402

errors = []


def expect(ok, message):
    if not ok:
        errors.append(message)


# Numbers agree with the raw daily counts.
data = json.loads((ROOT / "data/profile.json").read_text())
today = dt.date.fromisoformat(data["as_of"])
window = {d: c for d, c, _ in data["calendar"]}
expect(sum(window.values()) == data["stats"]["contributions_12m"], "calendar total mismatch")
expect(all(data["history"].get(d, 0) == c for d, c in window.items()), "history and calendar disagree")
expect(streaks(data["history"], today) == (data["streak"]["current"], data["streak"]["longest"]), "streak mismatch")

# Streak edge cases.
D = dt.date
expect([s["days"] for s in streaks({}, D(2026, 1, 3))] == [0, 0], "empty history")
expect([s["days"] for s in streaks({"2025-12-31": 1, "2026-01-01": 2}, D(2026, 1, 2))] == [2, 2], "today still open")
expect([s["days"] for s in streaks({"2025-12-31": 1, "2026-01-01": 2}, D(2026, 1, 3))] == [0, 2], "missed day ends streak")
try:
    parse_calendar("<html></html>")
    errors.append("parser accepted a page without a calendar")
except ValueError:
    pass

# SVGs: well-formed, self-contained, no scripts, text inside the frame.
NS = "{http://www.w3.org/2000/svg}"


def walk(node, dx=0.0):
    m = re.search(r"translate\(([-\d.]+)", node.get("transform", ""))
    dx += float(m[1]) if m else 0
    if node.tag == NS + "text":
        yield dx, node
    for child in node:
        if child.tag != NS + "svg":
            yield from walk(child, dx)


readme = (ROOT / "README.md").read_text()
used = set(re.findall(r'(?:src|srcset)="([^"]+)"', readme))
svgs = sorted(ROOT / u for u in used if (ROOT / u).is_file())
for f in svgs:
    src = f.read_text()
    root = ET.fromstring(src)
    expect(not re.search(r"<script|<foreignObject|<image|\son\w+=|javascript:|@import|url\((?!#)|href=\"(?!#)", src, re.I), f"{f.name}: active or external content")
    ids = re.findall(r'\bid="([^"]+)"', src)
    expect(len(ids) == len(set(ids)), f"{f.name}: duplicate ids")
    expect(set(re.findall(r"url\(#([^)]+)\)", src)) <= set(ids), f"{f.name}: missing gradient")
    expect(root.find(NS + "title") is not None and root.find(NS + "desc") is not None, f"{f.name}: no title/desc")
    if "@keyframes" in src:
        expect("prefers-reduced-motion" in src, f"{f.name}: ignores reduced motion")
    if "-static" in f.name:
        expect("animation" not in src, f"{f.name}: still copy moves")
    width = float(root.get("width"))
    for dx, t in walk(root):
        length = len(t.text or "") * float(t.get("font-size")) * .61
        x = dx + float(t.get("x")) - {"middle": length / 2, "end": length}.get(t.get("text-anchor"), 0)
        expect(x >= 4 and x + length <= width - 4, f"{f.name}: text may overflow: {t.text!r}")

# README: every image exists and has alt text; only expected links.
expect(used and all((ROOT / u).is_file() for u in used), "README points at a missing image")
expect(all(re.search(r'alt="[^"]{8,}"', i) for i in re.findall(r"<img[^>]+>", readme)), "image without alt text")
expect(set(re.findall(r'href="([^"]+)"', readme)) == {"https://shantanudwivedi.dev", "https://github.com/shantanudwivedi1", "https://www.linkedin.com/in/shantanu-dwivedi-59b6721b7"}, "unexpected link")

print("\n".join(errors) or f"OK: {len(svgs)} SVGs, README and data all check out")
sys.exit(bool(errors))
