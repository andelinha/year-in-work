"""Terminal engine: the scenes of the animated ASCII look, used by themes that set "engine": "ascii".

Everything on screen is text in one monospace face. Titles are boxed headers drawn with + = | and
typed in; numbers are banners of # that decode out of noise; bars are filled with # = : X and dots;
boxes, chips, the window and the receipt are drawn with characters; dithered character images (a
globe, an eye, a sunrise) animate inside ASCII frames, and a character field drifts behind it all.
The page keeps the same contract as the main engine (setFrame, fit, loadFonts, SCENES meta), so
render.py films it, paces it and exports stills, the carousel and the share card the same way.
"""
import hashlib
import html
import json
import re
import textwrap

DM_W, DM_H = 0.6, 0.86       # a banner cell: one 0.6em glyph by a 0.86em line (a ## pixel comes out square)
CONTENT_U = 76               # content width inside the window, in --u
TITLE_U, TITLE_BIG_U = 2.9, 3.3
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


def plain(s):
    return str(s or "").replace("*", "")


# a 5x7 pixel font for banner numbers; each pixel is drawn as ## so the digits come out square
FONT57 = {
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####", "3": "####.|....#|....#|.###.|....#|....#|####.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": "..##.|.#...|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
    "+": ".....|..#..|..#..|#####|..#..|..#..|.....", "%": "##..#|##..#|...#.|..#..|.#...|#..##|#..##",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#", "h": "#....|#....|#.##.|##..#|#...#|#...#|#...#",
    ".": ".....|.....|.....|.....|.....|.##..|.##..", ",": ".....|.....|.....|.....|.##..|..#..|.#...",
    ":": ".....|.##..|.##..|.....|.##..|.##..|.....", "-": ".....|.....|.....|#####|.....|.....|.....",
    "$": "..#..|.####|#.#..|.###.|..#.#|####.|..#..", " ": ".....|.....|.....|.....|.....|.....|.....",
}


def dotmatrix(text, rows=7, font=None):
    """A banner: each character from a 5x7 pixel font, every pixel drawn as ##, over a faint grid of dots.
    Characters the pixel font lacks are traced from the real font instead."""
    text = str(text)
    glyphs = []
    for ch in text:
        g = FONT57.get(ch) or FONT57.get(ch.upper())
        glyphs.append(g.split("|") if g else traced(ch, font))
    rows = 7
    lines = []
    for r in range(rows):
        line = "  ".join("".join("##" if px == "#" else "  " for px in g[r]) for g in glyphs)
        lines.append(line.rstrip())
    cols = max(len("  ".join("xx" * len(g[0]) for g in glyphs)), 1)
    return "\n".join(lines), "\n".join("." * cols for _ in range(rows)), cols


def traced(ch, font):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(str(font), 200)
    im = Image.new("L", (160, 260), 0)
    ImageDraw.Draw(im).text((10, 0), ch, font=f, fill=255)
    box = im.getbbox() or (0, 0, 1, 1)
    px = im.crop(box).resize((5, 7), Image.BOX).load()
    return ["".join("#" if px[c, r] > 110 else "." for c in range(5)) for r in range(7)]


def wrap_marked(text, width):
    """Wrap text that uses *accent* markers, keeping the markers balanced on every line."""
    words, out, state = str(text or "").split(), [], False
    marked = []
    for w in words:
        open_ = state
        state ^= w.count("*") % 2 == 1
        marked.append((w, open_))
    lines = textwrap.wrap(" ".join(plain(w) for w, _ in marked), width) or [""]
    k = 0
    for ln in lines:
        n = len(ln.split())
        chunk = marked[k:k + n]
        k += n
        s = " ".join(w for w, _ in chunk)
        if chunk and chunk[0][1]:
            s = "*" + s
        if s.count("*") % 2:
            s += "*"
        out.append(s)
    return out


