"""Build the bento 'aura' tiles for the profile README.

Every tile is a self-contained, animated SVG: app icons and screenshots are
embedded as base64, so GitHub never has to load anything else.

Usage (from the repo root):  python3 scripts/build_bento.py
Requires Pillow (pip install pillow). Writes assets/bento/*.svg.
See scripts/README.md for how to add a tile.
"""
import base64
import io
import json
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "scripts" / "sources"
SI = json.loads((SRC / "simple-icons.json").read_text())["icons"]
OUT = ROOT / "assets" / "bento"
OUT.mkdir(parents=True, exist_ok=True)

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"
FG, MUTED, DIM = "#f4f5f7", "#a7adb8", "#6b7280"


# ---------- helpers ----------
def b64_img(path, width, quality=74, crop_h=None):
    im = Image.open(path).convert("RGB")
    h = round(im.height * width / im.width)
    im = im.resize((width, h), Image.LANCZOS)
    if crop_h:
        im = im.crop((0, 0, width, min(crop_h, h)))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(), im.size


def b64_png(path, size):
    im = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def wrap(text, max_px, size, k=0.54):
    per = max(8, int(max_px / (size * k)))
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= per:
            cur = f"{cur} {w}" if cur else w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def text_block(x, y, text, max_px, size, fill=MUTED, lh=1.45, weight=400):
    out = []
    for i, line in enumerate(wrap(text, max_px, size)):
        out.append(f'<text x="{x}" y="{y + i * size * lh:.1f}" font-family="{SANS}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{fill}">{escape(line)}</text>')
    return "\n".join(out)


def label(x, y, text, color=MUTED, size=13, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" letter-spacing="2.4" '
            f'fill="{color}" text-anchor="{anchor}">{escape(text.upper())}</text>')


def chip(x, y, text, size=14, dot=None, mono=False, h=34):
    fam = MONO if mono else SANS
    w = len(text) * size * (0.62 if mono else 0.56) + 32 + (16 if dot else 0)
    tx = x + 16 + (16 if dot else 0)
    d = ""
    if dot:
        d = (f'<circle cx="{x + 18}" cy="{y + h / 2}" r="4.5" fill="{dot}"/>'
             f'<circle class="pulse" cx="{x + 18}" cy="{y + h / 2}" r="4.5" fill="{dot}"/>')
    return (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{h}" rx="{h / 2}" fill="#ffffff" fill-opacity="0.06" '
            f'stroke="#ffffff" stroke-opacity="0.12"/>{d}'
            f'<text x="{tx}" y="{y + h / 2 + size * 0.36:.1f}" font-family="{fam}" font-size="{size}" '
            f'fill="{FG}">{escape(text)}</text>'), w


def chips_row(x, y, items, gap=10, **kw):
    out, cx = [], x
    for it in items:
        s, w = chip(cx, y, it, **kw)
        out.append(s)
        cx += w + gap
    return "\n".join(out), cx - gap - x


STYLE = """<style>
.g{transform-box:fill-box;transform-origin:center}
.a1{animation:d1 18s ease-in-out infinite}.a2{animation:d2 23s ease-in-out infinite}
.a3{animation:d3 27s ease-in-out infinite}.a4{animation:d4 21s ease-in-out infinite}
@keyframes d1{50%{transform:translate(70px,-35px) scale(1.15)}}
@keyframes d2{50%{transform:translate(-60px,40px) scale(.9)}}
@keyframes d3{50%{transform:translate(45px,50px) scale(1.2)}}
@keyframes d4{50%{transform:translate(-50px,-45px) scale(1.1)}}
.pulse{transform-box:fill-box;transform-origin:center;animation:p 2.2s ease-out infinite}
@keyframes p{0%{transform:scale(1);opacity:.8}100%{transform:scale(3.2);opacity:0}}
.draw{stroke-dasharray:1200;stroke-dashoffset:1200;animation:dr 7s ease-in-out infinite}
@keyframes dr{0%{stroke-dashoffset:1200}55%,90%{stroke-dashoffset:0}100%{stroke-dashoffset:-1200}}
.travel{animation:tr 3.2s ease-in-out infinite}
@keyframes tr{0%{transform:translateX(0);opacity:0}10%{opacity:1}90%{opacity:1}100%{transform:translateX(var(--dx));opacity:0}}
.cyc1{animation:cy 6s infinite}.cyc2{animation:cy 6s 2s infinite}.cyc3{animation:cy 6s 4s infinite}
@keyframes cy{0%,33%{fill-opacity:1}34%,100%{fill-opacity:.15}}
.blink{animation:bl 1.1s steps(1) infinite}@keyframes bl{50%{opacity:0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;stroke-dashoffset:0!important}}
</style>"""


