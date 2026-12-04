# Contributing to Year in Work

Thanks for helping make year-end recaps better for everyone. New scenes, styles, role lenses, data sources and fixes are all welcome.

## Ground rules

- **Never commit real personal or company data.** Examples, screenshots and tests use made-up people and companies (Sam Rivera at Northwind is the house example).
- **Keep it readable on a phone.** Every scene must still read clearly when the video plays at 390 px wide.
- **Keep frames deterministic.** Everything on screen is a pure function of `(scene, time)` in `engine/engine.js`; no `Date.now()`, no random numbers without a seed.
- **No network at render time.** Fonts, icons and images are embedded, so a render works offline and `motion.html` works anywhere.
- **Stay tool-agnostic.** The skill must work with whatever stack someone has (Slack or Teams, Gmail or Outlook, Drive or OneDrive...). Describe data sources by category, not by product.

## Set up

```bash
git clone https://github.com/andelinha/year-in-work.git
cd year-in-work
make install        # Python packages and Chromium; ffmpeg is needed for video (brew/apt install ffmpeg)
make check          # what this machine can render
make stills         # one still per scene in out/stills/
make test lint      # pytest and ruff
```

`make help` lists every task. `make stills THEME=ink FORMAT=story` renders another theme or format.

## Where things live

| Path | What it is |
|---|---|
| `SKILL.md`, `references/` | The Claude skill: workflow, data sources, sharing tiers, scenes, writing rules |
| `scripts/render.py` | Builds the HTML from a content file and records video, carousel and share card |
| `scripts/count_events.py` | Counts calendar exports (.ics, CSV) for charts and fun facts |
| `scripts/music.py` | Optional background music, composed in code |
| `engine/engine.css`, `engine/engine.js` | Layout and animation of every scene |
| `themes/`, `brands/_template/` | Built-in styles (terminal, paper, ink) and the brand-kit template |
| `schema/content.schema.json` | JSON Schema for content files |
| `tests/` | Fast tests that need no browser |

## Adding a scene type

1. Add its markup in `scene_body()` in `scripts/render.py` and its styles in `engine/engine.css`. Use `--u` units so it scales to every format.
2. Animate with the existing `data-a` kinds (`up`, `deal`, `pop`, `grow`, `count`, `flip`...) before adding a new one in `engine/engine.js`.
3. Add it to `references/scenes.md`, `schema/content.schema.json` and, if it fits, `examples/sample.json`.
4. Attach before and after stills in feed, story and square formats to your pull request.

## Adding a style

Styles live in `themes/` as JSON, and Claude offers every installed style when it asks which one a person wants, so a new style needs no code changes.

- **A deck style:** copy `themes/paper.json`, change the colours and fonts, and check both surfaces with `make stills THEME=yourstyle`. Headlines must stay readable where the glow is brightest.
- **An ASCII style:** copy `themes/terminal.json` (it sets `"engine": "ascii"`) and change the colours or the monospace font.
- Fonts must be under a licence that allows embedding, such as the SIL Open Font License.
- Give it a one-line `description` (Claude reads it when offering styles) and add a row to `references/styles.md`. A test checks that every theme is listed there.

## Pull requests

- Keep them focused: one feature or fix per pull request.
- `ruff check .` and `pytest` must pass; CI also renders sample stills you can download from the run.
- Write commit messages in the imperative ("Add timeline scene"), with a short body if the why isn't obvious.
- AI pair programming is welcome. If an assistant helped, credit it with a `Co-authored-by:` trailer, as the maintainers do with Claude.

By contributing, you agree that your contributions are licensed under the MIT License.
