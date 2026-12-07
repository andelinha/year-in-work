<p align="center">
  <img src="docs/banner.png" alt="Year in Work: your year at work, turned into an animated recap you can share, in the style you pick: terminal, paper, ink or your brand" width="100%">
</p>

<p align="center">
  <a href="https://github.com/andelinha/year-in-work/actions/workflows/ci.yml"><img src="https://github.com/andelinha/year-in-work/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-C2502B" alt="MIT license"></a>
  <a href="SKILL.md"><img src="https://img.shields.io/badge/Claude-skill-D97757?logo=anthropic&logoColor=white" alt="Claude skill"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python 3.9+">
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-welcome-56756A" alt="PRs welcome"></a>
</p>

<p align="center">
  <a href="#quick-start"><b>Quick start</b></a> ·
  <a href="#works-with-your-stack"><b>Works with your stack</b></a> ·
  <a href="#scenes"><b>Scenes</b></a> ·
  <a href="#styles"><b>Styles</b></a> ·
  <a href="#privacy-by-design"><b>Privacy</b></a> ·
  <a href="#faq"><b>FAQ</b></a> ·
  <a href="CONTRIBUTING.md"><b>Contribute</b></a>
</p>

<p align="center">
  <img src="examples/output/preview.gif" width="360" alt="Animated preview: the same chart scene playing in the terminal, paper and ink styles">
</p>

