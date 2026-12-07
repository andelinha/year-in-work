#!/usr/bin/env python3
"""year-in-work renderer: turn a content.json into an animated year-in-review video,
a carousel PDF and a share card.

Usage:
    python3 scripts/render.py content.json out/ [options]

Options:
    --theme NAME|PATH   theme name from themes/ (or brands/*/theme.json), or a path. Default: content["theme"] or "paper"
    --format F          feed 1080x1350 (default) · story 1080x1920 · square 1080x1080
    --stills            only write one still per scene to out/stills/, to check layout fast
    --no-video          skip the MP4 (carousel and share card only)
    --gif               also write a small preview.gif (for READMEs and chats)
    --pace P            relaxed (default), normal or slow: how fast things animate; scenes always stay up long enough to read
    --html-only         only write motion.html and card.html (self-contained; no browser or ffmpeg needed)
    --check             say what this machine can render, then stop
    --music M           background music, off by default: "afrobeats", "afro-house" or "afro-lofi" (composed by
                        scripts/music.py), or the path to your own licensed audio file (looped or trimmed to fit).
                        With your own file the video syncs to its beat: scene cuts land on bar lines, big reveals
                        on beats, and a closing `credits` scene lands where the track winds down (--no-sync: off)

Writes:
    out/year-in-review.mp4   animated video, H.264, 30 fps, with a silent audio track
                             (files get an "-internal" suffix when content["edition"] is "internal")
    out/carousel.pdf         one page per scene, for LinkedIn document posts
    out/share-card.png       one-image summary (from the "summary" block)
    out/cover.jpg            thumbnail for the video post
    out/motion.html          the animation itself (open in Chrome to preview)

Needs Python 3.9+, Playwright with Chromium or Chrome, ffmpeg (video and GIF), Pillow (PDF).
"""
import base64
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "engine"
FPS = 30
SIZES = {"feed": (1080, 1350), "story": (1080, 1920), "square": (1080, 1080)}
DUR = {"intro": 5.0, "statement": 4.6, "bignumber": 4.8, "stats": 6.0, "bars": 6.4, "donut": 6.2,
       "top": 6.4, "win": 4.8, "list": 5.8, "persona": 5.8, "quote": 4.8, "timeline": 6.4,
       "closing": 5.6, "summary": 6.0, "facts": 7.6}
GLOW = {"intro": "tall", "statement": "tall", "quote": "tall", "closing": "tall", "bignumber": "tall", "win": "tall",
        "bars": "low", "donut": "low", "top": "low", "timeline": "low", "list": "low", "persona": "", "stats": "", "summary": "low", "facts": "low"}
GX = [50, 40, 60, 46, 56, 50, 36, 64]
ALIASES = {"cover": "intro"}
PACE = {"relaxed": 0.8, "normal": 1.0, "slow": 0.68}   # animation speed; relaxed is the default
STAGGER = 0.085                                     # seconds between words of a headline (animation time)
WPM_WORDS_PER_SEC = 3.3                             # comfortable on-screen reading speed (about 200 words a minute)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Built-in line icons (24px grid, drawn for this project). A theme can replace any of them with
# its own PNG or SVG files: put them in the theme's "icons" folder, named like the keys below.
ICONS = {
    "chart": '<path d="M3.5 20.5h17"/><rect x="5.5" y="13" width="3.4" height="7.5" rx=".6"/><rect x="10.3" y="8.5" width="3.4" height="12" rx=".6"/><rect x="15.1" y="4" width="3.4" height="16.5" rx=".6"/>',
    "users": '<circle cx="12" cy="10" r="3.2"/><path d="M6.2 19.5c1.1-2.7 3.2-4.1 5.8-4.1s4.7 1.4 5.8 4.1"/><circle cx="5.6" cy="7.6" r="2.2"/><path d="M2.4 13.6c.7-1.4 1.8-2.1 3.2-2.1"/><circle cx="18.4" cy="7.6" r="2.2"/><path d="M21.6 13.6c-.7-1.4-1.8-2.1-3.2-2.1"/>',
    "user-plus": '<circle cx="10" cy="8.5" r="3.6"/><path d="M3.5 19.5c1.3-3.1 3.7-4.7 6.5-4.7s5.2 1.6 6.5 4.7"/><path d="M18.5 8v5.5M15.75 10.75h5.5"/>',
    "trophy": '<path d="M7.5 4h9v5.5a4.5 4.5 0 0 1-9 0z"/><path d="M7.5 6.2H5a2.3 2.3 0 0 0 2.6 4.3M16.5 6.2H19a2.3 2.3 0 0 1-2.6 4.3"/><path d="M12 14v4.2M8.5 20.5h7"/>',
    "target": '<circle cx="12" cy="12" r="8.2"/><circle cx="12" cy="12" r="4.2"/><path d="M12 12l6.5-6.5M16.2 5.3l2.3.2.2 2.3"/>',
    "sparkle": '<path d="M10.5 4.5c.7 3.9 2.4 5.6 6.3 6.3-3.9.7-5.6 2.4-6.3 6.3-.7-3.9-2.4-5.6-6.3-6.3 3.9-.7 5.6-2.4 6.3-6.3z"/><path d="M18 3.2v3.6M16.2 5h3.6M19.2 15.6v2.8M17.8 17h2.8"/>',
    "calendar": '<rect x="4" y="5.5" width="16" height="14.5" rx="2"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4M9.2 14.6l2 2 3.8-3.9"/>',
    "check": '<path d="M5 12.6l4.4 4.4L19 7.4"/>',
    "chat": '<path d="M5.2 4.8h13.6c.7 0 1.2.5 1.2 1.2v9.6c0 .7-.5 1.2-1.2 1.2h-5.1L12 19.6l-1.7-2.8H5.2c-.7 0-1.2-.5-1.2-1.2V6c0-.7.5-1.2 1.2-1.2z"/><path d="M8.5 9.6h7M8.5 12.6h4.6"/>',
    "briefcase": '<rect x="3.5" y="7.5" width="17" height="12" rx="2"/><path d="M9 7.5V6c0-.8.7-1.5 1.5-1.5h3c.8 0 1.5.7 1.5 1.5v1.5M3.5 12.5c5.6 2.1 11.4 2.1 17 0M11 13.6h2"/>',
    "bulb": '<path d="M9.2 17.2h5.6M10.2 20.2h3.6M12 3.6a6 6 0 0 0-3.6 10.8c.6.5.9 1.1.9 1.8v1h5.4v-1c0-.7.3-1.3.9-1.8A6 6 0 0 0 12 3.6z"/>',
    "plant": '<path d="M12 20.5v-7.5"/><path d="M12 13c0-4.4 2.6-7.4 7.4-7.4 0 4.7-2.8 7.4-7.4 7.4z"/><path d="M12 15.4c0-3.2-2-5.4-6-5.4 0 3.6 2.3 5.4 6 5.4z"/>',
    "cap": '<path d="M2.5 9.6L12 5.2l9.5 4.4L12 14z"/><path d="M6.6 11.6v4.2c3.3 2.6 7.5 2.6 10.8 0v-4.2M21.5 9.6v5.2"/>',
    "video": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M15.5 5v14"/><circle cx="9.2" cy="10.6" r="2.3"/><path d="M5.8 16.4c.7-1.6 1.9-2.4 3.4-2.4s2.7.8 3.4 2.4"/><circle cx="18.25" cy="9" r=".5"/><circle cx="18.25" cy="14.6" r=".5"/>',
    "handshake": '<path d="M9.8 13.8a3.6 3.6 0 0 0 5.1.1l3.3-3.3a3.6 3.6 0 0 0-5.1-5.1l-1.1 1.1"/><path d="M14.2 10.2a3.6 3.6 0 0 0-5.1-.1l-3.3 3.3a3.6 3.6 0 0 0 5.1 5.1l1.1-1.1"/>',
    "star": '<path d="M12 3.6l2.5 5.2 5.7.8-4.1 4 1 5.7L12 16.6l-5.1 2.7 1-5.7-4.1-4 5.7-.8z"/>',
    "globe": '<circle cx="12" cy="12" r="8.4"/><path d="M3.6 12h16.8M12 3.6c2.3 2.3 3.4 5.1 3.4 8.4s-1.1 6.1-3.4 8.4c-2.3-2.3-3.4-5.1-3.4-8.4S9.7 5.9 12 3.6z"/>',
    "lock": '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>',
    "arrow": '<path d="M5 12h14M13.5 6.5L19 12l-5.5 5.5"/>',
}
ICON_ALIAS = {"chart-bar": "chart", "users-three": "users", "lightbulb": "bulb", "graduation-cap": "cap", "video-conference": "video",
              "calendar-check": "calendar", "chat-centered-text": "chat", "star-four": "sparkle", "link": "handshake"}
