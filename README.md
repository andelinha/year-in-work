# Year in Work

**Your year at work, turned into an animated recap you can actually share.**

Year in Work is an open-source [Claude](https://claude.ai) skill and renderer. It reads your own Slack, Google Drive, Gmail, calendar and meeting notes, finds your highlights, counts what you did and turns it into an animated recap with the calm look of a well-made product deck: serif headlines on dark and light surfaces with slowly drifting blurred colour, a chart that plays your year back month by month, fun facts that flip over like a guessing game, numbers that count up, your top 5, a work persona, and a cursor that clicks through the highlights.

<p align="center"><img src="examples/output/preview.gif" width="360" alt="Animated preview of a year-in-work video"></p>

<p align="center"><img src="docs/keyframes.png" width="100%" alt="Key frames: intro, chart, fun facts, top 5, persona and closing"></p>

It makes **two editions** every time:

- **Internal**, for your team. Client names and internal numbers are allowed, and every frame says "Internal · do not share".
- **Public**, for LinkedIn. Only what is safe to post: aggregate impact, published company facts and lessons. Every fact is sorted into *public*, *internal* or *private* and cross-checked against public sources before anything is rendered.

## What you get

| File | Use it for |
|---|---|
| `year-in-review.mp4` | A native video post (LinkedIn, Instagram) 4:5 by default, 9:16 or 1:1 on request |
| `carousel.pdf` | A LinkedIn document post, one page per scene |
| `share-card.png` | A single-image summary |
| `cover.jpg` | The thumbnail for the video post |
| `motion.html` | The animation itself, playable in Chrome |

<p align="center">
<img src="examples/output/scene-01.jpg" width="200" alt="Intro scene">
<img src="examples/output/scene-03.jpg" width="200" alt="Chart that plays the year back">
<img src="examples/output/scene-04.jpg" width="200" alt="Fun facts that flip over">
<img src="examples/output/scene-09.jpg" width="200" alt="Persona scene">
</p>

## Use it with Claude

1. Download this repository as a zip.
2. In Claude, add it as a skill (Settings → Capabilities → Skills, or your organisation's skill library). In Claude Code, put the folder in `~/.claude/skills/`.
3. Connect the tools you use: Slack, Google Drive, Gmail, Google Calendar, and optionally a meeting-notes tool.
4. Ask: *"Make my year in work."*

Claude gathers and counts your work, sorts every fact into a sharing tier (playing it safe where unsure), and renders both editions in one go. It then shows you the table of facts so you can ask for changes.

## Use the renderer on its own

```bash
pip install -r requirements.txt
python -m playwright install chromium          # or use an installed Chrome
# ffmpeg is needed for video: brew install ffmpeg / apt install ffmpeg

python3 scripts/render.py examples/sample.json out/ --stills   # quick check, one still per scene
python3 scripts/render.py examples/sample.json out/ --gif      # video, carousel, share card, GIF
python3 scripts/render.py examples/sample.json out/ --format story --theme ink
```

Write your own content file by copying `examples/sample.json`. Every scene type and field is documented in [`references/scenes.md`](references/scenes.md).

### Scene types

`intro` · `statement` · `bignumber` · `stats` · `bars` · `facts` · `donut` · `top` · `timeline` · `win` · `persona` · `list` · `quote` · `closing`, plus a `summary` block for the share card.

Scenes alternate between a dark and a light surface, with blurred colour drifting behind them and light rising from the bottom with a fine halftone texture. Cards are dealt in, charts play back, fun facts flip over, and a cursor clicks through the highlights. Every frame is a pure function of time, so renders are deterministic. Open `motion.html` in any browser to watch it play: the layout uses container-query units, so it adapts to any window and to 4:5, 9:16 and 1:1.

## Make it yours

- **Themes**: `themes/paper.json` (espresso and paper surfaces with a terracotta sunrise, the default) and `themes/ink.json` (navy and porcelain with a cobalt glow). Both use Instrument Serif and Instrument Sans. The visual rules are written down in [`docs/design-philosophy.md`](docs/design-philosophy.md).
- **Your own brand**: copy `brands/_template/` to `brands/<your-brand>/`, drop in your brand guide (PDF, slides, screenshots or links), logo, fonts, approved icons and imagery, and ask Claude to *"build my brand pack"*. It reads the guide, fills in `theme.json` and shows you test frames before rendering. See [`brands/README.md`](brands/README.md). Brand packs are git-ignored (except the empty template), so trademarks stay out of public forks.
- **Music** (optional): videos are silent by default. `--music afrobeats`, `afro-house` or `afro-lofi` adds an original instrumental track composed in code by `scripts/music.py`; `--music your-track.mp3` uses a track you have the rights to.
- **Company rules**: copy `config/company.example.md` to `config/company.md` to tell the skill your public sources, approved numbers, internal code names and social media guidelines.

## Privacy

- Everything runs in your own Claude session with your own connected tools. Nothing is posted or sent for you.
- Private data (candidate or customer personal data, pay, HR, legal and security matters) never goes into either edition.
- Check your company's social media guidelines before posting. The skill links them if it finds them.

## How it works

`scripts/render.py` builds one HTML page per edition from your content and theme. `engine/engine.css` lays out every scene in container-query units and `engine/engine.js` animates surfaces, light, type, cards, charts and the cursor as a pure function of time. The renderer steps through the frames in headless Chromium, encodes each scene with ffmpeg and joins them into one MP4.

## Contributing

New scene types, illustrations and themes are welcome. Keep scenes readable on a phone: copy should still read clearly at 390 px wide.

## Licence

MIT. Fonts (Instrument Serif, Instrument Sans) are under the SIL Open Font License. Icons are drawn for this project and MIT-licensed with the code. "Year in Work" is not affiliated with any streaming service's year-end recap.