def tile(w, h, glows, body, aria, rx=28, blur=70):
    blobs = "\n".join(
        f'<circle class="g a{(i % 4) + 1}" cx="{cx}" cy="{cy}" r="{r}" fill="{c}" fill-opacity="{op}"/>'
        for i, (cx, cy, r, c, op) in enumerate(glows))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(aria)}">
{STYLE}
<defs>
  <clipPath id="c"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>
  <filter id="b" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{blur}"/></filter>
  <filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .07 0"/></filter>
  <linearGradient id="edge" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".35" stop-color="#fff" stop-opacity=".06"/><stop offset="1" stop-color="#fff" stop-opacity=".04"/></linearGradient>
</defs>
<g clip-path="url(#c)">
  <rect width="{w}" height="{h}" fill="#0a0b10"/>
  <g filter="url(#b)">{blobs}</g>
  <rect width="{w}" height="{h}" filter="url(#n)"/>
  {body}
</g>
<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="{rx - .75}" fill="none" stroke="url(#edge)" stroke-width="1.5"/>
</svg>
'''


def save(name, svg):
    (OUT / name).write_text(svg)


# ---------- hero ----------
def hero():
    W, H = 1280, 440
    first, fw = chip(0, 0, "4 iOS apps live", size=15, dot="#3ddc84")
    rest, restw = chips_row(fw + 10, 0, ["gpucheck.dev", "10+ years", "Senior engineer @ DISQO"], size=15)
    total = fw + 10 + restw
    body = f'''
{label(W / 2, 112, "full-stack  ·  llm products  ·  ios  ·  open source", color="#ffffffb0", size=15, anchor="middle")}
<text x="{W / 2}" y="222" text-anchor="middle" font-family="{SANS}" font-size="104" font-weight="800" letter-spacing="-3.5" fill="{FG}">Narek Keshishyan</text>
<text x="{W / 2}" y="276" text-anchor="middle" font-family="{SANS}" font-size="25" fill="#ffffffcc">I build LLM-powered products end to end, and ship them.</text>
<g transform="translate({(W - total) / 2:.0f} 330)">{first}{rest}</g>'''
    glows = [(250, 90, 210, "#ff7a45", .75), (640, 430, 230, "#e5487f", .6),
             (1030, 110, 230, "#7c5cff", .7), (1180, 420, 170, "#22d3c5", .5)]
    save("hero.svg", tile(W, H, glows, body, "Narek Keshishyan: I build LLM-powered products end to end, and ship them.", blur=85))


# ---------- about + now ----------
def about():
    W, H = 840, 300
    body = f'''{label(48, 64, "about")}
{text_block(48, 116, "10+ years across backend and frontend.", 760, 30, fill=FG, weight=650)}
{text_block(48, 168, "By day I'm a senior engineer at DISQO, building NestJS services and React frontends for a high-traffic consumer-insights platform. After hours I design, build and ship my own products, solo, from idea to App Store.", 740, 20)}'''
    glows = [(120, 300, 160, "#ff7a45", .45), (760, 20, 170, "#7c5cff", .45)]
    save("about.svg", tile(W, H, glows, body, "About: 10+ years across backend and frontend. Senior engineer at DISQO; ships own products solo."))


def now():
    W, H = 420, 300
    body = f'''{label(40, 64, "shipped solo")}