BOOKMARK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round">'
            '<path d="M6.5 3.8h11v16.6L12 16.6l-5.5 3.8z"/></svg>')
CHEVRON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 10l5 5 5-5"/></svg>'
TICK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M5.5 12.5l4.2 4.2 8.8-9" pathLength="1" stroke-dasharray="1" {a}/></svg>')
CURSOR = ('<svg viewBox="0 0 24 24"><path d="M4 3.2L20.4 10.6 12.9 12.9 10.6 20.4Z" fill="var(--brand)" stroke="#fff" stroke-width="1.6" '
          'stroke-linejoin="round"/></svg>')


# ---------------------------------------------------------------- helpers
def esc(s):
    return html.escape(str(s if s is not None else ""))


def a(kind, delay, inner, cls="", dur=0.7, tag="div", extra=""):
    return f'<{tag} class="{cls}" data-a="{kind}" data-d="{delay:.2f}" data-u="{dur}"{extra}>{inner}</{tag}>'


def words(s, delay, cls="h2", tag="div"):
    """Serif headline, word by word. *text* is set in italic, in the accent colour."""
    out = []
    for part in re.split(r"(\*[^*]+\*)", str(s or "")):
        acc = part.startswith("*") and part.endswith("*") and len(part) > 2
        ws = [esc(w) for w in (part[1:-1] if acc else part).split()]
        if acc and ws:
            ws = [f"<em>{w}</em>" for w in ws]
        out += [f'<span class="w">{w}</span>' for w in ws]
    return f'<{tag} class="words serif {cls} fit" data-d="{delay}">{" ".join(out)}</{tag}>'


def count(value, delay, cls="v serif", dur=1.4):
    m = re.match(r"^(\D*?)(\d[\d,]*(?:\.\d+)?)(.*)$", str(value))
    if not m:
        return a("pop", delay, esc(value), cls)
    pre, n, suf = m.groups()
    dec = len(n.split(".")[1]) if "." in n else 0
    return (f'<div class="{cls}" data-a="count" data-d="{delay:.2f}" data-u="{dur}" data-n="{n.replace(",", "")}" '
            f'data-dec="{dec}" data-g="{1 if "," in n else 0}" data-pre="{esc(pre)}" data-suf="{esc(suf)}">{esc(value)}</div>')