def abox(inner, cls="", tag="", foot="", attrs=""):
    """A box drawn with characters: + corners, - edges, | sides. Labels sit on the top and bottom edges."""
    t = f'<span class="lbl">{esc(tag)}</span>' if tag else ""
    f = f'<span class="lbl ft">{esc(foot)}</span>' if foot else ""
    edges = ('<span class="e et"></span><span class="e eb"></span><span class="e el"></span><span class="e er"></span>'
             '<span class="e ec ctl">+</span><span class="e ec ctr">+</span><span class="e ec cbl">+</span><span class="e ec cbr">+</span>')
    return f'<div class="ab {cls}"{attrs}>{edges}{t}{f}{inner}</div>'


class AX:
    def __init__(self, th, person, font, i, n, host="me"):
        self.th, self.person, self.font, self.i, self.n, self.host = th, person, font, i, n, host
        self.year = str(person.get("year") or "")
        self.texts = []

    def typed(self, text, d, cls="h", cps=30, keep=False, tag="div", typo=None):
        text = str(text or "")
        if not text:
            return "", d
        self.texts.append(text)
        keys = len(plain(text)) + (2 * len(typo[1]) + 3 if typo else 0)
        u = max(.3, keys / (cps * 1.25))
        caret = ' data-caret="keep"' if keep else ""
        ty = f' data-typo="{typo[0]}|{esc(typo[1])}"' if typo else ""
        return f'<{tag} class="{cls}" data-a="type" data-d="{d:.2f}" data-u="{u:.2f}" data-txt="{esc(text)}"{caret}{ty}></{tag}>', d + u

    def up(self, inner, d, cls="", u=.6, tag="div", text=""):
        if text:
            self.texts.append(text)
        return f'<{tag} class="{cls}" data-a="up" data-d="{d:.2f}" data-u="{u:.2f}">{inner}</{tag}>'

    def title(self, text, d, big=False, cps=34):
        """A boxed header: +====+ / | TEXT | / +====+. The frame draws, then the words type in."""
        if not text:
            return "", d
        fs = TITLE_BIG_U if big else TITLE_U
        cols = int(CONTENT_U / (fs * 0.6))
        w = cols - 4
        lines = wrap_marked(str(text).upper(), w)
        self.texts.append(text)
        u = .35 + sum(len(plain(ln)) for ln in lines) / (cps * 1.25)
        return (f'<pre class="tbox{" big" if big else ""}" data-a="box" data-snap="beat" data-d="{d:.2f}" data-u="{u:.2f}" data-w="{w}" '
                f'data-lines="{esc(json.dumps(lines))}"></pre>'), d + u

    def label(self, s):
        k = s.get("kicker") or s.get("type")
        return f'<div class="lab">[ {self.i + 1:02d} / {self.n:02d} ] · // {esc(slug(k).replace("_", " "))}</div>'

    def block(self, text, rows, d, maxbs=3.4, width=70, u=1.1, bs=None):
        """A number or short word as a banner of # that decodes out of scattered characters."""
        on, off, cols = dotmatrix(str(text), rows, self.font)
        bs = bs or min(maxbs, width / (cols * DM_W))
        self.texts.append(text)
        return (f'<div class="dm" style="--bs:{bs:.2f}"><pre class="off">{off}</pre>'
                f'<pre class="on" data-a="decode" data-snap="end" data-noise=".:+=#   " data-d="{d:.2f}" data-u="{u:.2f}" data-txt="{esc(on)}"></pre></div>')

    def art(self, kind, w, h, d, cap="", gaze=None):
        g = f' data-gd="{gaze[0]:.2f}" data-gu="{gaze[1]:.2f}"' if gaze else ""
        pre = f'<pre data-a="art" data-snap="beat" data-kind="{kind}" data-w="{w}" data-h="{h}" data-d="{d:.2f}" data-u=".9"{g}></pre>'
        return abox(pre, "art", foot=cap)

    def typo_for(self, s, cmd):
        """A realistic slip on a few commands (two letters swapped, then fixed). "typo": false turns it off."""
        if s.get("typo") is False or (s.get("typo") is None and self.i % 4 != 1):
            return None
        for m in re.finditer(r"[A-Za-z]{5,}", cmd):
            if m.start() == 0:
                continue
            j = m.start() + 2
            if cmd[j] != cmd[j + 1]:
                return (j, cmd[j + 1] + cmd[j])
        return None

    def prompt(self, s, default, d=0, label=True, cmd=None):
        cmd = cmd or s.get("cmd") or (f"./{slug(s.get('kicker'))}" if s.get("kicker") else default)
        t, e = self.typed(cmd, d + .15, "", 22, tag="span", typo=self.typo_for(s, cmd) if label else None)
        show = "" if label else f' data-a="fade" data-d="{d:.2f}" data-u=".12"'   # a later prompt appears when it is reached
        return f'{self.label(s) if label else ""}<div class="prompt"{show}><span class="host">{esc(self.host)}:~$</span> {t}</div>', e

    def chips(self, items, d):
        out = ""
        for j, c in enumerate(items):
            if isinstance(c, dict):
                v, label = c.get("text") or c.get("value") or "", c.get("label") or ""
            else:
                v, label = str(c), ""
            inner = f'<span class="d">[</span> <b>{esc(v)}</b>' + (f" <span>{esc(label)}</span>" if label else "") + ' <span class="d">]</span>'
            out += self.up(inner, d + j * .2, "chip", .5, "span", f"{v} {label}")
        return f'<div class="chips">{out}</div>' if out else ""