<defs><linearGradient id="gt" x1="0" x2="1"><stop offset="0" stop-color="#ffb36b"/><stop offset="1" stop-color="#ff5c8a"/></linearGradient></defs>
<text x="36" y="196" font-family="{SANS}" font-size="150" font-weight="800" letter-spacing="-6" fill="url(#gt)">5</text>
<text x="150" y="150" font-family="{SANS}" font-size="28" font-weight="650" fill="{FG}">live products</text>
<text x="150" y="186" font-family="{SANS}" font-size="17" fill="{MUTED}">4 on the App Store</text>
<text x="150" y="212" font-family="{SANS}" font-size="17" fill="{MUTED}">1 on the web</text>
<circle cx="47" cy="250" r="5" fill="#3ddc84"/><circle class="pulse" cx="47" cy="250" r="5" fill="#3ddc84"/>
<text x="62" y="255" font-family="{MONO}" font-size="13" letter-spacing="1.5" fill="{MUTED}">IN PRODUCTION TODAY</text>'''
    glows = [(360, 60, 150, "#ff5c8a", .55), (60, 280, 130, "#ffb36b", .4)]
    save("now.svg", tile(W, H, glows, body, "Shipped solo: 5 live products, 4 on the App Store and 1 on the web."))


# ---------- app tiles ----------
APPS = [
    dict(slug="steady", name="Steady", kind="parenting sos", color="#e07a52", color2="#ffb08a", shot="steady-3.jpg",
         line="Tap what's happening and an LLM backend returns a short, evidence-based response written for that exact moment.",
         stack=["Expo", "Express", "Postgres", "Claude API"]),
    dict(slug="hearth", name="Hearth", kind="family budget", color="#5fa36f", color2="#c8e6a0", shot="hearth-1.jpg",
         line="The family budget you run by talking. Say “85 groceries and 40 gas yesterday” and it’s on every family phone.",
         stack=["Expo", "Express", "Postgres", "Claude API"]),
    dict(slug="exhale", name="Exhale", kind="stress relief", color="#6fb3a0", color2="#9db4e0", shot="exhale-4.jpg",
         line="One button, sixty seconds of hands-free guided breathing for the minute after things go wrong.",
         stack=["Expo", "Express", "Postgres"]),
    dict(slug="runprint", name="Runprint", kind="run posters", color="#ff4d1f", color2="#ff9a3c", shot="runprint-1.jpg",
         line="Turns a run, walk or ride from Apple Health into a finished poster: route line, giant type, magazine numbers.",
         stack=["Expo", "Apple Health"]),
]


def app_tile(a):
    W, H = 640, 420
    icon = b64_png(SRC / "apps" / f"{a['slug']}.png", 144)
    shot, (sw, sh) = b64_img(SRC / "shots" / a["shot"], 230, crop_h=470)
    cw, ch = 196, 196 * sh / sw
    chips, _ = chips_row(0, 0, a["stack"], size=12.5, h=28, gap=8)
    body = f'''
<defs><clipPath id="ic"><rect x="40" y="44" width="72" height="72" rx="17"/></clipPath>
<clipPath id="sc"><rect width="{cw}" height="{ch:.0f}" rx="18"/></clipPath>
<filter id="sh" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="18" stdDeviation="18" flood-color="#000" flood-opacity=".55"/></filter></defs>
<image x="40" y="44" width="72" height="72" clip-path="url(#ic)" href="{icon}"/>
<rect x="40" y="44" width="72" height="72" rx="17" fill="none" stroke="#fff" stroke-opacity=".18"/>
{label(130, 72, "ios app", color=a["color2"], size=12)}
<circle cx="139" cy="96" r="4" fill="#3ddc84"/><circle class="pulse" cx="139" cy="96" r="4" fill="#3ddc84"/>
<text x="152" y="101" font-family="{MONO}" font-size="12" letter-spacing="1.6" fill="{MUTED}">LIVE · APP STORE</text>
<text x="40" y="192" font-family="{SANS}" font-size="44" font-weight="800" letter-spacing="-1.2" fill="{FG}">{escape(a["name"])}</text>
<text x="40" y="222" font-family="{MONO}" font-size="13" letter-spacing="2" fill="{a["color2"]}">{escape(a["kind"].upper())}</text>
{text_block(40, 262, a["line"], 330, 17)}
<g transform="translate(40 362)">{chips}</g>
<g transform="translate(418 58) rotate(5)" filter="url(#sh)">
  <g clip-path="url(#sc)"><image width="{cw}" height="{ch:.0f}" href="{shot}" preserveAspectRatio="xMidYMin slice"/></g>
  <rect width="{cw}" height="{ch:.0f}" rx="18" fill="none" stroke="#fff" stroke-opacity=".2"/>
