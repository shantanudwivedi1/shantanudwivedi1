#!/usr/bin/env python3
"""Draw every README panel as a self-contained SVG and write README.md.

Reads data/profile.json only; makes no network requests. Standard library only.
Each panel is drawn twice (desktop / mobile). Moving panels also get a still copy.
"""
import datetime as dt
import html
import json
import math
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = json.loads((ROOT / "data" / "profile.json").read_text())

# ---------------------------------------------------------------- palette
BG, CARD, LINE = "#0e1211", "#141a18", "#26302c"
TEXT, MUTED, GREEN = "#e9f0ec", "#93a39a", "#7ddc92"
RAMP = ["#1d2623", "#1f5232", "#2f8149", "#4fb56a", "#96edaa"]  # 0 = empty
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
W, M = 840, 390  # desktop / mobile width

# ---------------------------------------------------------------- content
SKILLS = [  # (folder, title, icons, supporting tools) - each one is used in a public repo or on the portfolio
    ("languages", "Languages", ["TypeScript", "JavaScript", "Python", "Java", "SQL", "HTML5", "CSS3"], "Java for data structures and algorithms"),
    ("frontend", "Frontend", ["React", "Next.js", "Tailwind", "Vite"], "React Router · shadcn/ui · Axios"),
    ("backend", "Backend", ["Node.js", "Express", "FastAPI", "REST"], "JWT · bcrypt · Helmet · Uvicorn"),
    ("databases", "Databases", ["MongoDB", "SQLite", "Prisma"], "Mongoose · MongoDB Atlas"),
    ("real-time", "Real-time", ["Socket.IO", "WebRTC"], "MediaRecorder · live rooms and chat"),
    ("ai-geospatial", "AI & geospatial", ["Qwen3-VL", "Ollama", "NumPy", "Rasterio", "Leaflet"], "CVA + Otsu change detection · satellite imagery"),
    ("ship-and-test", "Deployment, tools & testing", ["Vercel", "Render", "Git", "GitHub", "pytest", "Playwright", "ESLint", "Ruff", "uv"], "Zod · Oxlint · Resend"),
]
GLYPHS = {"SQL": "SQL", "REST": "{ }", "Rasterio": "GEO"}
LOG = [  # (when, title, detail, on project branch)
    ("2025–27", "Master of Computer Applications", "KIET Group of Institutions, Ghaziabad", False),
    ("2026", "SatQueryAI", "satellite image Q&A, change detection", True),
    ("2026", "ConnectX", "WebRTC video rooms with live chat", True),
    ("Jun–Jul 26", "Web development intern", "Comity Technologies · MERN prototype", False),
    ("2021–24", "B.Sc. Mathematics & Statistics", "the habit of checking assumptions", False),
]
SITE = "https://shantanudwivedi.dev"
GITHUB = "https://github.com/shantanudwivedi1"
LINKEDIN = "https://www.linkedin.com/in/shantanu-dwivedi-59b6721b7"

# ---------------------------------------------------------------- helpers
esc = lambda s: html.escape(str(s), quote=True)
day = dt.date.fromisoformat


def short(d, year=False):
    d = day(d) if isinstance(d, str) else d
    return f"{d:%b} {d.day}" + (f", {d.year}" if year else "")


def span(s):
    if not s["days"]:
        return "none"
    a, b = day(s["start"]), day(s["end"])
    if a == b:
        return short(b, True)
    if a.year != b.year:
        return f"{short(a, True)} – {short(b, True)}"
    return f"{short(a)} – {b.day if a.month == b.month else short(b)}, {b.year}"


def plural(n, word):
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def text(x, y, s, size=13, fill=TEXT, weight=400, anchor="start"):
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}"' + \
        (f' font-weight="{weight}"' if weight != 400 else "") + \
        (f' text-anchor="{anchor}"' if anchor != "start" else "") + f">{esc(s)}</text>"


def rect(x, y, w, h, fill, r=0, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r}" fill="{fill}" {extra}/>'


def pixels(cells, step, size, fill, x=0, y=0, extra=""):
    """Many equal squares as one path: cells are (column, row)."""
    d = "".join(f"M{x + c * step:g} {y + r * step:g}h{size:g}v{size:g}h-{size:g}z" for c, r in cells)
    return f'<path fill="{fill}" d="{d}" {extra}/>' if d else ""


def panel(w, h, title, desc, body, style=""):
    css = f"text{{font-family:{FONT};white-space:pre}}" + style
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-labelledby="t d"><title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc><style>{css}</style>'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{BG}" stroke="{LINE}"/>{body}</svg>\n')