def num(v):
    try:
        return float(str(v).replace(",", "").replace("%", "").replace("+", "").replace("K", "000"))
    except ValueError:
        return 0.0


# ---------------------------------------------------------------- scenes
def intro(s, x):
    b, t0 = "", 0
    if s.get("boot", True):
        lines = s.get("boot_lines") or [[f"year-in-work v{x.year or '1'}.12 (tty1)", ""], ["checking memories", "[ OK ]"],
                                         [f"mounting /{x.year or 'year'}", "[ OK ]"], ["loading highlights", "[ OK ]"]]
        w = max(len(a) for a, _ in lines) + 6
        lines = [[a if not ok else a + " " + "." * (w - len(a)), ok] for a, ok in lines]
        x.texts.append("boot")
        b = f'<pre class="boot" data-a="boot" data-d="0" data-u="1.9" data-lines="{esc(json.dumps(lines))}"></pre>'
        t0 = 2.0
    p, e = x.prompt(s, "whoami", t0)
    who = s.get("subtitle") or " · ".join(v for v in (x.person.get("name"), x.person.get("role")) if v)
    w, e = x.typed(who, e + .15, "out", 44)
    title_d = e + 1.0
    t, te = x.title(s.get("title"), title_d, True)
    eye = x.art(s.get("art", "eye"), 162, 36, e + .1, s.get("art_caption", "[ observes · learns · evolves ]"), gaze=(title_d + .35, te - title_d - .35))
    return f"{b}{p}{w}<div class=gap></div>{eye}<div class=gap></div>{t}"


def bignumber(s, x):
    p, e = x.prompt(s, "count")
    st = f'<div class="out" data-a="spin" data-d="{e + .1:.2f}" data-u="1.1" data-txt="{esc(s.get("status") or "counting...")}"></div>'
    x.texts.append("counting")
    e += 1.2
    blk = x.block(s.get("value"), 7, e + .1, 4.2, 74 if not s.get("art") else 44)
    globe = x.art(s.get("art"), 56, 30, e) if s.get("art") else ""
    lab, e2 = x.typed(f'// {plain(s.get("label"))}', e + 1.3, "blk-label", 30)
    cap, e3 = x.typed(s.get("caption"), e2 + .2, "txt", 42)
    chips = x.chips(s.get("floaters") or [], e3 + .2)
    side = f'<div style="flex:1;min-width:0">{globe}</div>' if globe else ""
    return f'{p}{st}<div class="drow gap"><div>{blk}</div>{side}</div>{lab}{cap}{chips}'


def stats(s, x):
    p, e = x.prompt(s, "stats")
    t, e = x.title(s.get("title"), e + .1)
    rows = ""
    sts = s.get("stats", [])[:4]
    widest = max((dotmatrix(str(st.get("value")), 7, x.font)[2] for st in sts), default=1)
    bs = min(1.9, 38 / (widest * DM_W))
    for j, st in enumerate(sts):
        d = e + .3 + j * .55
        blk = x.block(st.get("value"), 7, d, u=.9, bs=bs)
        lab, _ = x.typed(f'// {plain(st.get("label"))}', d + .7, "sl", 44)
        rows += f'<div class="srow"><div class="sv">{blk}</div>{lab}</div>'
    src, _ = x.typed(s.get("source"), e + 2.6, "txt sm", 50)
    return f"{p}{t}<div class=srows>{rows}</div>{src}"


