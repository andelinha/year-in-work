# Building a brand pack from a brand guide

Use this when the person has brand material: files in `brands/<name>/` (usually copied from `brands/_template/`), an upload, a link, or a connected drive folder.

1. **Gather.** Read everything in `guidelines/` (and `links.md`), plus `imagery/`. For slides, look at the cover, divider, stats and chart slides. Note the background colours (one dark, one light), the primary brand colour, accents, the headline and text fonts, the eyebrow-label and button styles, any background treatment (gradient, glow, texture), and the icon style.
2. **Map it to `theme.json`** (fields in `brands/README.md`):
   - `modes.dark.bg` and `modes.light.bg` from the brand's dark and light backgrounds. If there is only one, derive the other (a deep tint of the primary, or a very pale tint).
   - `card.brand` is the primary colour; `brand_soft` a 10% tint of it; `chart` starts with it.
   - `glow` from the brand's gradient or two neighbouring brand colours; `accent` is a light, readable tint for dark scenes and the primary for light scenes.
   - Fonts from `fonts/` if present and licensed; otherwise keep the fallbacks and say which brand font to add.
   - Logos from `logo/`; icons from `icons/` (rename files to the icon names in `icons/README.md`).
3. **Check.** Render `--stills` with the sample content and the new theme. Compare against the guide: background colours, type, eyebrow pill, buttons. Headlines must stay readable where the glow is brightest; footer text must stay readable over it.
4. **Show the person** two or three stills next to their guide and ask for changes before rendering a full video.
5. Never redraw, recolour or distort a logo. Don't use fonts or icons the person hasn't provided or that the licence doesn't allow.