def heading(w, title, note, mobile=False):
    """Four-pixel mark, section title, and its scope (right on desktop, below on mobile)."""
    mark = pixels([(0, 0)], 7, 6, RAMP[4], 20, 20) + pixels([(1, 0), (0, 1)], 7, 6, RAMP[3], 20, 20) + pixels([(1, 1)], 7, 6, RAMP[2], 20, 20)
    out = mark + text(42, 32, title, 15, TEXT, 700)
    return out + (text(20, 54, note, 12, MUTED) if mobile else text(w - 20, 32, note, 12, MUTED, anchor="end"))


def save(name, svg):
    (ASSETS / f"{name}.svg").write_text(svg)


MOTION_OFF = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"

# ---------------------------------------------------------------- hero
def block(c, r, w, h):
    """Every (column, row) in a rectangle."""
    return [(x, y) for y in range(r, r + h) for x in range(c, c + w)]


# One row per line of code: (indent, [(length, colour)]). Abstract blocks, not real source.
CODE = [
    (0, [(4, "k"), (6, "n")]),
    (2, [(3, "k"), (5, "t"), (4, "s")]),
    (2, [(6, "n"), (3, "t")]),
    (4, [(4, "s"), (7, "t")]),
    (4, [(3, "k"), (5, "n")]),
    (2, [(5, "t"), (3, "s"), (4, "n")]),
    (0, [(2, "t")]),
]
TYPED = [(3, "k"), (5, "n"), (4, "s")]  # the line being typed


def workstation(px, moving):
    """A developer typing at a desk, on a 60 x 50 pixel grid."""
    ink = {"k": "#7ddc92", "n": "#e9f0ec", "t": "#4fb56a", "s": "#8fa89a"}
    skin, skin_lit, skin_dim = "#9db8a8", "#c6dccf", "#78937f"
    hair, hair_lit = "#3a4f45", "#55705f"
    hood, hood_dim, sleeve, sleeve_lit = "#26683d", "#1c4d2e", "#3b9455", "#4fb56a"
    screen = "#121c18"

    glow = 'class="glow"'

    def put(cells, fill, extra=""):
        return pixels(cells, px, px - .5, fill, extra=extra)

    out = put(block(1, 49, 58, 1), LINE)
    # Chair, behind the figure.
    out += put(block(4, 21, 3, 17), "#33413b") + put(block(4, 21, 1, 17), "#465850")
    out += put(block(5, 39, 17, 2), "#465850") + put(block(12, 41, 2, 5), "#33413b")
    out += put(block(6, 46, 14, 1), "#465850") + put([(6, 47), (7, 47), (12, 47), (13, 47), (18, 47), (19, 47)], "#5d6f66")
    # Legs and shoes.
    out += put(block(9, 35, 18, 4), "#2b3833") + put(block(23, 39, 4, 8), "#2b3833") + put(block(26, 37, 1, 10), "#3d4e47")
    out += put(block(23, 47, 7, 1), "#e9f0ec") + put(block(23, 48, 8, 1), "#93a39a")
    # Torso, with the hood resting behind the neck.
    body = block(10, 20, 8, 1) + block(9, 21, 10, 1) + block(8, 22, 12, 13) + block(9, 35, 11, 2)
    out += put(body, hood) + put(block(8, 22, 2, 13) + block(9, 35, 2, 2) + block(9, 20, 5, 2), hood_dim) + put(block(19, 23, 1, 12), sleeve)
    # Head in profile.
    out += put(block(14, 17, 4, 3), skin_dim)
    out += put(block(13, 8, 9, 8) + block(15, 16, 6, 1) + [(22, 12), (22, 13)], skin)
    out += put(block(21, 9, 1, 6), skin_lit, glow) + put([(22, 12), (22, 13)], skin_lit)
    out += put([(20, 11)], "#17201c") + put([(19, 9), (20, 9)], hair) + put([(20, 14), (21, 14)] + block(15, 16, 5, 1), skin_dim)
    out += put(block(13, 5, 7, 1) + block(12, 6, 10, 2) + block(11, 8, 9, 1) + [(20, 8), (22, 7)] + block(11, 9, 5, 5) + block(12, 14, 3, 3), hair)
    out += put(block(14, 5, 5, 1) + block(17, 6, 4, 1) + [(20, 7), (21, 7)], hair_lit)
    # Headphones.
    out += put(block(14, 4, 4, 1) + [(13, 5), (14, 5), (17, 5), (18, 5)] + block(15, 6, 1, 4), "#93a39a")
    out += put(block(14, 10, 4, 5), RAMP[3]) + put(block(15, 11, 2, 3), RAMP[4])

    # Monitor, with a deeper lower bezel and a power light.
    frame, glass = block(33, 7, 26, 23), block(34, 8, 24, 20)
    out += put(block(45, 30, 3, 5), "#465850") + put(block(41, 35, 11, 1), "#5d6f66")
    out += put(frame, "#5d6f66") + put(glass, screen) + f'<g opacity=".28">{put(glass, "#1f5232", glow)}</g>' + put([(56, 28)], RAMP[4])
    left, line0 = 38, 10
    out += put([(35, line0 + i * 2) for i in range(len(CODE) + 1)], "#3a4a43")  # line numbers
    for i, (indent, parts) in enumerate(CODE):
        col = left + indent
        for length, tone in parts:
            out += put(block(col, line0 + i * 2, length, 1), ink[tone])
            col += length + 1
    row, col, line = line0 + len(CODE) * 2, left, ""
    for length, tone in TYPED:
        line += put(block(col, row, length, 1), ink[tone])
        col += length + 1
    caret = rect(col * px, (row - .3) * px, px - 1, 1.6 * px, TEXT, 0, 'class="caret"')
    if moving:  # a clip slides right with the caret while the line itself stays put
        out += f'<clipPath id="line"><rect x="{left * px}" y="{row * px}" width="{(col - left) * px}" height="{px}"/></clipPath>'
        out += f'<g class="type"><g clip-path="url(#line)"><g class="hold">{line}</g></g>{caret}</g>'
    else:
        out += line + caret

    # Desk, keyboard and mug.
    out += put(block(22, 36, 37, 1), "#93a39a") + put(block(22, 37, 37, 1), "#465850") + put(block(55, 38, 2, 11), "#33413b")
    out += put(block(54, 32, 3, 4), RAMP[2]) + put([(57, 33), (57, 34)], RAMP[2]) + put(block(54, 32, 3, 1), RAMP[3])
    out += put(block(26, 35, 13, 1), "#5d6f66") + put([(c, 34) for c in range(27, 38)], "#33413b")
    for i, c in enumerate((28, 33, 30, 35)):
        out += put([(c, 34)], RAMP[4], f'class="key k{i}"')
    # Arms last: the far hand, then the near sleeve, forearm and hand.
    out += f'<g class="far">{put(block(31, 32, 4, 1) + [(34, 33)], skin_dim)}</g>' + put(block(20, 30, 11, 2), hood_dim)
    out += put(block(13, 22, 5, 3) + block(13, 25, 5, 3) + block(14, 28, 5, 3) + block(15, 31, 12, 3), sleeve)
    out += put(block(17, 23, 1, 5) + block(18, 28, 1, 3) + block(19, 31, 7, 1), sleeve_lit) + put(block(26, 31, 1, 3), hood_dim)
    out += f'<g class="near">{put(block(27, 31, 3, 2) + block(29, 32, 2, 1), skin)}{put([(28, 33), (30, 33)], skin)}{put(block(27, 31, 3, 1), skin_lit)}</g>'
    return out


