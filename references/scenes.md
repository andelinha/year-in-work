# Scenes

A content file looks like this:

```json
{
  "theme": "paper",
  "edition": "public",
  "person": {"name": "", "role": "", "company": "", "year": 2026},
  "scenes": [ { "type": "intro", ... }, ... ],
  "summary": { ... },
  "caption": "..."
}
```

`"edition": "internal"` adds an "Internal · do not share" label to every frame and the suffix `-internal` to every file. `edition_label` overrides the label text.

Videos are silent by default. `"music"` adds a soundtrack only when the person asks for one: `"afrobeats"`, `"afro-house"` or `"afro-lofi"` (original tracks composed for the video), or a path to a track the person may share. With a file, the renderer syncs to its beat:

- it finds the tempo and the downbeats (`scripts/beats.py`) and starts the track on a downbeat;
- it stretches every scene to whole bars, so cuts land on bar lines;
- in Terminal, title boxes, images and the robot start on a beat, banner numbers finish on one, confetti lands on a downbeat, and bars grow one per beat;
- if the content ends with a `credits` scene and the track has a quiet outro, spare bars are spread over the scenes so the credits start right where the music winds down.

`--no-sync` turns this off.

**`credits`** · `lines` (pairs of label and value, a blank label continues the line above), optional `title` and `end` (default "[Process completed]"). In Terminal it types like `cat CREDITS`, then logs out. The deck styles show it as a quiet statement. Credit the music the way its license asks (for Creative Commons tracks: title, artist and link).

## Pace

Every scene stays on screen until its last animation ends, plus reading time for the words on it (about 200 words a minute, counting that people read while things appear). `"pace"` sets the speed of the animations: `"relaxed"` (default), `"normal"` (quicker) or `"slow"`. `--pace` on the command line does the same. A scene's `"duration"` still overrides the result.

## Terminal theme (animated ASCII)

`"theme": "terminal"` swaps the whole look for an animated terminal where everything is text, with no filled shapes:

- Each scene opens with a section label (`[ 03 / 11 ] · // timeline`) and a typed shell command.
- Titles are boxed headers (`+====+` / `| TITLE |`) that draw, then type in. `*accent*` words still take the accent colour.
- Numbers are banners of `#` from a 5x7 pixel font, over a faint grid of dots. They decode out of noise.
- Bars are filled with characters: `[#####.....]` across (`#` for the top bar, `=` for the rest, dots for the scale), and `XXX` and `:::` columns up. The donut is a spinning ASCII torus.
- Boxes (fun facts, the persona badge, image frames, the window) are drawn with `+ - |` and carry labels on their edges. Chips and calls to action are `[ text ]`.
- Dithered character images animate in ASCII frames: an eye on the intro, a sunrise over water on the closing scene. Set `"art"` on `intro`, `bignumber` or `closing` to `eye`, `globe` or `horizon` to change or add one, and `"art_caption"` for the frame label.
- The persona reads as code (`persona = "The Explorer"`, a `//` comment, a `traits` array). Lessons are a checked, line-numbered list.
- The share card is a receipt printed in characters.

Extra fields: `cmd` on any scene sets the typed command (`"wc -l interviews.log"`, `"ls ~/certs/2026"`); without it the kicker becomes `./kicker_in_snake_case`. `status` on `bignumber` sets the loading line (default `counting...`). `timeline` items take an optional `detail` line (issuer, place).

**Motion with a job.** Every animation in Terminal does something:

- **Staging:** one thing happens at a time. A short boot check clears before `whoami` types.
- **Anticipation:** a `counting...` spinner runs before a number lands, and an empty grid of dots waits for the banner.
- **Follow-through:** bars overshoot a character and settle, then the top bar gets a `<-- top` callout.
- **Secondary action:**
  - the intro eye reads along as the title types, then blinks;
  - a small robot waves beside the persona;
  - confetti bursts out of the trophy.
- **Continuity:** the footer progress bar is a snake that eats one more dot per scene and the apple on the last one.
- **Exits:** they wipe from the bottom up like `clear`.
- **Timing:** reading time decides how long a scene stays.

**Easter eggs.** Each one can be turned off:

| Easter egg | Where | Switch |
|---|---|---|
| Boot check (`checking memories ... [ OK ]`) | `intro` | `"boot": false`, or your own lines in `"boot_lines": [["text", "[ OK ]"], ...]` |
| A typo that gets noticed and fixed | every fourth command | `"typo": false` on a scene, or `"typo": true` to force one |
| `sudo rm -rf 2026`, answered by "memories are read-only" | `closing` | `"joke": false` |
| A waving robot | `persona` | `"bot": false` |
| Confetti from the trophy | `win` | `"confetti": false` |
| `CASHIER: CLAUDE` and "no refunds on time well spent" | the receipt | `summary.cashier` (text, or `false`) and `summary.small_print` (text, or `false`) |
| A snake progress bar, and a Konami code hint on the last scene | footer | always on |

It has no logo or brand colours, so it suits a personal year in review. Icons, cursor clicks and floaters are not drawn; floaters become chips.

## How a scene looks

Scenes alternate between a **dark** and a **light** surface, like the divider slides of a good deck. Soft, blurred colour drifts slowly behind every scene, and light rises from the bottom with a fine halftone texture inside it. When the surface changes, the new one slides up from below like the next slide. Every scene opens with a small uppercase eyebrow pill (the `kicker`) and a serif headline. Data sits on white product-style cards: chart cards, ranked lists, progress lists and profile cards. A cursor visits a few scenes: it flips the fun-fact cards, bookmarks the persona and presses the closing button, then glides out of the way. The footer carries the logo or company name on the left, and the person's name, year and page number on the right.

Optional fields on every scene:

- `mode` · `"dark"` or `"light"`. By default `intro`, `closing` and the share card are dark and the rest alternate.
- `glow` · `"tall"`, `"low"` or `"none"`. The default depends on the type.
- `icon` · one of `chart`, `users`, `user-plus`, `trophy`, `target`, `sparkle`, `calendar`, `check`, `chat`, `briefcase`, `bulb`, `plant`, `cap`, `video`, `handshake`, `star`, `globe`. A brand pack can supply its own artwork for any of these names.
- `duration` · seconds.
- `floaters` · up to two small UI pills that pop out around the card (or the big number) and bob gently: `[{"text": "214 interviews", "icon": "chart"}, {"text": "9 countries", "icon": "globe", "style": "brand"}]`. The `intro` takes the first and last summary numbers by default; `bignumber` shows them only when you set them. Use them for supporting numbers, never for new claims.
- `watermark` · a giant outlined word drifting behind the scene. `intro` shows the year and `closing` the next year by default; set a string to change it or `false` to hide it.
- `persona` also takes `toast` (default "Saved"): the pill that pops up when the cursor bookmarks the card. `false` hides it.

In any title, `*words*` are set in italic, in the accent colour, and an underline draws itself in beneath them. Keep titles to 10 words or fewer and bodies to about 25 words. The renderer shrinks a headline, and then the whole scene, when copy doesn't fit, but short copy always looks better.

