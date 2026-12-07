# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [1.1.0] - 2026-12-04

### Added
- **Terminal theme**: an animated ASCII look with its own engine (`engine/ascii.js`, `engine/ascii.css`, `scripts/ascii_scenes.py`) where everything is text. Boxed headers, `#` banner numbers from a 5x7 pixel font, bars filled with characters, boxes and frames drawn with `+ - |`, dithered character images (eye, globe, sunrise), a drifting character field and a receipt printed in characters. JetBrains Mono included (OFL).
- `pace` in content files and `--pace` on the command line (`relaxed`, `normal`, `slow`).

### Added
- **Beat sync.** With your own music file, cuts land on bar lines and reveals land on beats, and a new `credits` scene starts where the track winds down (`scripts/beats.py`, `--no-sync`).

### Added (Terminal)
- Motion with a job, plus easter eggs:
  - a boot check, typos that get fixed and a counting spinner;
  - bars that overshoot and settle, with a `<-- top` callout;
  - an eye that reads along with the title, a waving persona robot and confetti from the trophy;
  - a `sudo rm -rf` joke on the closing, receipt small print, a snake progress bar and a Konami hint;
  - exits that wipe like `clear`.
  Each can be turned off in the content file.

### Changed
- **Style-agnostic.** The skill asks which style the person wants before it builds (terminal, paper, ink or their brand, plus any style installed in `themes/`), with the best fit first and a default when nobody answers. New `references/styles.md`; the README, banner, preview and scene gallery now show every style.
- Scenes now last until their last animation ends plus reading time for the words on them, instead of a fixed length. The default pace is slower, so text stays readable; headline words, exits and transitions are gentler.

## [1.0.0] - 2026-12-04

### Added
- Claude skill that builds a personal year-in-review from the person's own tools, whatever their stack (Slack or Teams or Google Chat, Gmail or Outlook, Google or Microsoft calendars, Drive, OneDrive, SharePoint, Notion, Confluence, trackers, CRMs and more), suggests connectors for missing sources, and accepts uploaded exports.
- Two editions per run (public for LinkedIn, internal for colleagues) with public, internal and private sharing tiers.
- Renderer for an animated video (4:5, 9:16, 1:1), a LinkedIn carousel PDF that ends on the share card, a share card and a cover. Self-contained `motion.html` that plays in any browser.
- Scenes: intro, statement, big number, stats, bars (year playback), fun facts (flip cards), donut, top 5, timeline, win, persona, list, quote, closing, plus the share card.
- Paper and Ink themes, and a brand-kit template (`brands/_template/`) for adding your own brand guide, logo, fonts, icons and imagery.
- `scripts/count_events.py` for counting `.ics` and CSV calendar exports.
- Optional, original background music composed in code (off by default).
- JSON Schema for content files, tests, CI that renders sample stills, and issue and pull request templates.

[1.1.0]: https://github.com/andelinha/year-in-work/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/andelinha/year-in-work/releases/tag/v1.0.0