def bars(s, x):
    p, e = x.prompt(s, "plot")
    t, e = x.title(s.get("title"), e + .1)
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
                 f'data-labels="{esc(json.dumps(labels))}" data-shown="{esc(json.dumps(shown))}" data-hi="{hi}" data-rows="10"></pre>')
        end = d0 + u
    else:
        st = .28
        rows = [[str(i.get("label", "")), v, sh, j == hi] for j, (i, v, sh) in enumerate(zip(items, vals, shown))]
        u = .9 + st * max(0, n - 1)
        chart = (f'<pre class="g chart" data-a="hbars" data-snap="beat" data-d="{d0:.2f}" data-u="{u:.2f}" data-st="{st}" data-w="36" '
                 f'data-items="{esc(json.dumps(rows))}"></pre>')
        end = d0 + u
        x.texts += [r[0] for r in rows]
    key = '<div class="key"><span class="a">##</span> = top   <span class="a2">==</span> = the rest   <span class="dd">..</span> = scale</div>' if not vertical else \
        '<div class="key"><span class="a">XX</span> = peak   <span class="a2">::</span> = the rest</div>'
    note, _ = x.typed(f'// {plain(s.get("note"))}' if s.get("note") else "", end + .1, "txt sm", 50)
    ins = [{"text": i.get("text"), "label": i.get("label")} for i in s.get("insights", [])[:3]]
    return f"{p}{t}{x.up(key, d0, '', .5)}{chart}{note}{x.chips(ins, end + .4)}"


def facts(s, x):
    p, e = x.prompt(s, "cat fun_facts.txt")
    t, e = x.title(s.get("title"), e + .1)
    boxes = ""
    for j, f in enumerate(s.get("facts", [])[:4]):
        d = e + .3 + j * .65
        q, qe = x.typed(f.get("question"), d + .2, "q", 46)
        v = f'<div class="v" data-a="decode" data-d="{qe + .1:.2f}" data-u=".8" data-txt="{esc(f.get("value"))}"></div>'
        x.texts.append(f.get("value"))
        lab = x.up(esc(f"// {f.get('label', '')}"), qe + .5, "l", .5, text=f.get("label") or "")
        det = x.up(esc(f.get("detail")), qe + .7, "dt", .5, text=f.get("detail") or "") if f.get("detail") else ""
        boxes += x.up(abox(f"{q}{v}{lab}{det}", "fact", f"[ #{j + 1:02d} ]"), d, "", .5)
    return f'{p}{t}<div class="facts gap">{boxes}</div>'


def donut(s, x):
    p, e = x.prompt(s, "top -o time")
    t, e = x.title(s.get("title"), e + .1)
    items = s.get("items", [])[:6]
    total = sum(num(i.get("value")) for i in items) or 1
    rows = [[str(i.get("label")), num(i.get("value")), f'{round(100 * num(i.get("value")) / total)}%', j == 0] for j, i in enumerate(items)]
    x.texts += [r[0] for r in rows]
    d0 = e + .3
    st = .2
    u = .9 + st * max(0, len(rows) - 1)
    c = s.get("center") or {}
    cap = x.up(f'<b>{esc(c.get("value"))}</b><br>// {esc(c.get("label"))}', d0 + .6, "dcap", .6, text=f'{c.get("value", "")} {c.get("label", "")}') if c else ""
    spin = f'<pre class="donut" data-a="donut" data-d="{d0:.2f}" data-u=".8" data-w="34" data-h="17"></pre>'
    legend = (f'<pre class="g sm" data-a="hbars" data-d="{d0 + .3:.2f}" data-u="{u:.2f}" data-st="{st}" data-w="16" '
              f'data-items="{esc(json.dumps(rows))}"></pre>')
    return f'{p}{t}<div class="drow gap"><div>{spin}{cap}</div>{legend}</div>'