| Type | Fields | What it shows |
|---|---|---|
| `intro` | `kicker`, `title`, `subtitle`, `card_title`, `card_status` | Headline over a profile card: initials, name, role, company, year, and a row "Year in review · 12/12 months completed" |
| `statement` | `kicker`, `title`, `body` | A big serif line, like a divider slide |
| `bignumber` | `kicker`, `value`, `label`, `caption`, `icon` | One huge serif number that counts up, with an icon beside the label |
| `stats` | `kicker`, `title`, `stats[{value,label,icon}]` (up to 3), `source` | Three cards, offset left and right on a connector line, each with an icon badge |
| `bars` | `kicker`, `title`, `items[{label,value,display?,name?}]`, `highlight` ("max" or an index), `orientation` ("auto", "vertical", "horizontal"), `note`, `per`, `unit`, `insights[{label,text}]` | A chart card that plays the year back: a playhead sweeps left to right, each bar grows as it passes with its number on top, a running **Total** counts up in the corner, and the top bar gets a "Peak" badge. Under the chart, three plain-language chips read it out (Peak, Quietest, Average), computed from the numbers, or your own `insights`. Twelve one-letter labels are read as months. `per` words the average ("a month"). Horizontal (up to 6 bars) for comparing things |
| `facts` | `kicker`, `title`, `facts[{question,value,label,detail,icon}]` (2 or 4) | **Fun facts as a guessing game.** Each card shows a question on a brand-colour back ("Which day was interview day?"); the cursor clicks it and it flips to the answer: a big value, a label and a playful, true detail. Numbers count up after the flip. The share card reuses the first three |
| `donut` | `kicker`, `title`, `items[{label,value}]` (up to 6), `center{value,label}` | A card with a donut and a legend with percentages |
| `top` | `kicker`, `title`, `card_title`, `items[{name,detail}]` (up to 5) | A stacked card of ranked rows; number one is outlined |
| `timeline` | `kicker`, `title`, `card_title`, `items[{when,label}]` (up to 6) | A progress card: a rail fills and each moment gets a tick |
| `win` | `kicker`, `title`, `body`, `tag`, `icon` | An icon tile, a big serif headline and a tag pill |
| `persona` | `label`, `kicker`, `name`, `body`, `traits[]` (up to 4), `icon` | A stacked profile card for a playful "work persona". The cursor bookmarks it |
| `list` | `kicker`, `title`, `card_title`, `items[]` (up to 4) | A checklist card: "3/3 completed" |
| `quote` | `text`, `attribution` | A serif quote with the speaker's initials |
| `closing` | `kicker`, `title`, `body`, `cta` | A chevron on a connector line, a headline, and a button the cursor clicks |

`value` fields can include a prefix and suffix, such as `"214"`, `"40+"`, `"$1.2M"` or `"46%"`. The number part counts up.

## Summary (share card)

```json
"summary": {
  "kicker": "2026 wrapped up", "title": "My year in work",
  "stats": [{"value": "214", "label": "interviews"}, ...],
  "top": [{"name": "..."}, ...], "top_label": "Top of my year",
  "persona": "The Bridge Builder", "persona_label": "Work persona",
  "next": "Into 2027: ..."
}
```

The share card is one white dashboard card: profile header, three numbers, the top list, the persona, a **fun facts** strip (the first three facts from the `facts` scene, or `summary.facts`) and the "next" line. A `summary.chart` is still accepted and is drawn with its peak labelled, but fun facts read better to people who don't know your work.

## A good running order (45 to 60 seconds, personal)

intro → bignumber → bars → facts → donut → top → timeline or stats → win → persona → list → closing

With company mode: insert the company `stats` (and optional company `timeline`) before `closing`.

## Company mode (optional)

Only when the person asks for it. Add at most two scenes, after the personal highlights and before `closing`:

- `stats` titled like "My company this year": up to three public company facts with their dates and a `source` line.
- `timeline` of three or four company moments the person took part in or felt the effect of.

Keep the personal scenes as they are. The share card stays personal. For a **team wrap**, set the person block to the team (`"name": "The Fulfillment team"`), use team totals in every scene, and credit the team in `closing`.

## Personas

Base the persona on evidence, and make it kind and specific. Examples: The Bridge Builder (connects teams), The Closer (finishes things), The Talent Scout, The Systems Thinker, The Explorer (tries new tools first), The Steady Hand (calm in escalations), The Teacher (runs sessions, mentors). Give three traits that the findings support.

## Fun facts

These are what make people stop and compare. Every fact must be counted, never guessed, and the detail line must be arithmetic on real numbers. Good ones:

- **Time spent** on the main activity: the sum of event durations ("161 hours of interviews"), with a comparison worked out from it ("6 days and 17 hours of nonstop conversation" is 161 ÷ 24).
- **Favourite day** of the week and **favourite hour**: the most common weekday and start hour of those events ("Tuesday · 52 of my 214").
- **Longest streak**: the most working days in a row with at least one event.
- **Busiest single day**: the date with the most events.
- **Most-used word or emoji** in their own chat messages (Slack, Teams, Google Chat...) (count only the person's messages; skip names and anything internal in the public edition).
- **Reach**: countries, time zones or teams they worked with, counted from calendar attendees or the records they keep.

Write the question as a teaser the viewer can try to answer. Keep values short (a number with a unit, a day, a time, a word). Classify each fact like any other: a client's name or an internal figure never goes in the public edition.