def hero(mobile, moving):
    w, h, px = (M, 532, 5) if mobile else (W, 306, 5)
    bar = f'<path d="M1 34h{w - 2}" stroke="{LINE}"/>' + pixels([(0, 0)], 1, 8, RAMP[2], 20, 13) + pixels([(0, 0)], 1, 8, RAMP[3], 34, 13) + pixels([(0, 0)], 1, 8, RAMP[4], 48, 13)
    bar += text(70, 22, "shantanu@github: ~", 12, MUTED)
    if not mobile:
        bar += text(w - 20, 22, "Ghaziabad, India", 12, MUTED, anchor="end")
    x, y = (24, 326) if mobile else (374, 88)
    size = 31 if mobile else 40
    body = bar + f'<g transform="translate({45 if mobile else 38} 42)">{workstation(px, moving)}</g>'
    body += text(x, y, "$", 13, GREEN, 700) + text(x + 16, y, "whoami", 13, MUTED)
    body += text(x, y + (40 if mobile else 48), "Shantanu Dwivedi", size, TEXT, 700)
    body += text(x, y + (68 if mobile else 82), "Software Developer", 17, GREEN, 700)
    body += text(x, y + (92 if mobile else 106), "Full Stack & AI-powered applications", 14 if mobile else 15, TEXT)
    intro = ["MCA student, class of 2027. I build", "full-stack applications, reliable APIs", "and AI-powered tools."] if mobile else \
        ["MCA student, class of 2027. I build full-stack", "applications, reliable APIs and AI-powered tools."]
    for i, line in enumerate(intro):
        body += text(x, y + (122 if mobile else 138) + i * 20, line, 13, MUTED)
    cy = y + (190 if mobile else 188)
    body += text(x, cy, "$", 13, GREEN, 700) + rect(x + 16, cy - 11, 8, 14, GREEN, 0, 'class="cursor"')
    style = ""
    if moving:
        cols = sum(n + 1 for n, _ in TYPED)
        style = (  # every cycle divides 6 s, so the whole scene loops cleanly
            f".type{{animation:type 6s steps({cols}) infinite}}@keyframes type{{0%{{transform:translateX(-{cols * px}px)}}70%,100%{{transform:none}}}}"
            f".hold{{animation:hold 6s steps({cols}) infinite}}@keyframes hold{{0%{{transform:translateX({cols * px}px)}}70%,100%{{transform:none}}}}"
            ".near{animation:near 1.5s steps(1) infinite}@keyframes near{0%,40%,80%{transform:none}20%,60%{transform:translateY(-3px)}}"
            ".far{animation:far 1.5s steps(1) infinite}@keyframes far{0%,40%,80%{transform:translateY(-3px)}20%,60%{transform:none}}"
            ".key{animation:key 1.5s steps(1) infinite}@keyframes key{0%{opacity:1}20%,100%{opacity:0}}"
            ".k1{animation-delay:-1.2s}.k2{animation-delay:-.9s}.k3{animation-delay:-.6s}"
            ".glow{animation:glow 6s ease-in-out infinite}@keyframes glow{50%{opacity:.55}}"
            ".caret,.cursor{animation:blink 1.5s steps(1) infinite}@keyframes blink{50%{opacity:0}}" + MOTION_OFF)
    return panel(w, h, "Shantanu Dwivedi, Software Developer", "Pixel illustration of a developer typing at a desk, with code on the monitor, beside a short introduction.", body, style)


