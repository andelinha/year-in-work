# Brand packs

A brand pack makes the video look like your company. It lives in `brands/<name>/` and is ignored by git on purpose: logos, icons and brand fonts are usually trademarks or licensed, so keep your pack in your own private copy.

**Start from `brands/_template/`.** Copy it to `brands/<your-brand>/`, drop your brand guide into `guidelines/` and your logo, fonts, icons and imagery into their folders, then ask Claude to build the pack. Claude follows `references/brand-pack.md` to fill in `theme.json` and shows you test frames first.

```
brands/acme/
  guidelines/             your brand guide (PDF, slides, screenshots) or links in links.md
  imagery/                backgrounds and covers, used as reference
  theme.json              filled in by Claude from your guide, or by hand
  logo/logo-light.svg     for dark scenes (a white or light logo)
  logo/logo-dark.svg      for light scenes
  icons/chart.png ...     optional: your approved icons, named like the built-in ones
  fonts/...               your brand fonts, if their licence allows
```

## theme.json

- `modes.dark` and `modes.light` · the two surfaces scenes alternate between. Each has:
  - `bg` · the surface colour. `ink` · headlines and text. `muted` · subtitles. `accent` · italic highlight words.
  - `pill_bg`, `pill_ink`, `pill_line` · the eyebrow pill. A filled pill reads best on dark, an outlined one on light.
  - `glow` · two colours, `[core, edge]`, for the light that rises from the bottom. `dots` · the halftone colour inside it, usually white at 15 to 55% opacity.
  - `line` · connector lines. `tile`, `tile_ink`, `tile_line` · the big icon tile. `stack` · two colours for the cards peeking out behind a card. `shadow` · card shadow strength.
- `card` · the white product cards, the same in both modes: `bg`, `ink`, `muted`, `line`, `chip`, `chip_ink`, `brand` (highlights, progress, the cursor), `brand_soft`, `bar` and `bar2` (chart bars), `mint` and `mint_ink` (tag pills).
- `chart` · colours for donut segments, brand colour first.
- `fonts.display` · the headline face: `files`, `tracking`, `line_height` and `scale`. A serif with a true italic works best. `fonts.body` · text font files. `fallback` is used when the main files are missing.
- `icons` · a folder of PNG or SVG icons, relative to the theme file. Each file is used as a mask and coloured by the scene, so single-colour artwork with a transparent background works best. Files are matched by name (`chart.png`, `users.png`, `trophy.png` and so on, listed in `references/scenes.md`); any name you don't supply uses the built-in line icon.
- `logo` · `{"light": "logo/logo-light.svg", "dark": "logo/logo-dark.svg"}`. With no logo, `wordmark` or the company name is set as text.
- `sequence` · force a surface for a scene type, such as `{"intro": "dark", "closing": "dark", "summary": "dark"}`. Other scenes alternate.

Render with `--theme acme`, set `"theme": "acme"` in the content file, or name it in `config/company.md`.

Check both surfaces with `--stills`: headlines must stay readable where the glow is brightest, and the footer must stay readable over it.