def top(s, x):
    p, e = x.prompt(s, "sort -r highlights")
    t, e = x.title(s.get("title"), e + .1)
    rows = ""
    for j, it in enumerate(s.get("items", [])[:5], 1):
        det = f'<div class="det">`-- {esc(it.get("detail"))}</div>' if it.get("detail") else ""
        rows += x.up(f'<div><span class="a">{j:02d}</span> &gt; <b>{esc(it.get("name"))}</b></div>{det}', e + .2 + j * .45, "trow", .5,
                     text=f'{it.get("name", "")} {it.get("detail", "")}')
    return f"{p}{t}<div class=gap>{rows}</div>"


def timeline(s, x):
    p, e = x.prompt(s, "git log --oneline")
    t, e = x.title(s.get("title"), e + .1)
    its = s.get("items", [])[:7]
    rows = ""
    for j, it in enumerate(its):
        d = e + .3 + j * .5
        last = " last" if j == len(its) - 1 else ""
        det = f'<div class="sub">{esc(it.get("detail"))}</div>' if it.get("detail") else ""
        rows += x.up(f'<span class="when">{esc(it.get("when"))}</span><span class="r{last}"><i class="dot" data-a="on" data-d="{d + .3:.2f}">*</i></span>'
                     f'<div><b>{esc(it.get("label"))}</b>{det}</div>', d, "tl", .5, text=f'{it.get("when", "")} {it.get("label", "")} {it.get("detail", "")}')
    return f"{p}{t}<div class='tls gap'>{rows}</div>"


def persona(s, x):
    """The persona as a few lines of code: a found message, a string, a comment and an array."""
    p, e = x.prompt(s, "./persona --reveal")
    k, e = x.typed("> " + str(s.get("kicker") or "work persona found"), e + .2, "out a2", 40)
    name, e = x.typed(f'persona = *"{s.get("name", "")}"*', e + .3, "code big", 22)
    bot_d = e
    body, e = x.typed(f'// {s.get("body")}' if s.get("body") else "", e + .2, "code cm", 44)
    traits = ", ".join(f'*"{str(t).lower()}"*' for t in s.get("traits", [])[:4])
    tr, e = x.typed(f"traits = [{traits}]" if traits else "", e + .2, "code", 40)
    spots = [(96, 18), (98, 52), (94, 86), (3, 93), (62, 97), (84, 5), (36, 97)]
    sparks = "".join(f'<span style="left:{a}%;top:{b}%">{"*+.*"[j % 4]}</span>' for j, (a, b) in enumerate(spots))
    sp = f'<div class="sparks" data-a="twinkle" data-d="{e:.2f}" data-u=".1">{sparks}</div>'
    bt = f'<pre class="bot" data-a="bot" data-snap="beat" data-d="{bot_d:.2f}" data-u=".3"></pre>' if s.get("bot", True) else ""
    return f'{p}<div class="gap"></div>{abox(sp + bt + k + name + body + tr, "badge", "[ achievement unlocked ]")}'


def win(s, x):
    p, e = x.prompt(s, "./celebrate")
    art = TROPHY.replace("{y}", (x.year or "2026")[-4:].rjust(4))
    x.texts.append("trophy")
    cup = f'<pre class="g a trophy" data-a="decode" data-d="{e + .1:.2f}" data-u="1" data-txt="{esc(art)}"></pre>'
    t, e2 = x.title(s.get("title"), e + 1.2)
    b, e3 = x.typed(s.get("body"), e2 + .2, "txt", 44)
    tag = x.chips([s.get("tag")] if s.get("tag") else [], e3 + .2)
    conf = f'<pre class="confetti" data-a="confetti" data-snap="down" data-d="{e + 1.0:.2f}" data-u="3" data-ox=".17"></pre>' if s.get("confetti", True) else ""
    return f"{p}<div class='gap cupwrap'>{conf}{cup}</div><div class=gap></div>{t}{b}{tag}"