# ---------------------------------------------------------------- about
def about(mobile):
    w = M if mobile else W
    step, top = (66, 96) if mobile else (42, 92)
    h = top + step * (len(LOG) - 1) + (60 if mobile else 34)
    body = heading(w, "About", "journey, newest first") if not mobile else heading(w, "About", "")
    body += text(20, 60, "$", 13, GREEN, 700) + text(36, 60, "git log --graph --all", 13, MUTED)
    trunk, branch = 26, 44
    ys = [top + i * step - 4 for i in range(len(LOG))]
    side = [y for y, row in zip(ys, LOG) if row[3]]
    body += f'<path d="M{trunk} {ys[0]}V{ys[-1]}" stroke="{RAMP[2]}" stroke-width="2"/>'
    body += f'<path d="M{trunk} {side[0] - 26}H{branch}V{side[-1] + 24}H{trunk}" fill="none" stroke="{RAMP[3]}" stroke-width="2"/>'
    for y, (when, title, detail, project) in zip(ys, LOG):
        head = title.startswith("Master")
        body += rect((branch if project else trunk) - 5, y - 5, 10, 10, RAMP[4] if head else RAMP[3], 1, f'stroke="{BG}" stroke-width="2"')
        if mobile:
            body += text(64, y + 4, title, 13, TEXT, 700) + text(64, y + 22, detail, 12, MUTED) + text(64, y + 39, when, 12, GREEN)
        else:
            body += text(66, y + 4, when, 13, GREEN) + text(166, y + 4, title, 13, TEXT, 700) + text(w - 20, y + 4, detail, 13, MUTED, anchor="end")
    return panel(w, h, "About, drawn as a Git log", "; ".join(f"{a}: {b}, {c}" for a, b, c, _ in LOG), body)


# ---------------------------------------------------------------- stats
def stat_items():
    s = DATA["stats"]
    return [
        (s["contributions_12m"], "contributions", "last 12 months"),
        (s["active_days_12m"], "active days", "last 12 months"),
        (s["commits"], "commits", "all-time public"),
        (s["pull_requests"], "pull requests", "all-time public"),
        (s["public_repos"], "public repos", "today"),
        (s["stars"], "stars earned" if s["stars"] != 1 else "star earned", "on my repos"),
    ]


def stats(mobile):
    w, cols = (M, 2) if mobile else (W, 6)
    items, gap = stat_items(), 10
    cw, ch, top = (w - 40 - gap * (cols - 1)) / cols, 92, 50
    h = top + math.ceil(len(items) / cols) * (ch + gap) + 10
    body = heading(w, "Stats", "" if mobile else f"as of {short(DATA['as_of'], True)}")
    for i, (n, label, scope) in enumerate(items):
        x, y = 20 + i % cols * (cw + gap), top + i // cols * (ch + gap)
        body += rect(x, y, cw, ch, CARD, 6) + text(x + 12, y + 38, f"{n:,}", 28, TEXT, 700)
        body += text(x + 12, y + 60, label, 12, GREEN) + text(x + 12, y + 78, scope, 11, MUTED)
    return panel(w, h, "GitHub stats", "; ".join(f"{n} {a}, {b}" for n, a, b in items), body)


# ---------------------------------------------------------------- languages
def language_totals():
    totals = {}
    for langs in DATA["languages"].values():
        for k, v in langs.items():
            totals[k] = totals.get(k, 0) + v
    everything = sum(totals.values()) or 1
    return [(k, v / everything * 100) for k, v in sorted(totals.items(), key=lambda kv: -kv[1])]


pct = lambda v: "<1%" if 0 < v < 1 else f"{v:.1f}%"