**Year in Work** is an open-source [Claude](https://claude.ai) skill and renderer. Ask Claude *"make my year in work"*: it looks at the tools you already use, finds your highlights, counts what you did, and turns it into an animated recap you can post on LinkedIn or share with your team. Before it builds, Claude asks which **style** you want: animated ASCII, a warm or a cool product deck, or your own brand. You get two editions every time: a **public** one that's safe to post and an **internal** one for colleagues.

## Features

- **Personal, not corporate.** Every scene is about you: your numbers, your wins, your lessons, your work persona.
- **Works with your stack.** Slack or Teams, Gmail or Outlook, Google or Microsoft calendars, Drive, OneDrive, Notion, Jira, GitHub, CRMs... or files you upload.
- **Counted, not guessed.** Every number has a method behind it (for example, "calendar events titled *interview*, Jan. 1 to Dec. 4").
- **Safe to share.** Each fact is sorted into public, internal or private before anything is rendered.
- **Made to be watched.** A chart that plays your year back month by month, fun facts that flip like a guessing game, numbers that count up, cards dealt in, and a cursor that clicks through the highlights.
- **Your style.** Claude asks before it builds: **terminal** (animated ASCII), **paper**, **ink**, or **your brand** from a kit you fill with your own guidelines, logo, fonts and icons. Every scene works in every style.
- **Runs anywhere.** Deterministic, offline renderer; a self-contained `motion.html` plays in any browser; 4:5, 9:16 and 1:1.

## What you get

| File | Use it for |
|---|---|
| `year-in-review.mp4` | A native video post (LinkedIn, Instagram, Teams, Slack). 4:5 by default, 9:16 or 1:1 on request |
| `carousel.pdf` | A LinkedIn document post: one slide per scene, ending on your share card |
| `share-card.png` | A one-image summary of your year |
| `cover.jpg` | The thumbnail for the video post |
| `motion.html` | The whole animation in one file, playable in any browser |
| caption | A first-person LinkedIn caption, ready to edit |

Every file comes in a public and an internal edition (`-internal` in the name, with an "Internal · do not share" label on every frame).

## Quick start

### With Claude (recommended)

1. [Download this repository as a zip](https://github.com/andelinha/year-in-work/archive/refs/heads/main.zip).
2. Add it as a skill in Claude (in the app's skills settings, or your organisation's skill library). In Claude Code, put the folder in `~/.claude/skills/`.
3. Connect the tools you use, or have an export ready (see below).
4. Ask: **"Make my year in work."** Add anything you like: *"focus on my client work"*, *"story format"*, *"add a company section"*.

Claude gathers and counts your work, plays it safe on anything uncertain, renders both editions in one go, then shows you the fact table so you can ask for changes. Nothing is posted or sent for you.

### Renderer only

```bash
git clone https://github.com/andelinha/year-in-work.git && cd year-in-work
make install          # Python packages and Chromium (ffmpeg is needed for video)
make stills           # one still per scene, to check layout
make video            # video, carousel, share card and cover in out/
make video THEME=ink FORMAT=story
```

Copy [`examples/sample.json`](examples/sample.json) to start your own content file. Every field is documented in [`references/scenes.md`](references/scenes.md), and [`schema/content.schema.json`](schema/content.schema.json) gives your editor autocomplete and validation.

## Works with your stack

The skill isn't tied to any product. It maps what you have into categories and uses the best source for each, suggests connectors for anything missing, and accepts files when you'd rather not connect something.

| Category | What it's used for | Works with (any one is enough) |
|---|---|---|
| Calendar | Charts, time split, fun facts | Google Calendar, Outlook / Microsoft 365, Apple, or an `.ics` / CSV export |
| Chat | Wins, praise, weekly updates | Slack, Microsoft Teams, Google Chat, Discord, Mattermost |
| Mail | Outcomes, recognition | Gmail, Outlook |
| Documents | What you created | Google Drive, OneDrive, SharePoint, Notion, Confluence, Dropbox, Box |
| Meetings | Decisions and quotes | Zoom, Teams, Google Meet notes, Gong, Fireflies, Otter, Granola |
| Work tracking | What you shipped | Jira, Linear, Asana, Monday, GitHub, GitLab, Figma |
| Role systems | The numbers your role is measured on | Salesforce, HubSpot, Greenhouse, Lever, Zendesk, Intercom |

No connectors at all? Upload a calendar export and run `python3 scripts/count_events.py calendar.ics --match "interview"` to get monthly counts, hours, your favourite day and hour, your longest streak and your busiest day. Or answer five quick questions and Claude builds a self-reported recap.

## How it works

```mermaid
flowchart LR
    A["Your tools or files<br/>chat · mail · calendar · docs<br/>meetings · tracker · CRM"] --> B["Map the stack<br/>pick sources, suggest connectors"]
    B --> C["Gather and count<br/>findings with methods"]
    C --> D{"Sharing tiers"}
    D -->|public| E["content.public.json"]
    D -->|internal| F["content.internal.json"]
    D -->|private| X["left out"]
    E --> G["render.py<br/>HTML engine + Chromium + ffmpeg"]
    F --> G
    G --> H["video · carousel · share card<br/>cover · motion.html"]
```

`scripts/render.py` turns a content file and a theme into one self-contained HTML page. `engine/engine.js` draws every frame as a pure function of `(scene, time)`, so renders are deterministic; the renderer steps through the frames in headless Chromium, encodes each scene with ffmpeg, and joins them into one MP4.

## Styles

Claude asks which style you want before it builds (or say it up front: *"make my year in work in terminal"*). The content stays the same, so you can render it again in another style at any time.

<p align="center"><img src="docs/styles.png" alt="The same two scenes in the terminal, paper and ink styles" width="100%"></p>

| Style | What it looks like | Good for |
|---|---|---|
| `terminal` | Animated ASCII where everything is text. Boxed headers type themselves, numbers are banners of `#`, bars are filled with `#`, `=`, `:` and dots, and boxes and frames are drawn with `+ - \|`. Dithered character images (an eye, a globe, a sunrise) move inside ASCII frames, and the share card is a printed receipt. JetBrains Mono. | Personal and brand-free recaps, technical audiences, standing out in a feed |
| `paper` | A calm product deck. Serif headlines on espresso and paper surfaces lit by a terracotta glow, white cards whose charts grow, numbers that count up and a cursor that clicks through. Instrument Serif and Sans ([design notes](docs/design-philosophy.md)). | Warm, editorial recaps |
| `ink` | The same deck in navy and porcelain with a cobalt glow. | Cooler, corporate recaps |
| your brand | Your guide, logo, fonts, icons and imagery, applied to the deck. Copy [`brands/_template/`](brands/_template) to `brands/<your-brand>/`, add your material and ask Claude to *"build my brand pack"*. It fills in `theme.json` and shows you test frames first. Brand packs are git-ignored, so trademarks stay out of public forks ([`brands/README.md`](brands/README.md)). | Company and team recaps |

Styles are plain JSON in [`themes/`](themes). A theme with `"engine": "ascii"` uses the ASCII engine, and any other theme uses the deck engine. New styles from the community are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

**Pace:** scenes stay on screen long enough to read, whatever the style. Each scene lasts until its last animation ends, plus reading time for the words on it. `"pace": "relaxed"` is the default; use `"normal"` for a quicker cut or `"slow"` for more air (or `--pace`).

## Scenes

Every scene exists in every style. Also available: `statement`, `stats` and `quote`.

<details open>
<summary><b>terminal</b></summary>

<table>
  <tr>
    <td align="center"><img src="examples/output/terminal/01-intro.jpg" width="180" alt="intro scene in the terminal style"><br><sub><b>intro</b> · who you are</sub></td>
    <td align="center"><img src="examples/output/terminal/02-big-number.jpg" width="180" alt="bignumber scene in the terminal style"><br><sub><b>bignumber</b> · your main number</sub></td>
    <td align="center"><img src="examples/output/terminal/03-chart.jpg" width="180" alt="bars scene in the terminal style"><br><sub><b>bars</b> · plays the year back</sub></td>
    <td align="center"><img src="examples/output/terminal/04-fun-facts.jpg" width="180" alt="facts scene in the terminal style"><br><sub><b>facts</b> · guess, then reveal</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="examples/output/terminal/05-donut.jpg" width="180" alt="donut scene in the terminal style"><br><sub><b>donut</b> · where time went</sub></td>
    <td align="center"><img src="examples/output/terminal/06-top-5.jpg" width="180" alt="top scene in the terminal style"><br><sub><b>top</b> · ranked list</sub></td>
    <td align="center"><img src="examples/output/terminal/07-timeline.jpg" width="180" alt="timeline scene in the terminal style"><br><sub><b>timeline</b> · moments in order</sub></td>
    <td align="center"><img src="examples/output/terminal/08-win.jpg" width="180" alt="win scene in the terminal style"><br><sub><b>win</b> · proudest moment</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="examples/output/terminal/09-persona.jpg" width="180" alt="persona scene in the terminal style"><br><sub><b>persona</b> · your work persona</sub></td>
    <td align="center"><img src="examples/output/terminal/10-lessons.jpg" width="180" alt="list scene in the terminal style"><br><sub><b>list</b> · lessons</sub></td>
    <td align="center"><img src="examples/output/terminal/11-closing.jpg" width="180" alt="closing scene in the terminal style"><br><sub><b>closing</b> · thanks and next</sub></td>
    <td align="center"><img src="examples/output/terminal/share-card.jpg" width="180" alt="share card scene in the terminal style"><br><sub><b>share card</b> · one image</sub></td>
  </tr>
</table>
</details>

<details>
<summary><b>paper</b></summary>

<table>
  <tr>
    <td align="center"><img src="examples/output/paper/01-intro.jpg" width="180" alt="intro scene in the paper style"><br><sub><b>intro</b> · who you are</sub></td>
    <td align="center"><img src="examples/output/paper/02-big-number.jpg" width="180" alt="bignumber scene in the paper style"><br><sub><b>bignumber</b> · your main number</sub></td>
    <td align="center"><img src="examples/output/paper/03-chart.jpg" width="180" alt="bars scene in the paper style"><br><sub><b>bars</b> · plays the year back</sub></td>
    <td align="center"><img src="examples/output/paper/04-fun-facts.jpg" width="180" alt="facts scene in the paper style"><br><sub><b>facts</b> · guess, then reveal</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="examples/output/paper/05-donut.jpg" width="180" alt="donut scene in the paper style"><br><sub><b>donut</b> · where time went</sub></td>
    <td align="center"><img src="examples/output/paper/06-top-5.jpg" width="180" alt="top scene in the paper style"><br><sub><b>top</b> · ranked list</sub></td>
    <td align="center"><img src="examples/output/paper/07-timeline.jpg" width="180" alt="timeline scene in the paper style"><br><sub><b>timeline</b> · moments in order</sub></td>
    <td align="center"><img src="examples/output/paper/08-win.jpg" width="180" alt="win scene in the paper style"><br><sub><b>win</b> · proudest moment</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="examples/output/paper/09-persona.jpg" width="180" alt="persona scene in the paper style"><br><sub><b>persona</b> · your work persona</sub></td>
    <td align="center"><img src="examples/output/paper/10-lessons.jpg" width="180" alt="list scene in the paper style"><br><sub><b>list</b> · lessons</sub></td>
    <td align="center"><img src="examples/output/paper/11-closing.jpg" width="180" alt="closing scene in the paper style"><br><sub><b>closing</b> · thanks and next</sub></td>
    <td align="center"><img src="examples/output/paper/share-card.jpg" width="180" alt="share card scene in the paper style"><br><sub><b>share card</b> · one image</sub></td>
  </tr>
</table>
</details>

<details>
<summary><b>ink</b></summary>

<table>
  <tr>
    <td align="center"><img src="examples/output/ink/01-intro.jpg" width="180" alt="intro scene in the ink style"><br><sub><b>intro</b> · who you are</sub></td>
    <td align="center"><img src="examples/output/ink/02-big-number.jpg" width="180" alt="bignumber scene in the ink style"><br><sub><b>bignumber</b> · your main number</sub></td>
    <td align="center"><img src="examples/output/ink/03-chart.jpg" width="180" alt="bars scene in the ink style"><br><sub><b>bars</b> · plays the year back</sub></td>
    <td align="center"><img src="examples/output/ink/04-fun-facts.jpg" width="180" alt="facts scene in the ink style"><br><sub><b>facts</b> · guess, then reveal</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="examples/output/ink/05-donut.jpg" width="180" alt="donut scene in the ink style"><br><sub><b>donut</b> · where time went</sub></td>
    <td align="center"><img src="examples/output/ink/06-top-5.jpg" width="180" alt="top scene in the ink style"><br><sub><b>top</b> · ranked list</sub></td>
    <td align="center"><img src="examples/output/ink/07-timeline.jpg" width="180" alt="timeline scene in the ink style"><br><sub><b>timeline</b> · moments in order</sub></td>
    <td align="center"><img src="examples/output/ink/08-win.jpg" width="180" alt="win scene in the ink style"><br><sub><b>win</b> · proudest moment</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="examples/output/ink/09-persona.jpg" width="180" alt="persona scene in the ink style"><br><sub><b>persona</b> · your work persona</sub></td>
    <td align="center"><img src="examples/output/ink/10-lessons.jpg" width="180" alt="list scene in the ink style"><br><sub><b>list</b> · lessons</sub></td>
    <td align="center"><img src="examples/output/ink/11-closing.jpg" width="180" alt="closing scene in the ink style"><br><sub><b>closing</b> · thanks and next</sub></td>
    <td align="center"><img src="examples/output/ink/share-card.jpg" width="180" alt="share card scene in the ink style"><br><sub><b>share card</b> · one image</sub></td>
  </tr>
</table>
</details>

## Privacy by design

| Tier | Internal edition | Public edition |
|---|---|---|
| **Public** (aggregates, published facts, lessons) | yes | yes |
| **Internal** (client names, internal numbers, colleagues) | yes | only as a safe rewrite |
| **Private** (candidates' or customers' personal data, pay, health, HR, legal, security) | never | never |

- Everything runs in your own Claude session with the tools and files you choose. The renderer makes no network requests.
- Company facts count as public only if a public source shows them; see [`references/sharing-tiers.md`](references/sharing-tiers.md).
- Check your company's social media guidelines before posting.

## Project structure

```
SKILL.md                 the Claude skill: workflow and rules
references/              data sources, sharing tiers, scenes, writing, role lenses, brand packs
scripts/render.py        content + theme -> HTML -> video, carousel, share card
scripts/count_events.py  calendar exports (.ics, CSV) -> counts and fun facts
scripts/music.py         optional background music, composed in code
scripts/beats.py         finds a track's beat grid so the video can sync to it
engine/                  the deck engine (engine.*) and the ASCII engine (ascii.*)
themes/                  the styles: terminal, paper, ink
brands/_template/        the brand kit for your own guidelines
schema/                  JSON Schema for content files
examples/                sample content and rendered previews
tests/                   fast tests (no browser needed)
```

## FAQ

<details>
<summary><b>Do I need Slack and Google?</b></summary>

No. The skill works with whatever you use (Teams, Outlook, Google Chat, Notion, Jira...) and can work from uploaded exports or a short interview.
</details>

<details>
<summary><b>Does anything get posted automatically?</b></summary>

Never. You get files and a caption; you decide what to share.
</details>

<details>
<summary><b>Can I use it in a chat app like Slack or Teams?</b></summary>

Claude can gather and write your recap there, but the video needs code execution. Use Claude on the web or desktop, or Claude Code, to render it.
</details>

<details>
<summary><b>Can I add music?</b></summary>

Videos are silent by default. Ask for music, or pass `--music afrobeats`, `afro-house` or `afro-lofi` for an original instrumental track composed in code, or `--music your-track.mp3` for a track you have the rights to share. With your own track, the video syncs to the beat:

- every scene cut lands on a bar line;
- big reveals land on beats;
- the Terminal style pulses in time;
- a `credits` scene starts where the track winds down.

`--no-sync` turns this off.
</details>

<details>
<summary><b>Can a team lead make a team recap?</b></summary>

Yes. Ask for a *team wrap*: the same scenes, with team totals and the team as the subject.
</details>

<details>
<summary><b>The renderer says Playwright or ffmpeg is missing.</b></summary>

Run `make check` to see what's available. Without ffmpeg use `--no-video`; without a browser use `--html-only`, which writes a `motion.html` that plays in any browser.
</details>

## Roadmap

- [ ] More role lenses with example content (support, design, data)
- [ ] Optional voice-over captions
- [ ] More styles from the community
- [ ] Localised copy (Portuguese, Spanish, French)

Ideas welcome in [issues](https://github.com/andelinha/year-in-work/issues/new/choose).

## Contributing

Contributions of every size are welcome: a new scene, a theme, a role lens, a data-source tip or a typo fix. Start with [CONTRIBUTING.md](CONTRIBUTING.md), and please follow the [Code of Conduct](CODE_OF_CONDUCT.md). Found a privacy problem? See [SECURITY.md](SECURITY.md).

## Contributors

- **Ricardo Mota** ([@andelinha](https://github.com/andelinha)): creator and maintainer
- **Claude** (Anthropic): AI pair programmer on design, engine, skill and docs

## License and credits

[MIT](LICENSE). Fonts: Instrument Serif and Instrument Sans, under the SIL Open Font License. Icons are drawn for this project and MIT-licensed with the code. If you use or adapt this project, see [CITATION.cff](CITATION.cff).

"Year in Work" is not affiliated with any streaming service's year-end recap.
