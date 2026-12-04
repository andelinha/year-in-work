# Styles: ask, then build

The skill doesn't have a house style. The person picks one, and the same content file renders in any style. Ask once, at the start, before you gather anything. That way the question is answered while you work, and the only thing it changes is the `--theme` you render with.

## The styles

| Option | `--theme` | Look | Suggest it for |
|---|---|---|---|
| Terminal | `terminal` | Animated ASCII. Everything is text: boxed headers that type in, `#` banner numbers, bars filled with `# = : X` and dots, boxes drawn with `+ - \|`, dithered character images, a receipt as the share card | Personal or brand-free recaps, technical audiences, standing out in a feed |
| Paper | `paper` | Calm product deck: serif headlines, espresso and paper surfaces, terracotta glow, white cards with growing charts, a cursor that clicks | Warm, editorial recaps |
| Ink | `ink` | The same deck in navy and porcelain with a cobalt glow | Cooler, corporate recaps |
| Your brand | `brands/<name>` or the theme in `config/company.md` | The deck in their own brand: guide, logo, fonts, icons | Company and team recaps |

Run `ls themes brands` to see what is installed. A theme with `"engine": "ascii"` is an ASCII style, and any other theme is a deck style. List every installed style, including community ones, using the `description` field in its JSON.

## How to ask

- **Skip the question** when the person already named a style or look ("in terminal", "ASCII", "our brand", "dark and minimal"). Map what they said to a style and say which one you picked.
- Otherwise ask **one** question. Use `AskUserQuestion` when it's available, with the header "Style" and one option per style, each with a one-line description. Include a small preview where the tool supports previews:
  - **Terminal:**
    ```
    +==========================+
    | 212 CONVERSATIONS        |
    +==========================+
    [##########........] 62
    ```
  - **Paper / Ink:** "Serif headline, white card, a bar chart that grows."
  - **Your brand:** "Your logo, colours and fonts on the deck."
- Put the best fit first and mark it "(Recommended)":
  - the company theme from `config/company.md` when one is set,
  - Terminal for a personal, brand-free recap,
  - otherwise Paper.
- Without `AskUserQuestion`, ask in one line: *"Which style: terminal (animated ASCII), paper, ink or your brand?"*
- **Nobody there to answer** (a scheduled run, or the question went unanswered): use the recommended style, say so in the first line of your reply, and carry on. The person can ask for another style afterwards.

## After they answer

- **Your brand** with no brand pack yet: build one first with `references/brand-pack.md`, and show two or three test stills before rendering. If they have no brand material, offer `brands/_template/` and carry on with Paper.
- Render with `--theme <name>`, or set `"theme"` in the content file.
- **Changing the style later** needs only a new render. The content, the filter table and the caption stay the same.
- In Terminal, give each scene a `cmd` (the command typed at the top) that fits it. Other styles ignore `cmd`.