def languages(mobile):
    w = M if mobile else W
    top5 = language_totals()[:5]
    repos = sorted(DATA["languages"].items(), key=lambda kv: -sum(kv[1].values()))[:12]
    n, scope = len(DATA["languages"]), "share of code by bytes"
    body = heading(w, "Languages", scope if mobile else f"{scope} · {n} public repos with code")
    # Pixel bars: 1 column = 1 point of share (2 above 50%), on a common scale.
    y0, biggest = (82 if mobile else 74), max((v for _, v in top5), default=0)
    unit = 1 if biggest <= 50 else 2
    squares = max(1, math.ceil(biggest / unit))
    step = min(8, (w - 40 if mobile else 330) / squares)
    for i, (name, v) in enumerate(top5):
        y = y0 + i * 41
        body += text(20, y, name, 13, TEXT) + text(w - 20 if mobile else 350, y, pct(v), 13, TEXT, 700, "end")
        filled = max(1, round(v / unit))
        body += pixels([(c, r) for c in range(squares) for r in range(2)], step, step - 1.5, RAMP[0], 20, y + 7)
        body += pixels([(c, r) for c in range(filled) for r in range(2)], step, step - 1.5, RAMP[3], 20, y + 7)
    base = y0 + len(top5) * 41
    body += text(20, base, f"1 column = {unit}%", 11, MUTED)
    # Heatmap: each row is one repository, shaded by that repository's own mix.
    hx, hy = (20, base + 34) if mobile else (400, 74)
    name_w, cell, rh = (120, 46, 19) if mobile else (150, 54, 17)
    body += text(hx, hy, "repo × language", 12, MUTED)
    codes = {"JavaScript": "JS", "TypeScript": "TS", "Python": "Py"}
    for j, (lang, _) in enumerate(top5):
        body += text(hx + name_w + j * cell + (cell - 3) / 2, hy, codes.get(lang, lang[:5]), 12, MUTED, anchor="middle")
    for i, (repo, langs) in enumerate(repos):
        y, total = hy + 10 + i * rh, sum(langs.values())
        body += text(hx, y + 12, repo if len(repo) <= 15 else repo[:14] + "…", 12, TEXT)
        for j, (lang, _) in enumerate(top5):
            v = langs.get(lang, 0) / total
            body += rect(hx + name_w + j * cell, y, cell - 3, rh - 3, RAMP[0 if not v else 1 if v < .25 else 2 if v < .5 else 3 if v < .75 else 4], 1)
    ky = hy + 10 + len(repos) * rh + 18
    body += text(hx, ky, "share of repo", 11, MUTED)
    for j, label in enumerate(["0", "<25", "<50", "<75", "75+"]):
        x = hx + name_w + j * cell
        body += rect(x, ky - 9, 10, 10, RAMP[j], 1) + text(x + 14, ky, label, 11, MUTED)
    return panel(w, max(base, ky) + 20, "Languages in public repositories", "; ".join(f"{k} {pct(v)}" for k, v in top5), body)