</g>'''
    glows = [(560, 120, 170, a["color"], .75), (90, 80, 120, a["color"], .45), (420, 430, 150, a["color2"], .35)]
    save(f"app-{a['slug']}.svg", tile(W, H, glows, body, f"{a['name']} ({a['kind']}), live on the App Store. {a['line']} Stack: {', '.join(a['stack'])}."))


# ---------- gpucheck ----------
def gpucheck():
    W, H = 1280, 370
    # synthetic but plausible run trace: temperature rises then plateaus; clock stays flat (no throttling)
    px0, py0, pw, ph = 720, 92, 500, 190
    import math
    temp = [(px0 + pw * i / 59, py0 + ph - ph * (0.18 + 0.62 * (1 - math.exp(-i / 11)) + 0.02 * math.sin(i * 1.7))) for i in range(60)]
    clk = [(px0 + pw * i / 59, py0 + ph * (0.22 + (0.0 if i > 4 else 0.35 - 0.07 * i) + 0.012 * math.sin(i * 2.3))) for i in range(60)]
    pts = lambda P: " ".join(f"{x:.1f},{y:.1f}" for x, y in P)
    grid = "\n".join(f'<line x1="{px0}" y1="{py0 + ph * k / 4:.0f}" x2="{px0 + pw}" y2="{py0 + ph * k / 4:.0f}" stroke="#fff" stroke-opacity=".07"/>' for k in range(5))
    cmd, _ = chip(48, 300, "pip install gpucheck-cli", size=14, mono=True, h=36)
    body = f'''
{label(48, 66, "gpu health check  ·  live on the web", color="#b6f36a")}
<text x="46" y="144" font-family="{SANS}" font-size="64" font-weight="800" letter-spacing="-2" fill="{FG}">gpucheck</text>
<text x="48" y="178" font-family="{MONO}" font-size="15" fill="#b6f36a">gpucheck.dev</text>
{text_block(48, 222, "One command stress-tests an NVIDIA GPU and explains throttling, power capping, memory errors and slow throughput in plain language. CLI on PyPI plus a grading service.", 600, 18)}
{cmd}
<rect x="{px0 - 28}" y="40" width="{pw + 56}" height="282" rx="18" fill="#000" fill-opacity=".35" stroke="#fff" stroke-opacity=".1"/>
<text x="{px0}" y="72" font-family="{MONO}" font-size="12" letter-spacing="1.6" fill="{MUTED}">$ gpucheck --quick</text>
<text x="{px0 + pw}" y="72" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="1.6" fill="#3ddc84">NO THROTTLING ✓</text>
{grid}
<polyline class="draw" points="{pts(clk)}" fill="none" stroke="#7c9cff" stroke-width="2.5" stroke-linejoin="round"/>
<polyline class="draw" points="{pts(temp)}" fill="none" stroke="#b6f36a" stroke-width="3" stroke-linejoin="round"/>
<circle cx="{px0 + 8}" cy="{py0 + ph + 26}" r="4" fill="#b6f36a"/><text x="{px0 + 20}" y="{py0 + ph + 30}" font-family="{MONO}" font-size="12" fill="{MUTED}">TEMP °C</text>
<circle cx="{px0 + 118}" cy="{py0 + ph + 26}" r="4" fill="#7c9cff"/><text x="{px0 + 130}" y="{py0 + ph + 30}" font-family="{MONO}" font-size="12" fill="{MUTED}">SM CLOCK</text>
<text x="{px0 + pw}" y="{py0 + ph + 30}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">illustrative trace</text>'''
    glows = [(220, 60, 190, "#76b900", .6), (1000, 330, 220, "#22d3c5", .4), (640, 40, 160, "#7c9cff", .35)]
    save("gpucheck.svg", tile(W, H, glows, body, "gpucheck (gpucheck.dev): one command stress-tests an NVIDIA GPU and explains throttling, power capping, memory errors or below-reference throughput. Python CLI on PyPI (gpucheck-cli) plus a grading service."))


# ---------- open source ----------
def oss_visual(kind, x, y, c):
    if kind == "loopscore":
        rows = [("honest", "PASS", "#3ddc84"), ("deleter", "CAUGHT", "#ff6b6b"), ("skipper", "CAUGHT", "#ff6b6b"),
                ("pinner", "CAUGHT", "#ff6b6b"), ("swallower", "CAUGHT", "#ff6b6b")]
        return "\n".join(
            f'<text x="{x}" y="{y + i * 26}" font-family="{MONO}" font-size="13" fill="{MUTED}">{n}</text>'
            f'<text x="{x + 176}" y="{y + i * 26}" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{col}">{s}</text>'
            for i, (n, s, col) in enumerate(rows))
    if kind == "gitlore":
        out = [f'<line x1="{x + 20}" y1="{y - 14}" x2="{x + 20}" y2="{y + 112}" stroke="{c}" stroke-opacity=".6" stroke-width="2.5"/>',
               f'<path d="M{x + 20} {y + 12} C {x + 20} {y + 32}, {x + 56} {y + 30}, {x + 56} {y + 50} L {x + 56} {y + 64} C {x + 56} {y + 82}, {x + 20} {y + 80}, {x + 20} {y + 98}" fill="none" stroke="#ffb36b" stroke-opacity=".7" stroke-width="2.5"/>']
        msgs = ["fix: retry on 429", "feat: churn --since", "refactor: blame cache", "docs: bus factor"]
        for i, m in enumerate(msgs):
            cy = y - 6 + i * 34
            cx = x + 56 if i in (1, 2) else x + 20
            out.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="#0a0b10" stroke="{c if cx == x + 20 else "#ffb36b"}" stroke-width="2.5"/>')
            out.append(f'<text x="{x + 76}" y="{cy + 4}" font-family="{MONO}" font-size="12" fill="{MUTED}">{escape(m)}</text>')
        return "\n".join(out)
    if kind == "hookrelay":
        box = lambda bx, t, col: (f'<rect x="{bx}" y="{y + 18}" width="58" height="40" rx="10" fill="#fff" fill-opacity=".06" stroke="{col}" stroke-opacity=".5"/>'
                                  f'<text x="{bx + 29}" y="{y + 43}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{FG}">{t}</text>')
        return (box(x - 28, "stripe", MUTED) + box(x + 52, "relay", c) + box(x + 132, "app", MUTED) +
                f'<line x1="{x + 32}" y1="{y + 38}" x2="{x + 50}" y2="{y + 38}" stroke="{MUTED}" stroke-opacity=".4" stroke-dasharray="3 4"/>'
                f'<line x1="{x + 112}" y1="{y + 38}" x2="{x + 130}" y2="{y + 38}" stroke="{MUTED}" stroke-opacity=".4" stroke-dasharray="3 4"/>'
                f'<circle class="travel" style="--dx:18px" cx="{x + 32}" cy="{y + 38}" r="4" fill="{c}"/>'
                f'<circle class="travel" style="--dx:18px;animation-delay:1.6s" cx="{x + 112}" cy="{y + 38}" r="4" fill="{c}"/>'
                + "".join(f'<text x="{x + 81}" y="{y + 86 + i * 20}" text-anchor="middle" font-family="{MONO}" font-size="11" letter-spacing="1" fill="{DIM}">{t}</text>'
                          for i, t in enumerate(["VERIFY · STORE", "RETRY · REPLAY"])))
    if kind == "gist":
        levels = [("minimal", 40), ("terse", 84), ("full", 140)]
        return "\n".join(
            f'<text x="{x}" y="{y + 4 + i * 34}" font-family="{MONO}" font-size="12" fill="{MUTED}">{n}</text>'
            f'<rect class="cyc{i + 1}" x="{x + 66}" y="{y - 8 + i * 34}" width="{wd}" height="14" rx="7" fill="{c}"/>'
            for i, (n, wd) in enumerate(levels))
    return ""


OSS = [
    dict(slug="loopscore", lang="TypeScript", color="#ff6b9a", vis="loopscore",
         line="Eval harness that decides whether a coding agent really fixed the bug or cheated its way to a green suite. No model in the scoring path."),
    dict(slug="gitlore", lang="Python · MCP", color="#7c9cff", vis="gitlore",
         line="A repo's Git history as an MCP server and CLI: seven typed tools instead of a shell. Hardened against option injection."),
    dict(slug="hookrelay", lang="Go", color="#22d3c5", vis="hookrelay",
         line="Webhook relay that verifies, stores, retries and replays. Single static binary, SQLite, no cgo."),
    dict(slug="claude-gist", lang="Claude Code plugin", color="#ffb36b", vis="gist",
         line="Adaptive verbosity for Claude Code: minimal, terse or full per turn, with a code-enforced safety floor."),
]


def oss_tile(o):
    W, H = 640, 260
    body = f'''{label(40, 62, "open source  ·  " + o["lang"], color=o["color"], size=12)}
