---
name: social-cards
description: Make static image cards for a social post (LinkedIn feed, LinkedIn carousel, Instagram story) that announce project milestones, adoption, or a release — a big stat, a small chart, short lines between rules, in a quiet editorial style. Rendered from one HTML page to one PNG per slide plus a PDF carousel. Use when the user wants images, slides, cards, or a carousel for a post about their project, not a video and not the post text.
---

# Social cards for a project milestone

Each card is a `<section class="slide">` in one HTML page. `scripts/render.py` takes a screenshot of each section and also writes all of them into one PDF. The starting page is `reference/template.html`. It has the three card patterns below.

## Hard rules

- **Make only the images.** Do not write the post text unless the user asks for it.
- **Every number comes from a source.** Take it from the user's data file, a query result, release notes, or the code of the repo you name. If a number the user gives is not supported by the data, use the number the data shows and tell the user why.
- **Show, do not sell.** Short, plain lines. No hype words, no emoji on the cards.
- **One idea per card.** A card has a header, one hero item, and at most three short lines or two stats.
- **Ask for the size if it is not clear.** Use the sizes below. Do not guess the platform.

## Sizes

| Target | `--size` |
|---|---|
| LinkedIn feed post or PDF carousel | `1080x1080` (default) |
| LinkedIn portrait post | `1080x1350` |
| Instagram or LinkedIn story | `1080x1920` |

Set the size only with `--size`. The page reads it from `--w` and `--h`. Font sizes in the template fit 1080×1080. For a taller size, make the hero text larger and add space. Do not change the structure.

## Style

- Background `#f0efea`, ink `#18191a`, muted `#6b6e70`, one accent `#c2410c` for chart markers only.
- IBM Plex Sans for text, IBM Plex Mono for the header, chart labels, repo names, and the footer.
- Header: project icon (SVG or PNG next to the HTML) and the project name in mono.
- 2px ink rules between sections. No boxes, no shadows, no gradients.
- Footer: source or repo URL on the left, `n/N` on the right, in muted mono.

If the user has an earlier card or a brand, copy its colors and fonts instead.

## Card patterns (in the template)

1. **Stat + chart.** Hero number with a unit (`8M downloads`), a two-line lead, a cumulative line chart with two marked points, then two stats below a rule. The chart reads `DATA` (a JSON array of `[iso_date, value]` rows passed with `--data`) and adds the values.
2. **Who uses it.** A heading, then per user: the name as a hero word, the repo in mono, one line on how they use it. Check the use in the repo code first (for example `gh search code <project> --repo <owner/repo>`).
3. **Release.** Version as hero with "is out." on the same line, then three lines between rules, each one change from the release notes.

Delete the patterns you do not need. Copy a pattern to add a card. Update the `n/N` footers.

## Steps

1. Collect the facts and check each one (see Hard rules).
2. Copy `reference/template.html` and the project icon into a working folder. Edit the text. For the chart, export the data to JSON:
   `[["2024-02-11", 3768], ["2024-02-18", 512], ...]`
   Set `CHART` at the top of the script: the marked value, its label, the last-point label, and the year ticks. Compute the labels from the data. If there is no data, delete the `<svg id="chart">` element, or the card has an empty gap.
3. Render:
   ```bash
   uv run -p 3.13 --with playwright <skill_dir>/scripts/render.py slides.html --size 1080x1080 --data data.json --prefix linkedin
   ```
   Output: `linkedin-1.png`, `linkedin-2.png`, ... and `linkedin-carousel.pdf`, next to the HTML (or in `--out`).
4. Open each PNG and look at it. Check that no text overlaps the footer, nothing is cut off, and chart labels do not collide. If text overflows, make the fonts smaller or cut lines, then render again.
5. Send the PNGs and the PDF to the user.

## Gotchas

- Use Python 3.13 (`-p 3.13`). On a free-threaded Python 3.14 build, Playwright's greenlet crashes with a segmentation fault and no traceback.
- The fonts load from Google Fonts, so rendering needs network access.
- If Chromium is missing, run `uv run -p 3.13 --with playwright playwright install chromium` once.