# ---------------------------------------------------------------- calendar and streaks
def calendar(mobile, moving):
    w = M if mobile else W
    days = [(day(d), c, l) for d, c, l in DATA["calendar"]]
    first = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)
    weeks = (days[-1][0] - first).days // 7 + 1
    cur, longest = DATA["streak"]["current"], DATA["streak"]["longest"]
    per = math.ceil(weeks / 2) if mobile else weeks
    step = (w - 40 - 30) / per
    cell, body = step - 2.5, heading(w, "Contributions", "last 12 months, from GitHub", mobile)
    top0 = 88 if mobile else 72
    block = 7 * step + 34
    for part in range(math.ceil(weeks / per)):
        x0, top, lo = 50, top0 + part * block, part * per
        for r, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
            body += text(20, top + r * step + cell - 1.5, label, 11, MUTED)
        buckets, ring, seen, last_x = {i: [] for i in range(5)}, [], None, -99
        for d, count, level in days:
            col, row = (d - first).days // 7 - lo, (d - first).days % 7
            if not 0 <= col < per:
                continue
            buckets[level].append((col, row))
            if cur["days"] and cur["start"] <= d.isoformat() <= cur["end"]:
                ring.append((col, row))
            if (d.year, d.month) != seen:
                x = x0 + col * step
                if (d.day <= 7 or seen is None) and x - last_x > 30:
                    if not (seen is None and d.day > 14):  # skip a stub month at the left edge
                        body += text(x, top - 8, f"{d:%b}", 11, MUTED)
                        last_x = x
                seen = (d.year, d.month)
        body += "".join(pixels(v, step, cell, RAMP[k], x0, top) for k, v in buckets.items())
        for c, r in ring:
            body += rect(x0 + c * step - .75, top + r * step - .75, cell + 1.5, cell + 1.5, "none", 1, f'stroke="{TEXT}" stroke-width="1.5"')
        if moving:
            body += f'<g class="scan">{rect(x0, top, step * 2, 7 * step - 2.5, RAMP[4], 0, chr(34).join(["opacity=", ".0", ""]))}</g>'
    ly = top0 + math.ceil(weeks / per) * block - (18 if mobile else 14)
    lx = w - 20 - 5 * 14 - 34
    body += text(lx - 8, ly, "Less", 11, MUTED, anchor="end") + "".join(rect(lx + i * 14, ly - 10, 11, 11, c, 1) for i, c in enumerate(RAMP)) + text(w - 20, ly, "More", 11, MUTED, anchor="end")
    body += rect(20.75, ly - 9.25, 9.5, 9.5, "none", 1, f'stroke="{TEXT}" stroke-width="1.5"') + text(38, ly, "Current streak", 11, MUTED)
    sy = ly + 20
    since = f"since {day(DATA['account_created']):%b %Y}"
    alive = "" if not cur["days"] or cur["end"] == DATA["as_of"] else ", active yesterday"
    tiles = [("Current streak", cur, span(cur) + ("" if mobile else alive)), ("Longest streak", longest, span(longest) + ("" if mobile else f", {since}"))]
    gap = 10
    tw = (w - 40 - gap) / 2
    for i, (label, s, note) in enumerate(tiles):
        x = 20 + i * (tw + gap)
        body += rect(x, sy, tw, 88, CARD, 6) + text(x + 12, sy + 22, label, 12, GREEN) + text(x + 12, sy + 52, plural(s["days"], "day"), 24, TEXT, 700) + text(x + 12, sy + 74, note, 11, MUTED)
    style = ""
    if moving:
        travel = per * step - 2 * step
        style = f".scan rect{{animation:scan 16s steps({per - 2}) infinite}}@keyframes scan{{0%{{opacity:.16;transform:none}}60%{{opacity:.16;transform:translateX({travel:g}px)}}61%,100%{{opacity:0;transform:translateX({travel:g}px)}}}}" + MOTION_OFF
    desc = f"{plural(DATA['stats']['contributions_12m'], 'contribution')} on {plural(DATA['stats']['active_days_12m'], 'day')}. Current streak {plural(cur['days'], 'day')}, longest {plural(longest['days'], 'day')}."
    return panel(w, round(sy + 108), "Contribution calendar and streaks", desc, body, style)


# ---------------------------------------------------------------- monthly and weekly charts
def monthly():
    end, h = day(DATA["as_of"]), DATA["history"]
    out = []
    for back in range(11, -1, -1):
        y, m = divmod(end.year * 12 + end.month - 1 - back, 12)
        out.append((dt.date(y, m + 1, 1), sum(c for d, c in h.items() if d.startswith(f"{y}-{m + 1:02}"))))
    return out


def weekly():
    end, h = day(DATA["as_of"]), DATA["history"]
    start = end - dt.timedelta(days=(end.weekday() + 1) % 7)
    out = []
    for back in range(11, -1, -1):
        s = start - dt.timedelta(weeks=back)
        out.append((s, sum(h.get((s + dt.timedelta(days=i)).isoformat(), 0) for i in range(7))))
    return out


def pixel_columns(x, y, width, series, labels, title, note):
    rows, slot = 12, width / len(series)
    unit = max(1, math.ceil(max(v for _, v in series) / rows))
    cols = 3
    step = min(8, (slot - 5) / cols)
    out = text(x, y, title, 13, TEXT, 700) + text(x, y + 18, note, 11, MUTED)
    base = y + 46 + rows * step
    for i, ((_, v), label) in enumerate(zip(series, labels)):
        left, n = x + i * slot + (slot - cols * step + 1.5) / 2, math.ceil(v / unit)
        out += pixels([(c, -1 - r) for c in range(cols) for r in range(n)], step, step - 1.5, RAMP[4] if i == len(series) - 1 else RAMP[3], left, base)
        mid = x + i * slot + slot / 2
        if v:
            out += text(mid, base - n * step - 6, v, 11, TEXT, 700, "middle")
        out += text(mid, base + 17, label, 11, MUTED, anchor="middle")
    out += f'<path d="M{x:g} {base + 1:g}h{width:g}" stroke="{LINE}"/>'
    return out + text(x, base + 38, f"1 row = {plural(unit, 'contribution')}, rounded up · brightest = now", 11, MUTED), base + 56


