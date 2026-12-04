# Your brand kit

Copy this folder to `brands/<your-brand>/` (for example `brands/acme/`), drop your brand material into it, and ask Claude: *"Build my brand pack from brands/acme."* Claude reads everything here, fills in `theme.json`, renders a few test frames and shows them to you before making your video.

```
brands/acme/
  guidelines/   your brand guide: PDF, exported slides, screenshots, or links in links.md
  logo/         logo-light.svg (for dark backgrounds) and logo-dark.svg (for light backgrounds)
  fonts/        your brand fonts, only if their licence allows embedding
  icons/        your approved icon set, one file per icon, named like the list in icons/README.md
  imagery/      backgrounds, textures or covers you use, for inspiration
  theme.json    the theme Claude writes (or you edit by hand: see brands/README.md)
```

Everything is optional. With only a brand guide, Claude picks colours and type from it and uses the built-in icons and fonts. With nothing at all, the template renders in the Paper look.

`brands/*` is ignored by git, except this template, so your logos and fonts stay out of public forks.
