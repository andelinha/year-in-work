# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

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

[1.0.0]: https://github.com/andelinha/year-in-work/releases/tag/v1.0.0