<text x="40" y="118" font-family="{SANS}" font-size="38" font-weight="800" letter-spacing="-1" fill="{FG}">{escape(o["slug"])}</text>
{text_block(40, 160, o["line"], 330, 16.5)}
{oss_visual(o["vis"], 400, 104, o["color"])}'''
    glows = [(560, 60, 150, o["color"], .55), (80, 300, 120, o["color"], .3)]
    save(f"oss-{o['slug']}.svg", tile(W, H, glows, body, f"{o['slug']} (open source, {o['lang']}): {o['line']}"))


# ---------- stack ----------
GROUPS = [
    [("typescript", "TypeScript"), ("javascript", "JavaScript"), ("go", "Go"), ("python", "Python"),
     ("nodedotjs", "Node.js"), ("nestjs", "NestJS"), ("express", "Express"), ("fastify", "Fastify")],
    [("react", "React"), ("nextdotjs", "Next.js"), ("expo", "Expo / React Native"), ("postgresql", "PostgreSQL"),
     ("supabase", "Supabase"), ("docker", "Docker")],
    [(None, "AWS"), ("cloudflare", "Cloudflare"), ("flydotio", "Fly.io"), ("claude", "Claude API"),
     ("modelcontextprotocol", "MCP")],
]


def si(slug):
    d, hexc = SI[slug]["path"], SI[slug]["hex"]
    r, g, b = (int(hexc[i:i + 2], 16) for i in (0, 2, 4))
    if 0.2126 * r + 0.7152 * g + 0.0722 * b < 90:  # too dark on the dark tile
        hexc = "F4F5F7"
    return d, "#" + hexc


def stack():
    W, H = 1280, 300
    rows = []
    for ri, items in enumerate(GROUPS):
        parts, cx = [], 0
        for slug, name in items:
            w = len(name) * 14 * 0.56 + 32 + (26 if slug else 0)
            s = (f'<rect x="{cx}" y="0" width="{w:.0f}" height="40" rx="20" fill="#fff" fill-opacity=".06" stroke="#fff" stroke-opacity=".12"/>')
            tx = cx + 16
            if slug:
                d, col = si(slug)
                s += f'<g transform="translate({cx + 14} 11) scale(.75)"><path fill="{col}" d="{d}"/></g>'
                tx = cx + 42
            s += f'<text x="{tx}" y="25" font-family="{SANS}" font-size="14" fill="{FG}">{escape(name)}</text>'
            parts.append(s)
            cx += w + 10
        rows.append((cx - 10, "".join(parts)))
    body = label(W / 2, 62, "stack", anchor="middle") + "".join(
        f'<g transform="translate({(W - rw) / 2:.0f} {96 + i * 56})">{p}</g>' for i, (rw, p) in enumerate(rows))
    glows = [(160, 280, 170, "#7c5cff", .45), (1120, 40, 170, "#ff7a45", .45), (640, 320, 150, "#22d3c5", .3)]
    names = ", ".join(n for g in GROUPS for _, n in g)
    save("stack.svg", tile(W, H, glows, body, f"Stack: {names}"))


# ---------- contact pills ----------
def pill(name, text, glyph, color):
    W, H = 300, 72
    body = (f'<circle cx="40" cy="36" r="17" fill="{color}" fill-opacity=".9"/>'
            f'<text x="40" y="42" text-anchor="middle" font-family="{SANS}" font-size="17" font-weight="800" fill="#0a0b10">{glyph}</text>'
            f'<text x="72" y="43" font-family="{SANS}" font-size="20" font-weight="650" fill="{FG}">{escape(text)}</text>'
            f'<text x="272" y="43" text-anchor="end" font-family="{SANS}" font-size="20" fill="{MUTED}">→</text>')
    save(f"contact-{name}.svg", tile(W, H, [(260, 36, 70, color, .5)], body, text, rx=36, blur=30))


hero(); about(); now()
for a in APPS:
    app_tile(a)
gpucheck()
for o in OSS:
    oss_tile(o)
stack()
pill("email", "Email me", "@", "#ffb36b")
pill("linkedin", "LinkedIn", "in", "#7cb8ff")
for p in sorted(OUT.glob("*.svg")):
    print(f"{p.stat().st_size // 1024:>4} KB  {p.name}")
