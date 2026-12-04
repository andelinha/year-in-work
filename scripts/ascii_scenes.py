"""Terminal engine: the scenes of the animated ASCII look, used by themes that set "engine": "ascii".

Every scene is set in one monospace face. Headlines type themselves, big numbers decode out of noise
as dot matrices, charts are drawn with block characters, dithered character images (a globe, an eye,
a sunrise) animate in framed panels, and a character field drifts behind it all.
The page keeps the same contract as the main engine (setFrame, fit, loadFonts, SCENES meta), so
render.py films it, paces it and exports stills, the carousel and the share card the same way.
"""
import hashlib
import html
import json
import re

DM_W, DM_H = 0.76, 0.78      # a dot-matrix cell: 0.6em glyph + 0.16em letter spacing, by a 0.78em line
TROPHY = r"""  ___________
 |\         /|
 | \  {y}  / |
  \ |     | /
   '|     |'
     \   /
      | |
    __|_|__
   |_______|"""


def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s or "").lower().replace("*", "")).strip("_") or "next"


def dotmatrix(text, rows, font):
    """Trace text as a dot matrix: lit dots (● and •) and a faint grid of the same size (·)."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(str(font), 240)
    left, top, right, bottom = f.getbbox(text)
    im = Image.new("L", (right - left + 40, bottom - top + 40), 0)
    ImageDraw.Draw(im).text((20 - left, 20 - top), text, font=f, fill=255)
    im = im.crop(im.getbbox())
    cols = max(1, round(im.width / im.height * rows * (DM_H / DM_W)))
    px = im.resize((cols, rows), Image.BOX).load()
    on = "\n".join("".join("●" if px[c, r] > 140 else "•" if px[c, r] > 60 else " " for c in range(cols)).rstrip() for r in range(rows))
    off = "\n".join("·" * cols for _ in range(rows))
    return on, off, cols


STAR = ('<svg class="st {side}" viewBox="0 0 24 24"><path d="M12 0C13 8 16 11 24 12C16 13 13 16 12 24C11 16 8 13 0 12C8 11 11 8 12 0Z" '
        'fill="currentColor"/></svg>')


class AX:
    def __init__(self, th, person, font, i, n, host="me"):
        self.th, self.person, self.font, self.i, self.n, self.host = th, person, font, i, n, host
        self.year = str(person.get("year") or "")
        self.texts = []

    def typed(self, text, d, cls="h", cps=30, keep=False, tag="div"):
        text = str(text or "")
        if not text:
            return "", d
        self.texts.append(text)
        u = max(.3, len(text.replace("*", "")) / (cps * 1.25))
        caret = ' data-caret="keep"' if keep else ""
        return f'<{tag} class="{cls}" data-a="type" data-d="{d:.2f}" data-u="{u:.2f}" data-txt="{esc(text)}"{caret}></{tag}>', d + u

    def up(self, inner, d, cls="", u=.6, tag="div", text=""):
        if text:
            self.texts.append(text)
        return f'<{tag} class="{cls}" data-a="up" data-d="{d:.2f}" data-u="{u:.2f}">{inner}</{tag}>'

    def block(self, text, rows, d, maxbs=3.4, width=70, u=1.1, bs=None):
        """A number or short word as a dot matrix that decodes out of scattered dots."""
        on, off, cols = dotmatrix(str(text), rows, self.font)
        bs = bs or min(maxbs, width / (cols * DM_W))
        self.texts.append(text)
        return (f'<div class="dm" style="--bs:{bs:.2f}"><pre class="off">{off}</pre>'
                f'<pre class="on" data-a="decode" data-noise="·•●  " data-d="{d:.2f}" data-u="{u:.2f}" data-txt="{esc(on)}"></pre></div>')

    def art(self, kind, w, h, d, cap=""):
        c = f'<span class="cap">{esc(cap)}</span>' if cap else ""
        return f'<div class="art"><pre data-a="art" data-kind="{kind}" data-w="{w}" data-h="{h}" data-d="{d:.2f}" data-u=".9"></pre>{c}</div>'

    def prompt(self, s, default, d=.1):
        cmd = s.get("cmd") or (f"./{slug(s.get('kicker'))}" if s.get("kicker") else default)
        t, e = self.typed(cmd, d + .2, "", 22, tag="span")
        return f'<div class="prompt"><span class="host">{esc(self.host)}:~$</span> {t}</div>', e

    def chips(self, items, d):
        out = ""
        for j, c in enumerate(items):
            if isinstance(c, dict):
                v, label = c.get("text") or c.get("value") or "", c.get("label") or ""
            else:
                v, label = str(c), ""
            inner = f"<b>{esc(v)}</b>" + (f" <span>{esc(label)}</span>" if label else "")
            out += self.up(inner, d + j * .2, "chip", .5, "span", f"{v} {label}")
        return f'<div class="chips">{out}</div>' if out else ""


def num(v):
    try:
        return float(str(v).replace(",", "").replace("%", "").replace("+", "").replace("K", "000"))
    except ValueError:
        return 0.0


# ---------------------------------------------------------------- scenes
def intro(s, x):
    p, e = x.prompt(s, "whoami")
    who = s.get("subtitle") or " · ".join(v for v in (x.person.get("name"), x.person.get("role")) if v)
    w, e = x.typed(who, e + .15, "out", 44)
    eye = x.art(s.get("art", "eye"), 165, 38, e + .1, s.get("art_caption", "OBSERVES. LEARNS. EVOLVES."))
    t, _ = x.typed(s.get("title"), e + 1.0, "h xl", 28)
    return f"{p}{w}<div class=gap></div>{eye}<div class=gap></div>{t}"


def bignumber(s, x):
    p, e = x.prompt(s, "count")
    blk = x.block(s.get("value"), 11, e + .2, 3.4, 42)
    globe = x.art(s.get("art", "globe"), 62, 31, e + .1) if s.get("art", "globe") else ""
    lab, e2 = x.typed(s.get("label"), e + 1.4, "blk-label", 30)
    cap, e3 = x.typed(s.get("caption"), e2 + .2, "txt", 42)
    chips = x.chips(s.get("floaters") or [], e3 + .2)
    side = f'<div style="flex:1;min-width:0">{globe}</div>' if globe else ""
    return f'{p}<div class="drow gap"><div>{blk}</div>{side}</div>{lab}{cap}{chips}'



def stats(s, x):
    p, e = x.prompt(s, "stats")
    t, e = x.typed(s.get("title"), e + .1, "h", 30)
    rows = ""
    sts = s.get("stats", [])[:4]
    widest = max((dotmatrix(str(st.get("value")), 9, x.font)[2] for st in sts), default=1)
    bs = min(1.6, 26 / (widest * DM_W))
    for j, st in enumerate(sts):
        d = e + .3 + j * .55
        blk = x.block(st.get("value"), 9, d, u=.9, bs=bs)
        lab, _ = x.typed(st.get("label"), d + .7, "sl", 44)
        rows += f'<div class="srow"><div class="sv">{blk}</div>{lab}</div>'
    src, _ = x.typed(s.get("source"), e + 2.6, "txt sm", 50)
    return f"{p}{t}<div class=srows>{rows}</div>{src}"


def bars(s, x):
    p, e = x.prompt(s, "plot")
    t, e = x.typed(s.get("title"), e + .1, "h", 30)
    items = s.get("items", [])[:12]
    vals = [num(i.get("value")) for i in items]
    n = len(items)
    hl = s.get("highlight", "max")
    hi = vals.index(max(vals)) if (hl == "max" and vals) else (hl if isinstance(hl, int) else -1)
    vertical = s.get("orientation", "auto") == "vertical" or (s.get("orientation", "auto") == "auto" and n > 6)
    shown = [str(i.get("display", i.get("value"))) for i in items]
    d0 = e + .3
    if vertical:
        labels = [str(i.get("label", "")) for i in items]
        u = 2.6
        chart = (f'<pre class="g chart vb" data-a="vbars" data-d="{d0:.2f}" data-u="{u}" data-vals="{esc(json.dumps(vals))}" '
                 f'data-labels="{esc(json.dumps(labels))}" data-shown="{esc(json.dumps(shown))}" data-hi="{hi}" data-rows="9"></pre>')
        end = d0 + u
    else:
        st = .28
        rows = [[str(i.get("label", "")), v, sh, j == hi] for j, (i, v, sh) in enumerate(zip(items, vals, shown))]
        u = .9 + st * max(0, n - 1)
        chart = (f'<pre class="g chart" data-a="hbars" data-d="{d0:.2f}" data-u="{u:.2f}" data-st="{st}" data-w="30" '
                 f'data-items="{esc(json.dumps(rows))}"></pre>')
        end = d0 + u
        x.texts += [r[0] for r in rows]
    note, _ = x.typed(s.get("note"), end + .1, "txt sm", 50)
    ins = [{"text": i.get("text"), "label": i.get("label")} for i in s.get("insights", [])[:3]]
    return f"{p}{t}{chart}{note}{x.chips(ins, end + .4)}"


def facts(s, x):
    p, e = x.prompt(s, "cat fun_facts.txt")
    t, e = x.typed(s.get("title"), e + .1, "h", 30)
    boxes = ""
    for j, f in enumerate(s.get("facts", [])[:4]):
        d = e + .3 + j * .65
        q, qe = x.typed(f.get("question"), d + .2, "q", 46)
        v = (f'<div class="v" data-a="decode" data-d="{qe + .1:.2f}" data-u=".8" data-txt="{esc(f.get("value"))}"></div>')
        x.texts.append(f.get("value"))
        lab = x.up(esc(f.get("label")), qe + .5, "l", .5, text=f.get("label") or "")
        det = x.up(esc(f.get("detail")), qe + .7, "dt", .5, text=f.get("detail") or "") if f.get("detail") else ""
        boxes += x.up(f'<span class="tag">#{j + 1:02d}</span>{q}{v}{lab}{det}', d, "fact", .5)
    return f'{p}{t}<div class="facts gap">{boxes}</div>'


def donut(s, x):
    p, e = x.prompt(s, "top -o time")
    t, e = x.typed(s.get("title"), e + .1, "h", 30)
    items = s.get("items", [])[:6]
    total = sum(num(i.get("value")) for i in items) or 1
    rows = [[str(i.get("label")), num(i.get("value")), f'{round(100 * num(i.get("value")) / total)}%', j == 0] for j, i in enumerate(items)]
    x.texts += [r[0] for r in rows]
    d0 = e + .3
    st = .2
    u = .9 + st * max(0, len(rows) - 1)
    c = s.get("center") or {}
    cap = x.up(f'<b>{esc(c.get("value"))}</b><br>{esc(c.get("label"))}', d0 + .6, "dcap", .6, text=f'{c.get("value", "")} {c.get("label", "")}') if c else ""
    spin = f'<pre class="donut" data-a="donut" data-d="{d0:.2f}" data-u=".8" data-w="34" data-h="17"></pre>'
    legend = (f'<pre class="g sm" data-a="hbars" data-d="{d0 + .3:.2f}" data-u="{u:.2f}" data-st="{st}" data-w="14" '
              f'data-items="{esc(json.dumps(rows))}"></pre>')
    return f'{p}{t}<div class="drow gap"><div>{spin}{cap}</div>{legend}</div>'


def top(s, x):
    p, e = x.prompt(s, "sort -r highlights")
    t, e = x.typed(s.get("title"), e + .1, "h", 30)
    rows = ""
    for j, it in enumerate(s.get("items", [])[:5], 1):
        det = f'<div class="det">└─ {esc(it.get("detail"))}</div>' if it.get("detail") else ""
        rows += x.up(f'<div><span class="a">{j:02d}</span> ▸ <b>{esc(it.get("name"))}</b></div>{det}', e + .2 + j * .45, "trow", .5,
                     text=f'{it.get("name", "")} {it.get("detail", "")}')
    return f"{p}{t}<div class=gap>{rows}</div>"


def timeline(s, x):
    p, e = x.prompt(s, "git log --oneline")
    t, e = x.typed(s.get("title"), e + .1, "h", 30)
    its = s.get("items", [])[:7]
    rows = ""
    for j, it in enumerate(its):
        d = e + .3 + j * .5
        last = " last" if j == len(its) - 1 else ""
        det = f'<div class="sub">{esc(it.get("detail"))}</div>' if it.get("detail") else ""
        rows += x.up(f'<span class="when">{esc(it.get("when"))}</span><span class="r{last}"><i class="dot" data-a="on" data-d="{d + .3:.2f}">●</i></span>'
                     f'<div><b>{esc(it.get("label"))}</b>{det}</div>', d, "tl", .5, text=f'{it.get("when", "")} {it.get("label", "")} {it.get("detail", "")}')
    return f"{p}{t}<div class='tls gap'>{rows}</div>"


def persona(s, x):
    p, e = x.prompt(s, "./persona --reveal")
    k, e = x.typed("> " + str(s.get("kicker") or "work persona found"), e + .2, "txt a2", 40)
    name, e = x.typed(f'*{s.get("name", "")}*', e + .3, "h xl", 22)
    body, e = x.typed(s.get("body"), e + .2, "txt", 44)
    traits = x.chips(s.get("traits", [])[:4], e + .2)
    spots = [(96, 18), (98, 52), (94, 86), (3, 93), (62, 97), (84, 5), (36, 97)]
    sparks = "".join(f'<span style="left:{a}%;top:{b}%">{"*+·◆"[j % 4]}</span>' for j, (a, b) in enumerate(spots))
    return (f'{p}<div class="badge gap"><span class="tag">ACHIEVEMENT UNLOCKED</span>'
            f'<div class="sparks" data-a="twinkle" data-d="{e:.2f}" data-u=".1">{sparks}</div>{k}{name}{body}{traits}</div>')


def win(s, x):
    p, e = x.prompt(s, "./celebrate")
    art = TROPHY.replace("{y}", (x.year or "2026")[-4:].rjust(4))
    x.texts.append("trophy")
    cup = f'<pre class="g a trophy" data-a="decode" data-d="{e + .1:.2f}" data-u="1" data-txt="{esc(art)}"></pre>'
    t, e2 = x.typed(s.get("title"), e + 1.2, "h", 28)
    b, e3 = x.typed(s.get("body"), e2 + .2, "txt", 44)
    tag = x.chips([s.get("tag")] if s.get("tag") else [], e3 + .2)
    return f"{p}<div class=gap>{cup}</div><div class=gap></div>{t}{b}{tag}"


def lst(s, x):
    p, e = x.prompt(s, "cat lessons.md")
    t, e = x.typed(s.get("title"), e + .1, "h", 30)
    rows = ""
    for it in s.get("items", [])[:4]:
        r, e = x.typed(f"*[x]* {it}", e + .35, "li", 40)
        rows += r
    return f"{p}{t}<div class=gap>{rows}</div>"


def quote(s, x):
    p, e = x.prompt(s, "cat quote.txt")
    q = x.up("“", e, "qm a", .5)
    t, e = x.typed(s.get("text"), e + .3, "h", 34)
    who, _ = x.typed(f'-- {s.get("attribution")}' if s.get("attribution") else "", e + .2, "txt", 40)
    return f"{p}{q}{t}{who}"


def closing(s, x):
    nxt = s.get("watermark") if isinstance(s.get("watermark"), str) else (str(int(x.year) + 1) if x.year.isdigit() else "next")
    p, e = x.prompt(s, f'echo "see you in {nxt}"')
    blk = x.art(s.get("art", "horizon"), 165, 34, e + .1, f"{nxt} →")
    t, e = x.typed(s.get("title"), e + 1.0, "h", 28)
    b, e = x.typed(s.get("body"), e + .2, "txt", 46)
    cta = x.chips([f"→ {s.get('cta')}"] if s.get("cta") else [], e + .2)
    end, _ = x.typed("$ ", e + .9, "prompt gap", 10, keep=True)
    return f"{p}<div class=gap></div>{blk}<div class=gap></div>{t}{b}{cta}{end}"


def statement(s, x):
    p, e = x.prompt(s, "echo")
    t, e = x.typed(s.get("title"), e + .2, "h xl", 28)
    b, _ = x.typed(s.get("body"), e + .2, "txt", 44)
    return f"{p}{t}{b}"


def summary(s, x):
    """The share card: a printed receipt of the year."""
    pr = x.person
    year = x.year
    row = lambda a, b, cls="row": f'<div class="{cls}"><span>{esc(a)}</span><span class="dots"></span><span>{esc(b)}</span></div>'  # noqa: E731
    stats_ = "".join(row(str(st.get("label", "")).upper(), st.get("value")) for st in s.get("stats", [])[:4])
    top_ = "".join(f'<div>{j:02d} {esc(t.get("name") if isinstance(t, dict) else t)}</div>' for j, t in enumerate(s.get("top", [])[:4], 1))
    facts_ = "".join(row(str(f.get("label", "")).upper(), f.get("value")) for f in (s.get("facts") or [])[:3])
    pers = row("PERSONA", s.get("persona")) if s.get("persona") else ""
    seed = int(hashlib.sha1(f'{pr.get("name")}{year}'.encode()).hexdigest(), 16)
    bars_ = "".join("▌▍▎▏█▊▋"[(seed >> (j * 3)) % 7] for j in range(30))
    nxt = str(int(year) + 1) if year.isdigit() else "NEXT YEAR"
    inner = (f'<div class="c t">{esc(s.get("title") or "YEAR IN WORK").upper()}</div>'
             f'<div class="c s">RECEIPT #{esc(year)} · {esc(str(pr.get("name", "")).upper())}</div>'
             f'<div class="c s">{esc(pr.get("role"))}</div><hr>{stats_}<hr>'
             f'<div class="s">{esc(str(s.get("top_label") or "TOP OF MY YEAR").upper())}</div>{top_}<hr>{pers}{facts_}'
             f'{"<hr>" if (pers or facts_) else ""}{row("TOTAL", "1 GOOD YEAR", "row tot")}'
             f'<div class="code">{bars_}</div><div class="c s">{esc((s.get("next") or f"THANK YOU · SEE YOU IN {nxt}"))}</div>')
    x.texts.append("receipt")
    return x.up(f'<div class="receipt">{inner}</div>', .2, "rwrap", .9)


SCENES = {"intro": intro, "bignumber": bignumber, "stats": stats, "bars": bars, "facts": facts, "donut": donut, "top": top,
          "timeline": timeline, "persona": persona, "win": win, "list": lst, "quote": quote, "closing": closing,
          "statement": statement, "summary": summary}


# ---------------------------------------------------------------- page
def length(kind, body_html, x, speed, R):
    ends = [float(d) + float(u) for d, u in re.findall(r'data-d="([\d.]+)" data-u="([\d.]+)"', body_html)]
    words = sum(len(re.findall(r"[^\W_]+", str(t))) for t in x.texts)
    read = min(3.0, max(1.8, words / R.WPM_WORDS_PER_SEC * .35))   # most text is read while it types
    return round(max(R.DUR.get(kind, 4.6), .25 + (max(ends) if ends else 2) / speed + read + .8), 2)


def build(data, th, fmt_name, pace_opt, R):
    W, H = R.SIZES[fmt_name]
    person = data.get("person", {})
    scenes_in = list(data.get("scenes") or data.get("slides") or [])
    for s in scenes_in:
        s["type"] = R.ALIASES.get(s.get("type", "statement"), s.get("type", "statement"))
    summary_scene = None
    if data.get("summary") and not any(s.get("type") == "summary" for s in scenes_in):
        summary_scene = dict(data["summary"], type="summary")
        fs = next((b for b in scenes_in if b.get("type") == "facts"), None)
        if fs and "facts" not in summary_scene:
            summary_scene["facts"] = fs.get("facts", [])[:3]
    speed = R.PACE.get(str(data.get("pace") or pace_opt or "relaxed"), 0.8)
    files = th.get("fonts", {}).get("mono", {}).get("files", {})
    fonts, notes, bold = "", [], None
    for key, rel in files.items():
        p = R.resolve(th, rel)
        if not p:
            notes.append(f"mono: {rel} not found, using system monospace")
            continue
        fonts += f"@font-face{{font-family:'YIW-mono';src:url('{R.data_uri(p)}');font-weight:{key}}}\n"
        if key.startswith("7") or bold is None:
            bold = p
    if bold is None:
        raise SystemExit("The ascii engine needs a monospace font file (fonts.mono.files in the theme).")
    c = th["colors"]
    root = ":root{" + "".join(f"--{k.replace('_', '-')}:{v};" for k, v in c.items()) + "}\n"
    css = (R.ENGINE / "ascii.css").read_text()
    for key, val in {"__W__": W, "__H__": H, "__AR__": f"{W / H:.5f}"}.items():
        css = css.replace(key, str(val))
    internal = data.get("edition") == "internal"
    name = str(person.get("name") or "")
    year = str(person.get("year") or "")
    first = (name.split() or ["me"])[0].lower()
    star = lambda side: STAR.replace("{side}", side)  # noqa: E731
    ticks = "".join(f'<i class="tk {sd}" style="top:{y}%"></i>' for y in (25, 50, 75) for sd in ("l", "r"))

    def page(scene_list, card=False):
        parts, meta = [], []
        n = len(scene_list)
        for i, s in enumerate(scene_list):
            k = s["type"]
            x = AX(th, person, bold, i, n, first)
            body = SCENES.get(k, statement)(s, x)
            rib = f'<div class="ribbon">{esc(data.get("edition_label") or "INTERNAL · DO NOT SHARE")}</div>' if internal else ""
            page_no = f"{i + 1:02d} / {n:02d}"
            prog = "receipt.txt" if card else "▪" * (i + 1) + "·" * (n - i - 1)
            frame = (f'<div class="frame"><i class="v l"></i><i class="v r"></i><i class="hz"></i>{ticks}{star("l")}{star("r")}'
                     f'<span class="lab l">{esc(name.upper())}</span><span class="lab r">YEAR IN WORK · {esc(year)}</span></div>')
            inner = f'<div class="content">{body}</div>'
            if not card:
                inner = (f'<div class="win"><div class="tb"><span class="dots"><i></i><i></i><i></i></span>'
                         f'<span>{esc(first)}@{esc(year or "work")} — zsh</span><span class="pg">{page_no}</span></div>{inner}</div>')
            parts.append(f'<section class="scene k-{k}" id="s{i}"><pre class="field"></pre><div class="smoke"><i></i><i></i></div>{frame}{rib}'
                         f'{inner}<div class="foot"><span>{esc(prog)}</span><span class="r">{"" if card else page_no}</span></div>'
                         f'<div class="vig"></div></section>')
            meta.append({"dur": float(s.get("duration") or length(k, body, x, speed, R)), "speed": speed})
        doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               f'<title>Year in review · {esc(name)}</title><style>{fonts}{root}{css}</style></head><body>'
               f'<div class="stage">{"".join(parts)}</div>'
               f'<script>window.VW={W};window.VH={H};window.SCENES={json.dumps(meta)};</script>'
               f'<script>{(R.ENGINE / "ascii.js").read_text()}</script></body></html>')
        return doc, meta

    video_doc, meta = page(scenes_in)
    card_doc = page([summary_scene], True)[0] if summary_scene else None
    return video_doc, meta, card_doc, (W, H), notes