def lst(s, x):
    p, e = x.prompt(s, "cat lessons.md")
    t, e = x.title(s.get("title"), e + .1)
    rows = ""
    for j, it in enumerate(s.get("items", [])[:4], 1):
        r, e = x.typed(f"*[x]* {it}", e + .35, "li", 40)
        rows += f'<div class="ln"><span class="no">{j:02d}</span>{r}</div>'
    return f"{p}{t}<div class=gap>{rows}</div>"


def quote(s, x):
    p, e = x.prompt(s, "cat quote.txt")
    t, e = x.typed(f'"{s.get("text")}"', e + .3, "code big", 34)
    who, _ = x.typed(f'-- {s.get("attribution")}' if s.get("attribution") else "", e + .2, "txt", 40)
    return f"{p}{t}{who}"


def closing(s, x):
    nxt = s.get("watermark") if isinstance(s.get("watermark"), str) else (str(int(x.year) + 1) if x.year.isdigit() else "next")
    if s.get("joke", True) and x.year:
        p1, e = x.prompt(s, "", 0, cmd=f"sudo rm -rf {x.year}")
        err = x.up(esc(f"rm: cannot remove '{x.year}': memories are read-only"), e + .25, "out a2", .4, text="memories are read-only")
        p2, e = x.prompt(s, f'echo "see you in {nxt}"', e + .9, label=False)
        p = p1 + err + p2
    else:
        p, e = x.prompt(s, f'echo "see you in {nxt}"')
    blk = x.art(s.get("art", "horizon"), 162, 32, e + .1, f"[ {nxt} -> ]")
    t, e = x.title(s.get("title"), e + 1.0, True)
    b, e = x.typed(s.get("body"), e + .2, "txt", 46)
    cta = x.chips([f"{s.get('cta')} ->"] if s.get("cta") else [], e + .2)
    end, _ = x.typed(" ", e + .9, "", 10, keep=True, tag="span")
    last = f'<div class="prompt gap" data-a="fade" data-d="{e + .9:.2f}" data-u=".12"><span class="host">{esc(x.host)}:~$</span>{end}</div>'
    return f'{p}<div class=gap></div>{blk}<div class=gap></div>{t}{b}{cta}{last}'


def credits(s, x):
    """Credits as a file: who made the music, what it was made with. Then the session ends."""
    p, e = x.prompt(s, "cat CREDITS")
    t, e = x.title(s.get("title") or "Credits", e + .1)
    lines = [(str(a or ""), str(b or "")) for a, b in s.get("lines", [])]
    w = max((len(a) for a, _ in lines), default=0) + 3
    rows = ""
    for a, b in lines:
        lab = f"{a} {'.' * (w - len(a))} " if a else " " * (w + 2)
        r, e = x.typed(f"{lab}*{b}*", e + .15, "cr", 48)
        rows += r
    end = ""
    if s.get("logout", True):
        lp, e = x.prompt(s, "", e + .5, label=False, cmd="logout")
        end = lp + x.up(esc(s.get("end") or "[Process completed]"), e + .3, "out", .4, text="process completed")
    return f"{p}{t}<div class=gap>{rows}</div><div class=gap></div>{end}"


def statement(s, x):
    p, e = x.prompt(s, "echo")
    t, e = x.title(s.get("title"), e + .2, True)
    b, _ = x.typed(s.get("body"), e + .2, "txt", 44)
    return f"{p}{t}{b}"