def num(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return 0.0


def eyebrow(s, d=0.25, key="kicker"):
    return a("up", d, esc(s.get(key)), "eyebrow") if s.get(key) else ""


def body(text, d, cls="body"):
    return a("up", d, esc(text), cls) if text else ""


def initials(name):
    """Initials from a name, ignoring anything after a comma ("Nicola, on Slack" -> "N")."""
    words_ = str(name or "?").split(",")[0].split()
    return "".join(w[0] for w in words_[:2]).upper() or "?"


def tick(d=None):
    return TICK.replace("{a}", f'data-a="draw" data-d="{d:.2f}" data-u="0.5"' if d is not None else "")


# ---------------------------------------------------------------- theme
def find_theme(name):
    p = Path(name)
    if p.suffix == ".json" and p.exists():
        return p.resolve()
    for cand in (ROOT / "themes" / f"{name}.json", ROOT / "brands" / name / "theme.json"):
        if cand.exists():
            return cand
    sys.exit(f"Theme not found: {name}. Look in themes/ or brands/.")


def load_theme(name):
    path = find_theme(name)
    th = json.loads(path.read_text(encoding="utf-8"))
    th["_dir"] = path.parent
    th["_icons"] = {}
    d = resolve(th, th["icons"]) if th.get("icons") else None
    if d and d.is_dir():
        for f in sorted(d.iterdir()):
            if f.suffix.lower() == ".png":
                th["_icons"][f.stem] = "data:image/png;base64," + base64.b64encode(centred_png(f)).decode()
            elif f.suffix.lower() == ".svg":
                th["_icons"][f.stem] = "data:image/svg+xml;base64," + base64.b64encode(f.read_bytes()).decode()
    return th


def centred_png(path, margin=0.1):
    """Icon exports often sit off-centre in their canvas. Crop to the drawn pixels and centre them in a square."""
    try:
        from PIL import Image
        import io
        im = Image.open(path).convert("RGBA")
        box = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        if not box:
            return path.read_bytes()
        g = im.crop(box)
        side = int(max(g.size) / (1 - 2 * margin))
        out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        out.paste(g, ((side - g.width) // 2, (side - g.height) // 2))
        buf = io.BytesIO()
        out.save(buf, "PNG")
        return buf.getvalue()
    except Exception:  # noqa: BLE001  (Pillow missing or odd file: use it as it is)
        return path.read_bytes()


MIME = {".ttf": "font/ttf", ".otf": "font/otf", ".woff": "font/woff", ".woff2": "font/woff2", ".svg": "image/svg+xml",
        ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def data_uri(path):
    """Embed a file so the HTML has no outside references."""
    return f"data:{MIME.get(path.suffix.lower(), 'application/octet-stream')};base64,{base64.b64encode(path.read_bytes()).decode()}"


def resolve(th, rel):
    for base in (th["_dir"], ROOT):
        p = (base / rel).resolve()
        if p.exists():
            return p
    return None


def font_css(th):
    css, notes = "", []
    for role in ("display", "body"):
        spec = th.get("fonts", {}).get(role)
        if not spec:
            continue
        chosen = None
        for files in [spec.get("files", {})] + [spec.get("fallback", {})]:
            if files and all(resolve(th, f) for f in files.values()):
                chosen = files
                break
        if not chosen:
            notes.append(f"{role}: no font files found, using system fonts")
            continue
        if chosen is spec.get("fallback"):
            notes.append(f"{role}: using fallback font ({Path(list(chosen.values())[0]).stem})")
        for key, f in chosen.items():
            style = "italic" if "italic" in key else "normal"
            weight = key.replace("italic", "").strip() or "400"
            css += f"@font-face{{font-family:'YIW-{role}';src:url('{data_uri(resolve(th, f))}');font-weight:{weight};font-style:{style}}}\n"
    return css, notes


def theme_css(th):
    dspec = th.get("fonts", {}).get("display", {})
    c = th["card"]
    css = (f":root{{--dtrack:{dspec.get('tracking', '-0.01em')};--dlh:{dspec.get('line_height', 1.12)};--dscale:{dspec.get('scale', 1)};"
           f"--card:{c['bg']};--card-ink:{c['ink']};--card-muted:{c['muted']};--card-line:{c['line']};--chip:{c['chip']};"
           f"--chip-ink:{c['chip_ink']};--brand:{c['brand']};--brand-soft:{c['brand_soft']};--bar:{c['bar']};--bar2:{c['bar2']};"
           f"--mint:{c['mint']};--mint-ink:{c.get('mint_ink', c['ink'])}}}\n")
    for m, v in th["modes"].items():
        css += (f".scene.{m}{{--bg:{v['bg']};--ink:{v['ink']};--muted:{v['muted']};--accent:{v['accent']};--pill-bg:{v['pill_bg']};"
                f"--pill-ink:{v['pill_ink']};--pill-line:{v.get('pill_line', 'transparent')};--g1:{v['glow'][0]};--g2:{v['glow'][1]};"
                f"--dots:{v['dots']};--line:{v['line']};--tile:{v['tile']};--tile-ink:{v['tile_ink']};--tile-line:{v.get('tile_line', 'transparent')};"
                f"--stack1:{v['stack'][0]};--stack2:{v['stack'][1]};--shadow:{v.get('shadow', .16)}}}\n")
    return css


def logo_html(th, mode, company):
    lg = th.get("logo") or {}
    f = lg.get("light" if mode == "dark" else "dark")  # a light logo sits on a dark surface
    p = resolve(th, f) if f else None
    if p:
        return f'<img src="{data_uri(p)}" alt="{esc(company)}">'
    name = th.get("wordmark") or company
    return f'<span class="wordmark">{esc(name)}</span>' if name else ""


# ---------------------------------------------------------------- scenes
class Ctx:
    def __init__(self, th, person, company, i, mode, data=None):
        self.th, self.person, self.company, self.i, self.mode = th, person, company, i, mode
        self.data = data or {}
        self.cursor = None
        self.wm = None

    def floaters(self, items, d, cls=""):
        """Small UI pills that pop in around a card and bob gently: [{"text", "icon", "style": "brand"}], at most two."""
        out = ""
        for k, f in enumerate((items or [])[:2]):
            if isinstance(f, str):
                f = {"text": f}
            ic = self.icon(f["icon"]) if f.get("icon") else ""
            style = " brand" if f.get("style") == "brand" else ""
            out += (f'<div class="floater f{k}{style}{cls}" data-a="float" data-d="{d + k * .25:.2f}" data-u=".6" data-ph="{k * 1.7}">'
                    f'{ic}<span>{esc(f.get("text"))}</span></div>')
        return out

    def icon(self, name, cls="ico"):
        name = ICON_ALIAS.get(name, name) or "sparkle"
        uri = self.th["_icons"].get(name)
        if uri:
            return f'<i class="{cls} img" style="--m:url({uri})"></i>'
        svg = ICONS.get(name) or ICONS["sparkle"]
        return (f'<i class="{cls}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
                f'stroke-linecap="round" stroke-linejoin="round">{svg}</svg></i>')

    def tid(self, k=0):
        return f"s{self.i}-t{k}"

    def click(self, t0, t1, tc, ax=.5, ay=.5, frm=(0.9, 1.08), k=0):
        """Send the cursor to element tid(k): it starts moving at t0 (first stop only), arrives at t1, clicks at tc."""
        if self.cursor is None:
            self.cursor = {"t0": t0, "from": frm, "stops": []}
        self.cursor["stops"].append({"id": self.tid(k), "t1": t1, "tc": tc, "ax": ax, "ay": ay})


def card(inner, d, cls="", stack=False, width=None, extra=""):
    st = ""
    if stack:
        st = f'<div class="stack">{a("peek", d + .35, "", "", .8, "i")}{a("peek", d + .5, "", "", .8, "i")}</div>'
    style = f' style="width:min(100%,calc({width} * var(--u)))"' if width else ""
    return (f'<div class="card-wrap gap{" stacked" if stack else ""}" data-a="deal" data-d="{d:.2f}" data-u="1.1"{style}>{st}'
            f'<div class="card {cls}">{inner}</div>{extra}</div>')


def scene_body(s, x):
    k = s["type"]
    p = x.person
    year = str(s.get("year") or p.get("year", ""))
    if k == "intro":
        status = s.get("card_status") or "12/12 months completed"
        comp = f'<span>{x.icon("briefcase")}{esc(x.company)}</span>' if x.company else ""
        pf = (f'<div class="pf"><div class="avatar txt">{esc(initials(p.get("name")))}</div>'
              f'<div class="pf-id"><b>{esc(p.get("name"))}</b><span>{esc(p.get("role"))}</span></div>'
              f'<span class="bm">{BOOKMARK}</span></div>'
              f'<div class="meta">{comp}<span>{x.icon("calendar")}{esc(year)}</span></div>'
              f'<div class="rows" style="margin-top:calc(3 * var(--u))">'
              f'<div class="row"><div class="tx"><b>{esc(s.get("card_title") or "Year in review")}</b>'
              f'<span class="s">{esc(status)}</span></div><span class="okc">{tick(2.9)}</span></div></div>')
        if s.get("watermark", True):
            x.wm = s.get("watermark") if isinstance(s.get("watermark"), str) else year
        fl = s.get("floaters")
        if fl is None:
            st = (x.data.get("summary") or {}).get("stats") or []
            fl = [{"text": f'{t.get("value")} {t.get("label")}', "icon": t.get("icon") or ic}
                  for t, ic in zip([st[0], st[-1]] if len(st) > 1 else st, ["chart", "globe"])]
        return (f'{eyebrow(s, .2)}{words(s.get("title"), .45, "h1")}{body(s.get("subtitle"), 1.3)}'
                f'{card(pf, 1.7, "", True, 66, x.floaters(fl, 2.5))}')
    if k == "bignumber":
        lab = f'{x.icon(s.get("icon") or "chart")}<span>{esc(s.get("label"))}</span>'
        big = (f'<div class="gwrap">{a("halo", .4, "", "halo", 1.6, "span")}{count(s.get("value"), .5, "giant serif fit", 1.9)}'
               f'<div class="gfloats">{x.floaters(s.get("floaters"), 2.2)}</div></div>')
        return (f'{eyebrow(s, .2)}{big}'
                f'{a("up", 1.4, lab, "glabel")}{body(s.get("caption"), 2.0)}')
    if k == "stats":
        rows = ""
        for j, st in enumerate(s.get("stats", [])[:3]):
            d = 1.0 + j * .45
            ic = st.get("icon") or ["chart", "users", "target"][j]
            rows += (f'<div class="zrow {"r" if j % 2 else "l"}" data-a="deal" data-d="{d:.2f}" data-u="1">'
                     f'<div class="badge">{x.icon(ic)}</div><div class="zcard">{count(st.get("value"), d + .2, "v serif", 1.2)}'
                     f'<div class="l">{esc(st.get("label"))}</div></div></div>')
        src = a("fade", 3.0, esc(s.get("source")), "src") if s.get("source") else ""
        return (f'{eyebrow(s)}{words(s.get("title"), .45)}<div class="zig gap">'
                f'{a("growy", .8, "", "zline", 2.2)}{rows}</div>{src}')
    if k == "bars":
        items = s.get("items", [])[:12]
        vals = [num(i.get("value")) for i in items]
        n = len(items)
        mx = max(vals) if vals else 1
        hl = s.get("highlight", "max")
        hi = vals.index(mx) if hl == "max" and vals else (hl if isinstance(hl, int) else -1)
        vertical = s.get("orientation", "auto") == "vertical" or (s.get("orientation", "auto") == "auto" and n > 6)
        months = n == 12 and all(len(str(i.get("label", ""))) <= 3 for i in items)
        full = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        name = lambda j, long=False: items[j].get("name") or ((full if long else MONTHS)[j] if months else items[j].get("label"))  # noqa: E731
        shown = lambda j: items[j].get("display", items[j].get("value"))  # noqa: E731
        unit = s.get("unit") or ""
        total = sum(vals)
        D, U = 1.7, 2.6   # the playhead sweeps the year from D for U seconds; bars grow as it passes
        show_total = s.get("total", vertical) is not False and (vertical or s.get("total"))
        tot = (f'<div class="total"><span>{esc(s.get("total_label", "Total"))}</span><b class="serif" data-a="cum" data-d="{D}" data-u="{U}" '
               f'data-vals="{esc(json.dumps(vals))}">0</b></div>') if show_total else ""
        head = (f'<div class="chead"><span class="tile sm">{x.icon(s.get("icon") or "chart")}</span>'
                f'<div><b>{esc(s.get("note") or s.get("kicker") or "")}</b><span>{esc(year)}</span></div>{tot}</div>')
        if vertical:
            cols = ""
            for j, v in enumerate(vals):
                h = 100 * v / mx if mx else 0
                d = D + U * (j + .5) / n - .25
                top = ""
                if j == hi:
                    top = (f'<div class="vtop" style="bottom:calc({h:.1f}% + .9 * var(--u))">'
                           f'{a("pop", d + .45, esc(s.get("peak_label") or "Peak"), "peak", .5, "span")}'
                           f'{a("pop", d + .3, esc(shown(j)), "vnum hl", .5, "span")}</div>'
                           f'<span class="burst" data-a="burst" data-d="{d + .45:.2f}" data-u=".9" style="bottom:{h:.1f}%"></span>')
                else:
                    top = f'<div class="vtop" style="bottom:calc({h:.1f}% + .9 * var(--u))">{a("fade", d + .3, esc(shown(j)), "vnum", .4, "span")}</div>'
                cols += (f'<div class="col"><div class="barwrap"><div class="vbar{" hl" if j == hi else ""}" style="height:{h:.1f}%" '
                         f'data-a="grow" data-d="{d:.2f}" data-u="0.55"></div>{top}</div>'
                         f'<div class="lab{" hl" if j == hi else ""}">{esc(items[j].get("label"))}</div></div>')
            ph = f'<div class="playhead" data-a="sweep" data-d="{D}" data-u="{U}"><i></i></div>'
            chart = f'<div class="vbars">{cols}{ph}</div>'
        else:
            rows = ""
            for j, v in enumerate(vals):
                w = 100 * v / mx if mx else 0
                d = D + U * j / n
                rows += (f'<div class="hrow"><div class="lab">{esc(items[j].get("label"))}</div><div class="track">'
                         f'<div class="hbar{" hl" if j == hi else ""}" style="width:{w:.1f}%" data-a="growx" data-d="{d:.2f}" data-u="0.7"></div></div>'
                         f'{count(shown(j), d + .2, "hval", .8)}</div>')
            chart = f'<div class="hbars">{rows}</div>'
        # plain-language read-outs, all computed from the numbers above
        lo = min(vals) if vals else 0
        lows = [j for j, v in enumerate(vals) if v == lo]
        avg = total / n if n else 0
        avg_txt = f"{avg:.0f}" if avg >= 10 else f"{avg:.1f}"
        per = s.get("per") or ("a month" if months else "each")
        chips = []
        if hi >= 0:
            chips.append(("Peak", f"{name(hi)} · {shown(hi)}"))
        if lows and n > 2:
            chips.append(("Quietest", f'{", ".join(name(j) for j in lows[:2])} · {lo:g}'))
        chips.append(("Average", f"{avg_txt} {per}"))
        ins = "".join(a("pop", D + U + .2 + j * .15, f'<span>{esc(l)}</span>{esc(t)}', "ins", .5, "span") for j, (l, t) in enumerate(s.get("insights") and [(c.get("label"), c.get("text")) for c in s["insights"]] or chips))
        unit_note = f'<div class="cnote">{esc(unit)}</div>' if unit else ""
        return f'{eyebrow(s)}{words(s.get("title"), .45)}{card(head + chart + unit_note + "<div class=insights>" + ins + "</div>", 1.0)}'
    if k == "facts":
        fs = s.get("facts", [])[:4]
        cards = ""
        for j, f in enumerate(fs):
            d = 1.0 + j * .15
            arrive = 2.6 + j * .95
            tc = arrive + .08
            x.click(1.9, arrive, tc, .74, .72, k=j)
            val = f.get("value")
            v_html = count(val, tc + .35, "fv serif", .9) if re.match(r"^\D{0,2}\d", str(val or "")) else f'<div class="fv serif">{esc(val)}</div>'
            front = (f'<div class="face front"><span class="tile sm">{x.icon(f.get("icon") or ["chart", "calendar", "target", "video"][j % 4])}</span>'
                     f'{v_html}<div class="fl">{esc(f.get("label"))}</div>'
                     f'{f"<div class=fd>{esc(f.get(chr(100) + chr(101) + chr(116) + chr(97) + chr(105) + chr(108)))}</div>" if f.get("detail") else ""}</div>')
            back = (f'<div class="face back"><span class="qm serif">?</span><div class="fq">{esc(f.get("question") or "Guess")}</div></div>')
            cards += (f'<div class="fcard" data-a="deal" data-d="{d:.2f}" data-u="1"><div class="flip" id="{x.tid(j)}" data-a="flip" '
                      f'data-d="{tc:.2f}" data-u=".75">{front}{back}</div></div>')
        return f'{eyebrow(s)}{words(s.get("title"), .45)}<div class="facts gap{" one" if len(fs) == 1 else ""}">{cards}</div>'
    if k == "donut":
        items = s.get("items", [])[:6]
        vals = [num(i.get("value")) for i in items]
        tot = sum(vals) or 1
        r = 170
        C = 2 * math.pi * r
        cols = x.th.get("chart") or ["#333"]
        segs, leg, off = "", "", 0.0
        for j, (it, v) in enumerate(zip(items, vals)):
            frac = v / tot
            d = 1.5 + j * .3
            col = cols[j % len(cols)]
            segs += (f'<circle cx="250" cy="250" r="{r}" fill="none" stroke="{col}" stroke-width="58" '
                     f'data-a="arc" data-d="{d:.2f}" data-u="0.7" data-c="{C:.2f}" data-len="{max(0, frac - .008):.4f}" '
                     f'data-off="{off:.4f}" stroke-dasharray="0 {C:.2f}"/>')
            leg += (f'<li data-a="up" data-d="{d + .15:.2f}"><span class="sw" style="background:{col}"></span>'
                    f'<span>{esc(it.get("label"))}</span><span class="pct">{round(frac * 100)}%</span></li>')
            off += frac
        cen = s.get("center") or {}
        center = (f'<div class="dcenter">{count(cen.get("value"), 2.6, "v serif", 1)}<span>{esc(cen.get("label"))}</span></div>'
                  if cen.get("value") else "")
        ring = f'<circle cx="250" cy="250" r="{r}" fill="none" stroke="var(--chip)" stroke-width="58"/>'
        inner = (f'<div class="dwrap"><div class="dbox"><svg class="donut" viewBox="0 0 500 500">{ring}{segs}</svg>{center}</div>'
                 f'<ul class="legend">{leg}</ul></div>')
        return f'{eyebrow(s)}{words(s.get("title"), .45)}{card(inner, 1.0)}'
    if k == "top":
        rows = ""
        for j, it in enumerate(s.get("items", [])[:5], 1):
            det = f'<span class="s{"" if j == 1 else " mute"}">{esc(it.get("detail"))}</span>' if it.get("detail") else ""
            rows += (f'<div class="row{" hl" if j == 1 else ""}" data-a="up" data-d="{1.4 + j * .3:.2f}">'
                     f'<div class="tx"><b>{esc(it.get("name"))}</b>{det}</div><span class="rank">{j}</span></div>')
        head = (f'<div class="chead"><span class="tile sm">{x.icon(s.get("icon") or "star")}</span>'
                f'<div><b>{esc(s.get("card_title") or s.get("kicker") or "")}</b><span>{esc(year)}</span></div></div>')
        return f'{words(s.get("title"), .3)}{card(head + "<div class=rows>" + rows + "</div>", .9, "", True)}'
    if k == "timeline":
        its = s.get("items", [])[:6]
        n = max(1, len(its))
        steps = ""
        for j, it in enumerate(its):
            d = 1.5 + j * .42
            last = j == n - 1
            steps += (f'<div class="step" data-a="up" data-d="{d:.2f}"><span class="dot" data-a="on" data-d="{1.7 + 2.2 * (j + .5) / n:.2f}">{tick()}</span>'
                      f'<div class="row{" hl" if last else ""}"><div class="tx"><b>{esc(it.get("label"))}</b>'
                      f'<span class="s">{esc(it.get("when"))}</span></div></div></div>')
        head = (f'<div class="chead"><span class="tile sm">{x.icon(s.get("icon") or "calendar")}</span>'
                f'<div><b>{esc(s.get("card_title") or s.get("kicker") or "")}</b><span>{esc(year)} · {len(its)} moments</span></div></div>')
        inner = f'{head}<div class="steps"><div class="rail">{a("growy", 1.6, "", "", 2.4, "i")}</div>{steps}</div>'
        return f'{words(s.get("title"), .3)}{card(inner, .9)}'
    if k == "persona":
        traits = "".join(a("pop", 2.4 + j * .15, esc(t), "chip", .5, "span") for j, t in enumerate(s.get("traits", [])[:4]))
        x.click(2.9, 3.8, 3.9, .5, .45)
        inner = (f'<div class="pf"><div class="avatar">{x.icon(s.get("icon") or "sparkle")}</div><div class="pf-id">'
                 f'<span>{esc(s.get("kicker") or "")}</span></div><span class="bm" id="{x.tid()}">{BOOKMARK}</span></div>'
                 f'{words(s.get("name", ""), 1.3, "pname")}{a("up", 1.9, esc(s.get("body")), "pbody") if s.get("body") else ""}'
                 f'<div class="chips">{traits}</div>')
        toast = x.floaters([{"text": s.get("toast", "Saved"), "icon": "check", "style": "brand"}], 4.05, " toast") if s.get("toast", True) else ""
        return f'{eyebrow(s, .2, "label")}{card(inner, .4, "", True, 70, toast)}'
    if k == "win":
        tag = ""
        if s.get("tag"):
            tag = f'<div class="pills">{a("pop", 2.4, x.icon("check") + esc(s.get("tag")), "pill mint", .5, "span")}</div>'
        return (f'{a("pop", .15, x.icon(s.get("icon") or "trophy"), "tile", .6)}{eyebrow(s, .35)}{words(s.get("title"), .6, "big")}'
                f'{body(s.get("body"), 1.8)}{tag}')
    if k == "list":
        rows = "".join(f'<div class="row" data-a="up" data-d="{1.3 + j * .6:.2f}"><span class="okc">{tick(1.6 + j * .6)}</span>'
                       f'<div class="tx"><b>{esc(t)}</b></div></div>' for j, t in enumerate(s.get("items", [])[:4]))
        head = (f'<div class="chead"><span class="tile sm">{x.icon(s.get("icon") or "bulb")}</span>'
                f'<div><b>{esc(s.get("card_title") or s.get("kicker") or "")}</b><span>{len(s.get("items", [])[:4])}/{len(s.get("items", [])[:4])} completed</span></div></div>')
        return f'{words(s.get("title"), .3)}{card(head + "<div class=rows>" + rows + "</div>", .9)}'
    if k == "quote":
        who = s.get("attribution") or ""
        attr = f'<span class="avatar txt">{esc(initials(who))}</span><span>{esc(who)}</span>' if who else ""
        return f'{a("pop", .2, "“", "qmark serif", .7)}{words(s.get("text"), .5, "quote")}{a("up", 2.4, attr, "attr")}'
    if k == "closing":
        chev = f'<div class="chev-wrap">{a("growy", .1, "", "vline", .8)}{a("pop", .7, CHEVRON, "chev", .5, "span")}</div>'
        pills = ""
        if s.get("cta"):
            x.click(2.7, 3.5, 3.6, .8, .62)
            pills = f'<div class="pills">{a("pop", 2.3, x.icon("arrow") + esc(s.get("cta")), "pill brand", .5, "span", f" id={x.tid()}")}</div>'
        if s.get("watermark", True):
            x.wm = s.get("watermark") if isinstance(s.get("watermark"), str) else (str(int(year) + 1) if year.isdigit() else None)
        return f'{chev}{eyebrow(s, .9)}{words(s.get("title"), 1.1, "big")}{body(s.get("body"), 2.0)}{pills}'
    if k == "summary":
        stats = "".join(f'<div>{count(st.get("value"), .9 + j * .2, "v serif", 1.2)}<div class="l">{esc(st.get("label"))}</div></div>'
                        for j, st in enumerate(s.get("stats", [])[:3]))
        top = "".join(f'<li><b>{j}</b>{esc(t.get("name") if isinstance(t, dict) else t)}</li>' for j, t in enumerate(s.get("top", [])[:4], 1))
        pers = ""
        if s.get("persona"):
            pers = (f'<div class="sbox"><h4>{esc(s.get("persona_label", "Work persona"))}</h4><div class="badge">{x.icon("sparkle")}</div>'
                    f'<div class="sp serif">{esc(s.get("persona"))}</div></div>')
        chart = ""
        fs = s.get("facts") or []
        if fs:
            tiles = "".join(f'<div class="sfact"><span class="tile sm">{x.icon(f.get("icon") or "sparkle")}</span><div>'
                            f'<b class="serif">{esc(f.get("value"))}</b><span>{esc(f.get("label"))}</span></div></div>' for f in fs[:3])
            chart = f'<div class="rule"></div><h4 class="sh4">{esc(s.get("facts_label", "Fun facts"))}</h4><div class="sfacts">{tiles}</div>'
        ch = s.get("chart") or []
        if ch and not fs:
            vals = [num(c.get("value")) for c in ch][:12]
            mx = max(vals) or 1
            hi = vals.index(mx)
            cols = "".join(f'<div class="mcol"><div class="mbar{" hl" if j == hi else ""}" style="height:{100 * v / mx:.1f}%" '
                           f'data-a="grow" data-d="{1.5 + j * .05:.2f}" data-u=".8"></div><span>{esc(c.get("label"))}</span></div>'
                           for j, (c, v) in enumerate(zip(ch, vals)))
            peak = f'Peak · {esc(ch[hi].get("name") or ch[hi].get("label"))} · {esc(ch[hi].get("display", ch[hi].get("value")))}'
            chart = (f'<div class="rule"></div><div class="mhead"><h4 class="sh4">{esc(s.get("chart_label", ""))}</h4>'
                     f'<span class="chip brand">{peak}</span></div><div class="mbars">{cols}</div>')
        nxt = f'<div class="rule"></div><div class="snext">{x.icon("arrow")}<span>{esc(s.get("next"))}</span></div>' if s.get("next") else ""
        inner = (f'<div class="shead"><div class="avatar txt">{esc(initials(p.get("name")))}</div>'
                 f'<div class="pf-id"><b>{esc(p.get("name"))}</b><span>{esc(p.get("role"))}</span></div>'
                 f'<span class="chip brand">{esc(year)}</span></div><div class="rule"></div>'
                 f'<div class="sstats">{stats}</div><div class="rule"></div>'
                 f'<div class="sgrid"><div class="sbox"><h4>{esc(s.get("top_label", "Top of my year"))}</h4><ol>{top}</ol></div>{pers}</div>'
                 f'{chart}{nxt}')
        return f'{eyebrow(s, .1)}{words(s.get("title"), .2, "h2")}{card(inner, .5, "scard")}'
    # statement (default)
    return f'{eyebrow(s)}{words(s.get("title"), .5, "big")}{body(s.get("body"), 1.9)}'


# ---------------------------------------------------------------- page
def scene_length(kind, body_html, x, speed):
    """How long a scene stays on screen: until its last animation ends (at the chosen pace),
    plus time to read what's on it, plus the exit. Short scenes never drop below a minimum."""
    ends = [float(d) + float(u) for d, u in re.findall(r'data-d="([\d.]+)" data-u="([\d.]+)"', body_html)]
    for m in re.finditer(r'class="words[^"]*" data-d="([\d.]+)">(.*?)</(?:div|h\d)>', body_html, re.S):
        ends.append(float(m.group(1)) + m.group(2).count('class="w"') * STAGGER + 0.8)
    if x.cursor:
        ends.append(x.cursor["stops"][-1]["tc"] + 0.6)
    text = re.sub(r"<[^>]+>", " ", body_html)
    n_words = len(re.findall(r"[^\W_]+", text))
    read = min(3.2, max(1.8, n_words / WPM_WORDS_PER_SEC * 0.45))   # people read while things appear, so count part of it
    return round(max(DUR.get(kind, 4.6), 0.35 + (max(ends) if ends else 2) / speed + read + 0.8), 2)


def build(data, th, fmt_name, pace_opt=None):
    if th.get("engine") == "ascii":   # the Terminal look has its own scene builders and engine
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import ascii_scenes
        return ascii_scenes.build(data, th, fmt_name, pace_opt, sys.modules[__name__])
    W, H = SIZES[fmt_name]
    person = data.get("person", {})
    company = person.get("company") or th.get("wordmark") or ""
    scenes_in = list(data.get("scenes") or data.get("slides") or [])
    for j, s in enumerate(scenes_in):
        if s.get("type") == "credits":   # the deck styles show credits as a quiet statement
            scenes_in[j] = {"type": "statement", "title": s.get("title") or "Credits", "mode": s.get("mode"),
                            "body": " · ".join(f"{a}: {b}" if a else str(b) for a, b in s.get("lines", []))}
        scenes_in[j]["type"] = ALIASES.get(scenes_in[j].get("type", "statement"), scenes_in[j].get("type", "statement"))
    summary_scene = None
    if data.get("summary") and not any(s.get("type") == "summary" for s in scenes_in):
        summary_scene = dict(data["summary"], type="summary")
        facts = next((b for b in scenes_in if b.get("type") == "facts"), None)
        if facts and "facts" not in summary_scene:
            summary_scene["facts"] = facts.get("facts", [])[:3]
    internal = data.get("edition") == "internal"
    fonts, notes = font_css(th)
    css = (ENGINE / "engine.css").read_text()
    for key, val in {"__W__": W, "__H__": H, "__AR__": f"{W / H:.5f}"}.items():
        css = css.replace(key, str(val))
    seq = th.get("sequence", {})

    def modes(scene_list):
        out = []
        for j, s in enumerate(scene_list):
            m = s.get("mode") or seq.get(s["type"])
            if m not in th["modes"]:
                m = "dark" if j == 0 or (out and out[-1] == "light") else "light"
            out.append(m)
        return out

    speed = PACE.get(str(data.get("pace") or pace_opt or "relaxed"), 0.8)

    def page(scene_list, show_page=True):
        ms = modes(scene_list)
        parts, meta = [], []
        n = len(scene_list)
        for i, s in enumerate(scene_list):
            k, m = s["type"], ms[i]
            x = Ctx(th, person, company, i, m, data)
            body_html = scene_body(s, x)
            cur = ""
            if x.cursor:
                c = x.cursor
                cur = (f'<div class="ripple"></div><div class="cursor" data-t0="{c["t0"]}" data-from="{c["from"][0]},{c["from"][1]}" '
                       f'data-stops="{esc(json.dumps(c["stops"]))}">{CURSOR}</div>')
            rib = ""
            if internal:
                label = data.get("edition_label") or f"Internal · do not share outside {company}".strip()
                rib = f'<div class="ribbon">{x.icon("lock")}<span>{esc(label)}</span></div>'
            right = f'{esc(person.get("name"))} · {esc(person.get("year", ""))}'
            pg = f"<i></i><span>{i + 1:02d}</span>" if show_page else ""
            chrome = (f'<div class="chrome">{rib}<div class="foot"><div class="logo">{logo_html(th, m, company)}</div>'
                      f'<div class="fmeta"><span>{right}</span>{pg}</div></div></div>')
            wm = f'<div class="wm" data-a="wm" data-d=".15" data-u="1.8">{esc(x.wm)}</div>' if x.wm else ""
            glow = s.get("glow", GLOW.get(k, ""))
            gx = GX[i % len(GX)] if i else 50
            parts.append(f'<section class="scene {m} k-{k}{" glow-" + glow if glow else ""}" id="s{i}" style="--gx:{gx}%">'
                         f'<div class="bg"><div class="sheet"><div class="blobs"><i></i><i></i><i></i></div>'
                         f'{"" if glow == "none" else "<div class=glow><div class=dots></div></div>"}</div></div>'
                         f'{wm}<div class="content">{body_html}</div>{cur}{chrome}</section>')
            meta.append({"dur": float(s.get("duration") or scene_length(k, body_html, x, speed)), "speed": speed, "mode": m, "bg": th["modes"][m]["bg"],
                         "prevBg": th["modes"][ms[i - 1]]["bg"] if i else None, "prevMode": ms[i - 1] if i else None,
                         "nextMode": ms[i + 1] if i < n - 1 else None})
        return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>Year in review · {esc(person.get("name"))}</title>'
                f'<style>{fonts}{theme_css(th)}{css}</style></head><body>'
                f'<div class="stage">{"".join(parts)}</div>'
                f'<script>window.VW={W};window.VH={H};window.SCENES={json.dumps(meta)};</script>'
                f'<script>{(ENGINE / "engine.js").read_text()}</script></body></html>'), meta

    video_doc, meta = page(scenes_in)
    card_doc = page([summary_scene], False)[0] if summary_scene else None
    return video_doc, meta, card_doc, (W, H), notes


# ---------------------------------------------------------------- browser + encoding
def launch(p):
    errors = []
    for kw in ({}, {"channel": "chrome"}):
        try:
            return p.chromium.launch(args=["--no-sandbox"], **kw)
        except Exception as e:  # noqa: BLE001
            errors.append(str(e).splitlines()[0])
    for exe in ("google-chrome", "chromium", "chromium-browser"):
        path = shutil.which(exe)
        if path:
            try:
                return p.chromium.launch(executable_path=path, args=["--no-sandbox"])
            except Exception as e:  # noqa: BLE001
                errors.append(str(e).splitlines()[0])
    raise RuntimeError("No browser could start: " + " | ".join(errors))


def encode(frames, path, W, H):
    tmp = str(path) + ".part.mp4"
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg",
                             "-i", "-", "-c:v", "libx264", "-crf", "22", "-maxrate", "7M", "-bufsize", "14M", "-preset", "veryfast",
                             "-pix_fmt", "yuv420p", "-g", "60",
                             "-r", str(FPS), "-vf", f"scale={W}:{H}", tmp], stdin=subprocess.PIPE)
    for jpg in frames:
        proc.stdin.write(jpg)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed on {path.name}")
    os.replace(tmp, path)


def person_name(data):
    return str((data.get("person") or {}).get("name") or "")


def beat_grid(music):
    """The beat grid of a music file (scripts/beats.py), or None when the track has no steady pulse."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import beats
    return beats.grid(music)


def quantize(meta, grid, last_is_credits=False):
    """Stretch every scene to whole bars so each cut lands on a downbeat. When the last scene is the
    credits and the track has an outro, spread spare bars over the scenes so the credits start on it."""
    bar = grid["bar"]
    bars = [max(1, math.ceil(m["dur"] / bar - 0.12)) for m in meta]
    if last_is_credits and grid.get("outro") and len(bars) > 1:
        target = round(grid["outro"] / bar)
        spare = target - sum(bars[:-1])
        k = 0
        while spare > 0:
            bars[1 + k % (len(bars) - 2) if len(bars) > 2 else 0] += 1
            spare -= 1
            k += 1
    # cut on whole frames, measured from the start, so rounding never adds up into drift
    cuts, acc = [0], 0
    for b in bars:
        acc += b
        cuts.append(round(acc * bar * FPS))
    return [dict(m, dur=(cuts[k + 1] - cuts[k]) / FPS) for k, m in enumerate(meta)]


def add_music(video, final, length, music, work, seed=0, offset=0.0):
    """Mux the soundtrack: the composed Afro lo-fi groove, your own file, or silence."""
    src, note = None, ""
    styles = {"afrobeats": "Afrobeats track", "afro-house": "deep Afro house track", "afro-lofi": "Afro lo-fi groove"}
    if music in styles:
        try:
            sys.path.insert(0, str(ROOT / "scripts"))
            import music as composer
            src = work / "music.wav"
            composer.write_wav(composer.compose(length, music, seed=seed % 1000), src)
            note = f"Music: original {styles[music]}, composed for this video."
        except Exception as e:  # noqa: BLE001  (numpy missing or similar: keep the video, without music)
            note = f"Music: skipped ({str(e).splitlines()[0][:80]}). Install numpy for the soundtrack."
    elif music and music != "none":
        p = Path(music).expanduser()
        if p.exists():
            src, note = p, f"Music: {p.name} (make sure you have the rights to share it)."
        else:
            note = f"Music: {music} not found, so the video is silent."
    fade = max(0.5, length - 3)
    if src:
        inputs = ["-stream_loop", "-1", "-ss", f"{offset:.3f}", "-i", str(src)] if music not in styles else ["-i", str(src)]
        lufs = -16 if music == "afro-lofi" else -14
        af = f"afade=t=in:d={0.02 if offset else 0.3},afade=t=out:st={fade:.2f}:d=3,loudnorm=I={lufs}:TP=-1.2:LRA=11"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), *inputs, "-map", "0:v", "-map", "1:a", "-af", af,
               "-t", f"{length:.2f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000"]
    else:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
               "-shortest", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "96k"]
    subprocess.run(cmd + ["-movflags", "+faststart", str(final) + ".part.mp4"], check=True)
    os.replace(str(final) + ".part.mp4", final)
    if note:
        print(note)


def check():
    """Report what this environment can produce. Exit code 0 means everything works."""
    ok = True
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            launch(p).close()
        print("browser: ok (stills, carousel, share card)")
    except Exception as e:  # noqa: BLE001
        ok = False
        print(f"browser: missing ({str(e).splitlines()[0][:120]}). Use --html-only, or install Playwright and Chromium.")
    print("ffmpeg: ok (video)" if shutil.which("ffmpeg") else "ffmpeg: missing. Use --no-video, or install ffmpeg.")
    ok = ok and bool(shutil.which("ffmpeg"))
    try:
        import PIL  # noqa: F401
        print("Pillow: ok (carousel PDF)")
    except ImportError:
        ok = False
        print("Pillow: missing (pip install Pillow)")
    try:
        import numpy  # noqa: F401
        print("numpy: ok (background music)")
    except ImportError:
        print("numpy: missing, so videos will be silent (pip install numpy)")
    return 0 if ok else 1


def main():
    argv = sys.argv[1:]
    opts = {"--theme": None, "--format": "feed", "--music": None, "--pace": None}
    pos, flags = [], set()
    i = 0
    while i < len(argv):
        if argv[i] in opts:
            opts[argv[i]] = argv[i + 1]
            i += 2
            continue
        (flags.add if argv[i].startswith("--") else pos.append)(argv[i])
        i += 1
    if "--check" in flags:
        sys.exit(check())
    if len(pos) != 2 or opts["--format"] not in SIZES:
        sys.exit(__doc__)
    data = json.loads(Path(pos[0]).read_text(encoding="utf-8"))
    th = load_theme(opts["--theme"] or data.get("theme") or "paper")
    out = Path(pos[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    sfx = "-internal" if data.get("edition") == "internal" else ""
    if sfx:
        print("Edition: INTERNAL. Every frame carries an internal-only label. Do not post these files publicly.")
    video_doc, meta, card_doc, (W, H), notes = build(data, th, opts["--format"], opts["--pace"])
    music = opts["--music"] or data.get("music")
    grid = None
    if music and Path(str(music)).expanduser().exists() and "--no-sync" not in flags:
        try:
            grid = beat_grid(Path(str(music)).expanduser())
        except Exception as e:  # noqa: BLE001  (no numpy or an unreadable file: keep the computed timing)
            print(f"Beat sync: skipped ({str(e).splitlines()[0][:80]}).")
        if grid:
            synced = quantize(meta, grid, last_is_credits=(data.get("scenes") or [{}])[-1].get("type") == "credits")
            old = f"window.SCENES={json.dumps(meta)};"
            video_doc = video_doc.replace(old, f"window.BEATS={json.dumps({'beat': grid['beat'], 'bar': grid['bar']})};window.SCENES={json.dumps(synced)};")
            meta = synced
            print(f"Beat sync: {grid['bpm']} BPM, cuts on the bar ({grid['bar']:.2f}s), music from {grid['offset']:.2f}s"
                  + (f", outro at {grid['outro']:.1f}s" if grid.get("outro") else ""))
    (out / "motion.html").write_text(video_doc, encoding="utf-8")
    if card_doc:
        (out / "card.html").write_text(card_doc, encoding="utf-8")
    print(f"Theme: {th.get('name')} · {W}x{H} · {len(meta)} scenes · {sum(m['dur'] for m in meta):.1f}s")
    for n in notes:
        print("Note:", n)

    if "--html-only" in flags:
        print(f"Wrote {out / 'motion.html'} (plays in any browser){' and card.html' if card_doc else ''}. Nothing else was rendered.")
        return
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright is not installed, so only the HTML was written: motion.html plays in any browser. "
              "To make the video and images: pip install -r requirements.txt && python -m playwright install chromium")
        return
    with sync_playwright() as p:
        browser = launch(p)
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.add_init_script("window.__RENDER__ = true")
        page.goto((out / "motion.html").as_uri(), wait_until="load")
        page.evaluate("loadFonts()")
        page.evaluate("document.fonts.ready")
        bad = page.evaluate("fit()")
        if bad:
            print(f"Check: text still overflows in scene(s) {bad}. Shorten the copy and render again.")
        shot = lambda q=92: page.screenshot(type="jpeg", quality=q)  # noqa: E731
        hold = lambda m: max(0.5, m["dur"] - 0.95)  # noqa: E731  (all animation done, before the exit)

        page.evaluate("document.body.classList.add('still')")
        if "--stills" in flags:
            (out / "stills").mkdir(exist_ok=True)
            for i, m in enumerate(meta):
                page.evaluate(f"setFrame({i},{hold(m)})")
                (out / "stills" / f"scene-{i + 1:02d}.jpg").write_bytes(shot())
            print(f"Wrote {len(meta)} stills to {out / 'stills'}")
            browser.close()
            return

        # carousel pages + cover
        from PIL import Image
        import io
        pages = []
        for i, m in enumerate(meta):
            page.evaluate(f"setFrame({i},{hold(m)})")
            pages.append(Image.open(io.BytesIO(page.screenshot(type="png"))).convert("RGB"))
        pages[0].save(out / f"cover{sfx}.jpg", quality=92)
        page.evaluate("document.body.classList.remove('still')")

        if card_doc:
            cp = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
            cp.add_init_script("window.__RENDER__ = true")
            cp.goto((out / "card.html").as_uri(), wait_until="load")
            cp.evaluate("loadFonts()")
            cp.evaluate("document.fonts.ready")
            cp.evaluate("fit()")
            cp.evaluate("setFrame(0, SCENES[0].dur - 0.95)")
            cp.screenshot(path=str(out / f"share-card{sfx}.png"))
            pages.append(Image.open(out / f"share-card{sfx}.png").convert("RGB").resize((W, H), Image.LANCZOS))
        # the carousel ends on the share card, one PDF page per slide
        pages[0].save(out / f"carousel{sfx}.pdf", save_all=True, append_images=pages[1:], resolution=72)

        if "--no-video" not in flags:
            if not shutil.which("ffmpeg"):
                sys.exit("ffmpeg not found: install it, or use --no-video.")
            work = Path(tempfile.mkdtemp(prefix="yiw-"))
            parts = []
            for i, m in enumerate(meta):
                n = round(m["dur"] * FPS) + (FPS if i == len(meta) - 1 else 0)

                def frames(i=i, n=n):
                    for f in range(n):
                        page.evaluate(f"setFrame({i},{f / FPS})")
                        yield shot()
                part = work / f"scene-{i:02d}.mp4"
                encode(frames(), part, W, H)
                parts.append(part)
                print(f"  scene {i + 1}/{len(meta)} encoded", flush=True)
            (work / "list.txt").write_text("".join(f"file '{x}'\n" for x in parts))
            joined = work / "joined.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"),
                            "-c", "copy", str(joined)], check=True)
            final = out / f"year-in-review{sfx}.mp4"
            length = sum(m["dur"] for m in meta) + 1
            add_music(joined, final, length, music or "none", work, offset=grid["offset"] if grid else 0.0,
                      seed=sum(map(ord, person_name(data))))
            if "--gif" in flags:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(final), "-ss", "3.6", "-t", "9", "-vf",
                                "fps=10,scale=320:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle",
                                str(out / f"preview{sfx}.gif")], check=True)
            shutil.rmtree(work, ignore_errors=True)
        browser.close()
    print("Done:", ", ".join(sorted(x.name for x in out.iterdir() if x.is_file())))


if __name__ == "__main__":
    main()