def rhythm(mobile):
    w = M if mobile else W
    mo, wk = monthly(), weekly()
    width = w - 40 if mobile else 385
    body = heading(w, "Rhythm", "" if mobile else "contributions over time")
    a, y1 = pixel_columns(20, 64, width, mo, [f"{d:%b}" if not mobile else f"{d:%b}"[0] for d, _ in mo], "Monthly", f"{mo[0][0]:%b %Y} – {mo[-1][0]:%b %Y}, month to date")
    wl = [str(d.day) if i and d.month == wk[i - 1][0].month else f"{d.month}/{d.day}" for i, (d, _) in enumerate(wk)]
    b, y2 = pixel_columns(20 if mobile else 435, y1 + 24 if mobile else 64, width, wk, wl, "Weekly", "last 12 weeks, by week start (month/day)")
    desc = "Monthly: " + ", ".join(f"{d:%b} {v}" for d, v in mo) + ". Weekly: " + ", ".join(f"{short(d)} {v}" for d, v in wk) + "."
    return panel(w, round(max(y1, y2)) + 4, "Monthly and weekly contributions", desc, body + a + b)


# ---------------------------------------------------------------- skills
def icon(name, x, y, size):
    if name in GLYPHS:
        return text(x + size / 2, y + size / 2 + 5, GLYPHS[name], 14, GREEN, 700, "middle")
    key = re.sub(r"[^a-z0-9]", "", name.lower())
    src = (ROOT / "icons" / f"{key}.svg").read_text()
    box = re.search(r'viewBox="([^"]+)"', src)[1]
    inner = re.sub(r"^.*?<svg[^>]*>|</svg>\s*$|<title>.*?</title>", "", src, flags=re.S)
    for old in set(re.findall(r'id="([^"]+)"', inner)):  # keep gradient ids unique per icon
        inner = inner.replace(f'id="{old}"', f'id="{key}-{old}"').replace(f"#{old})", f"#{key}-{old})").replace(f'"#{old}"', f'"#{key}-{old}"')
    light = {"socketio": "#010101", "github": "#181616", "prisma": "#2d3748", "ruff": "#162739"}
    if key in light:
        inner = inner.replace(light[key], TEXT)
    if key == "nextjs":  # light disc, dark letter
        inner = re.sub(r'stop-color="#fff"', f'stop-color="{BG}"', inner)
    root = {"leaflet": "#7fc36a"}.get(key, TEXT)
    return f'<svg x="{x:g}" y="{y:g}" width="{size}" height="{size}" viewBox="{box}" fill="{root}" color="{root}">{inner}</svg>'


def skills(mobile):
    w = M if mobile else W
    body, y = heading(w, "Skills", "used in my public repos and portfolio", mobile), 74 if mobile else 50
    full, half = w - 40, (w - 50) / 2
    rows = [[g] for g in SKILLS] if mobile else [[SKILLS[0]], SKILLS[1:3], SKILLS[3:5], [SKILLS[5]], [SKILLS[6]]]
    for row in rows:
        cw = full if len(row) == 1 else half
        per = 4 if mobile or len(row) == 2 else 9
        lines = max(math.ceil(len(g[2]) / per) for g in row)
        ch = 34 + lines * 74 + 26
        for i, (folder, title, icons, extra) in enumerate(row):
            x = 20 + i * (cw + 10)
            body += rect(x, y, cw, ch, CARD, 6) + text(x + 14, y + 23, title, 13, GREEN, 700)
            slot = (cw - 16) / per
            for j, name in enumerate(icons):
                cx, cy = x + 8 + (j % per + .5) * slot, y + 36 + j // per * 74
                body += rect(cx - 22, cy, 44, 44, "#1c2421", 8, f'stroke="{LINE}"') + icon(name, cx - 13, cy + 9, 26)
                body += text(cx, cy + 60, name, 11 if len(name) < 11 else 10.5, TEXT, anchor="middle")
            body += text(x + 14, y + ch - 12, "+ " + extra, 11, MUTED)
        y += ch + 10
    return panel(w, y + 10, "Skills", "; ".join(f"{t}: {', '.join(i)}" for _, t, i, _ in SKILLS), body)


# ---------------------------------------------------------------- link buttons
ARROW = [(0, 4), (1, 3), (2, 2), (3, 1), (4, 0), (1, 0), (2, 0), (3, 0), (4, 1), (4, 2), (4, 3)]


def button(label, sub):
    body = pixels([(0, 0)], 11, 10, RAMP[4], 18, 21) + pixels([(1, 0), (0, 1)], 11, 10, RAMP[3], 18, 21) + pixels([(1, 1)], 11, 10, RAMP[2], 18, 21)
    body += text(54, 29, label, 15, TEXT, 700) + text(54, 47, sub, 11, MUTED) + pixels(ARROW, 4, 3.4, RAMP[3], 224, 22)
    # 8px of transparent space below keeps stacked buttons apart on phones.
    return panel(262, 64, label, sub, body).replace('height="64" viewBox="0 0 262 64"', 'height="72" viewBox="0 0 262 72"', 1)