def summary(s, x):
    """The share card: a receipt printed in characters."""
    pr = x.person
    year = x.year
    W = 40
    lines = []

    def center(t):
        return esc(str(t)[:W].center(W))

    def row(a, b, cls=""):
        a, b = str(a)[:W - len(str(b)) - 2], str(b)
        dots = "." * max(1, W - len(a) - len(b) - 2)
        txt = f"{esc(a)} <span class=dd>{dots}</span> {esc(b)}"
        return f'<span class="{cls}">{txt}</span>' if cls else txt

    edge = "+" + "=" * (W + 2) + "+"
    rule = "|" + " " + "-" * W + " " + "|"
    side = lambda t: f"| {t} |"  # noqa: E731
    lines.append(edge)
    lines.append(side(f'<span class="a">{center(str(s.get("title") or "year in work").upper())}</span>'))
    lines.append(side(center(f"RECEIPT #{year} · {str(pr.get('name', '')).upper()}")))
    cashier = s.get("cashier", "claude")
    if cashier:
        lines.append(side(f'<span class="d">{center(f"CASHIER: {str(cashier).upper()} · TERMINAL 01")}</span>'))
    role = str(pr.get("role") or "")
    for r in textwrap.wrap(role, W)[:2]:
        lines.append(side(f'<span class="d">{center(r)}</span>'))
    lines.append(rule)
    for st in s.get("stats", [])[:4]:
        lines.append(side(row(str(st.get("label", "")).upper(), st.get("value"))))
    lines.append(rule)
    lines.append(side(f'<span class="d">{esc(str(s.get("top_label") or "top of my year").upper().ljust(W))}</span>'))
    for j, t in enumerate(s.get("top", [])[:4], 1):
        name = t.get("name") if isinstance(t, dict) else t
        lines.append(side(esc(f"{j:02d} {name}"[:W].ljust(W))))
    lines.append(rule)
    if s.get("persona"):
        lines.append(side(row("PERSONA", s.get("persona"))))
    for f in (s.get("facts") or [])[:3]:
        lines.append(side(row(str(f.get("label", "")).upper(), f.get("value"))))
    lines.append(rule)
    lines.append(side(row("TOTAL", "1 GOOD YEAR", "a")))
    seed = int(hashlib.sha1(f'{pr.get("name")}{year}'.encode()).hexdigest(), 16)
    code = "".join("|!Il:" [(seed >> (j * 3)) % 5] for j in range(W))
    lines.append(side(esc(code)))
    nxt = str(int(year) + 1) if year.isdigit() else "NEXT YEAR"
    lines.append(side(center(s.get("next") or f"THANK YOU · SEE YOU IN {nxt}")))
    if s.get("small_print", True):
        lines.append(side(f'<span class="d">{center(s.get("small_print") if isinstance(s.get("small_print"), str) else "NO REFUNDS ON TIME WELL SPENT")}</span>'))
    lines.append("\\/" * ((W + 4) // 2))
    x.texts.append("receipt")
    return f'<pre class="receipt" data-a="print" data-d=".2" data-u="1.6">{chr(10).join(lines)}</pre>'


SCENES = {"intro": intro, "bignumber": bignumber, "stats": stats, "bars": bars, "facts": facts, "donut": donut, "top": top,
          "timeline": timeline, "persona": persona, "win": win, "list": lst, "quote": quote, "closing": closing,
          "statement": statement, "summary": summary, "credits": credits}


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
    ticks = "".join(f'<i class="tk {sd}" style="top:{y}%"></i>' for y in (25, 50, 75) for sd in ("l", "r"))

    def page(scene_list, card=False):
        parts, meta = [], []
        n = len(scene_list)
        for i, s in enumerate(scene_list):
            k = s["type"]
            x = AX(th, person, bold, i, n, first)
            body = SCENES.get(k, statement)(s, x)
            rib = f'<div class="ribbon">[ {esc(data.get("edition_label") or "internal · do not share")} ]</div>' if internal else ""
            page_no = f"{i + 1:02d} / {n:02d}"
            prog = esc("[ receipt.txt ]") if card else '<span class="snake"></span>'
            frame = (f'<div class="frame"><i class="v l"></i><i class="v r"></i><i class="hz"></i>{ticks}<span class="st l">+</span><span class="st r">+</span>'
                     f'<span class="lab l">{esc(name.upper())}</span><span class="lab r">YEAR IN WORK · {esc(year)}</span></div>')
            inner = f'<div class="content">{body}</div>'
            if not card:
                inner = abox(inner, "win", f"[ {first}@{year or 'work'} -- zsh ]")
            parts.append(f'<section class="scene k-{k}" id="s{i}"><pre class="field"></pre>{frame}{rib}'
                         f'{inner}<div class="foot"><span>{prog}</span><span class="r">{"" if card else (("<span class=dd>↑↑↓↓←→←→BA</span>   " if i == n - 1 else "") + page_no)}</span></div>'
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