# ---------------------------------------------------------------- README
def picture(name, alt, moving=False):
    small = "(max-width: 1011px)"
    src = []
    if moving:
        src += [f'<source media="{small} and (prefers-reduced-motion: reduce)" srcset="assets/{name}-mobile-static.svg">',
                f'<source media="(prefers-reduced-motion: reduce)" srcset="assets/{name}-static.svg">']
    src.append(f'<source media="{small}" srcset="assets/{name}-mobile.svg">')
    inner = "\n    ".join(src)
    return f'<p align="center">\n  <picture>\n    {inner}\n    <img src="assets/{name}.svg" alt="{esc(alt)}">\n  </picture>\n</p>'


def readme():
    s, cur, longest = DATA["stats"], DATA["streak"]["current"], DATA["streak"]["longest"]
    top5, mo = language_totals()[:5], monthly()
    langs = ", ".join(f"{k} {pct(v)}" for k, v in top5)
    months = ", ".join(f"{d:%b} {v}" for d, v in mo)
    link = lambda href, name, alt: f'<a href="{href}"><img src="assets/link-{name}.svg" alt="{alt}"></a>'
    parts = [
        "<!-- Generated by scripts/render.py. Edit the script, not this file. -->",
        picture("developer-hero", "Shantanu Dwivedi. Software Developer. Full Stack & AI-powered applications. MCA student, class of 2027. I build full-stack applications, reliable APIs and AI-powered tools. Pixel art of a developer typing code at a desk.", True),
        '<p align="center">\n  ' + "\n  ".join([link(SITE, "website", "Website: shantanudwivedi.dev"), link(GITHUB, "github", "GitHub: shantanudwivedi1"), link(LINKEDIN, "linkedin", "LinkedIn: Shantanu Dwivedi")]) + "\n</p>",
        picture("about", "About, as a Git log. " + "; ".join(f"{a}: {b}, {c}" for a, b, c, _ in LOG) + "."),
        picture("stats", "GitHub stats. " + "; ".join(f"{n:,} {a} ({b})" for n, a, b in stat_items()) + "."),
        picture("calendar", f"Contribution calendar. {plural(s['contributions_12m'], 'contribution')} in the last 12 months. Current streak {plural(cur['days'], 'day')} ({span(cur)}). Longest streak {plural(longest['days'], 'day')} ({span(longest)}).", True),
        picture("rhythm", f"Contributions per month: {months}. Weekly totals for the last 12 weeks are charted beside it."),
        picture("languages", f"Languages by share of code in public repositories: {langs}. A heatmap shows the mix in each repository."),
        picture("skills", "Skills. " + "; ".join(f"{t}: {', '.join(i)}" for _, t, i, _ in SKILLS) + "."),
        "<details>\n<summary>Text version and how the numbers are counted</summary>\n<br>\n<ul>\n" + "\n".join(f"<li>{x}</li>" for x in [
            f"<b>Contributions:</b> {s['contributions_12m']:,} in the last 12 months on {plural(s['active_days_12m'], 'day')}, read from my public GitHub calendar.",
            f"<b>Streaks:</b> current {plural(cur['days'], 'day')} ({span(cur)}); longest {plural(longest['days'], 'day')} ({span(longest)}) since the account opened. A day with no contribution yet does not end the current streak until it is over.",
            f"<b>By month:</b> {months}.",
            f"<b>Commits, pull requests, issues:</b> {s['commits']:,}, {s['pull_requests']:,} and {s['issues']:,}. Everything GitHub search finds under my account in public repositories, all time.",
            f"<b>Languages:</b> {langs}. Share of bytes across {len(DATA['languages'])} public repositories with code, without forks or this profile repository. It measures code size, not skill.",
        ] + [f"<b>{esc(t)}:</b> {esc(', '.join(i))}. Also {esc(x)}." for _, t, i, x in SKILLS]) + "\n</ul>\n</details>",
        f'<p align="center"><sub>Real public data, refreshed daily. Last update: {short(DATA["as_of"], True)}.</sub></p>',
    ]
    (ROOT / "README.md").write_text("\n\n".join(parts) + "\n")


def main():
    ASSETS.mkdir(exist_ok=True)
    for mobile, tag in ((False, ""), (True, "-mobile")):
        for name, draw in (("developer-hero", hero), ("calendar", calendar)):
            save(name + tag, draw(mobile, True))
            save(name + tag + "-static", draw(mobile, False))
        for name, draw in (("about", about), ("stats", stats), ("languages", languages), ("rhythm", rhythm), ("skills", skills)):
            save(name + tag, draw(mobile))
    save("link-website", button("Website", "shantanudwivedi.dev"))
    save("link-github", button("GitHub", "@shantanudwivedi1"))
    save("link-linkedin", button("LinkedIn", "Shantanu Dwivedi"))
    readme()


if __name__ == "__main__":
    main()
