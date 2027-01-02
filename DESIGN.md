---
name: Panama canopy
description: Static report and map pages for labelling BCI tree crowns and checking a species classifier.
colors:
  green: "#245743"
  green-deep: "#1b4333"
  ink: "#14201a"
  slate: "#46544b"
  line: "#c4cbc3"
  control-line: "#a8bdb0"
  paper: "#ffffff"
  pale: "#eaf1ec"
  surface: "#f3f6f3"
  focus: "#287752"
  status-reliable-bg: "#e8f5e9"
  status-reliable-ink: "#2e7d32"
  status-adequate-bg: "#e3f2fd"
  status-adequate-ink: "#1565c0"
  status-ranking-bg: "#ede7f6"
  status-ranking-ink: "#5e35b1"
  status-unmeasured-bg: "#fff3e0"
  status-unmeasured-ink: "#bf360c"
  status-hard-bg: "#ffebee"
  status-hard-ink: "#c62828"
  status-unreachable-bg: "#eceff1"
  status-unreachable-ink: "#455a64"
  status-out-of-scope-bg: "#f5f5f5"
  status-out-of-scope-ink: "#666666"
  warn-bg: "#fff8e1"
  warn-line: "#ffe082"
  caveat-bg: "#fbf3ec"
  caveat-line: "#e3c3a8"
  callout-ink: "#5d4037"
  rec-line: "#a5d6a7"
  rec-ink: "#1b5e20"
  workflow-label: "#7a4a12"
  workflow-label-soft: "#f6ecdc"
  workflow-label-line: "#9a6c2f"
  workflow-drop: "#96301f"
  workflow-drop-soft: "#f8e6e1"
  workflow-edge: "#6d7d73"
  grey-text: "#424242"
  grey-note: "#616161"
  grey-quiet: "#6d6d6d"
  grey-rule: "#e0e0e0"
typography:
  headline:
    fontFamily: "'Avenir Next', Avenir, system-ui, sans-serif"
    fontSize: "26px"
    fontWeight: 650
    lineHeight: 1.25
    letterSpacing: "-0.6px"
  title:
    fontSize: "1.15rem"
    fontWeight: 700
  body:
    fontFamily: "'Avenir Next', Avenir, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontSize: "0.82rem"
    fontWeight: 700
  mono:
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace"
    fontSize: "0.82rem"
rounded:
  xs: "3px"
  sm: "4px"
  radius: "6px"
spacing:
  xs: "6px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  gutter: "24px"
  section: "32px"
components:
  nav-link:
    textColor: "{colors.slate}"
    padding: "10px 12px"
    height: "48px"
  nav-link-current:
    backgroundColor: "{colors.pale}"
    textColor: "{colors.green}"
  button-primary:
    backgroundColor: "{colors.green}"
    textColor: "{colors.paper}"
    rounded: "{rounded.radius}"
    padding: "8px 14px"
    height: "44px"
  button-primary-hover:
    backgroundColor: "{colors.green-deep}"
  card:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.radius}"
    padding: "22px 24px"
  panel:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.radius}"
    padding: "4px 20px"
  tag:
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "2px 8px"
  warn:
    backgroundColor: "{colors.warn-bg}"
    textColor: "{colors.callout-ink}"
    rounded: "{rounded.radius}"
    padding: "12px 16px"
---

# Design System: Panama canopy

This file records the system as shipped on 2026-12-21, read from the CSS in `dashboard/*.py` and the built pages in `docs/`. It describes what is there. Where the build is inconsistent, the inconsistency is listed as a gap and not turned into a rule.

## Overview

No creative north star has been chosen by a person, so none is recorded here.

The site is a set of generated static pages: two dense report pages (model health, labelling queue), a landing page, an about page, a workflow diagram page, and map pages that load after sign-in. The look is plain and paper-like: white panels on a pale grey-green page, one dark green for links, the current tab and primary buttons, and hairline borders in place of shadows. Colour beyond green is spent on meaning: status tags, three kinds of callout, and the taxon colours on the maps.

The CSS is two layers. A vendored grey and blue base (`_BASE_CSS` in `dashboard/style.py`, kept byte-identical to its source) is extended by `_EXTRA_CSS`, and then the shared shell in `dashboard/site_navigation.py` lays ten custom properties and a green theme over both. The green layer is the current system. The grey and blue layer still shows through in places, listed under Colors.

**Key Characteristics:**
- Light scheme only. There is no dark mode.
- Flat. Report pages carry no shadows.
- One accent, used for links, the current tab, primary buttons and focus.
- Dense tables with small text, wrapped headings and right-aligned tabular numbers.
- Every page starts with the same shell: a green top band and the tab bar, plus a data date line on pages with dated data.

## Colors

A dark canopy green on white and pale green-grey, with tinted fills for status.

### Primary
- **Canopy green** (`green`): links, the current tab and its underline, primary buttons, panel summaries, the 4px band across the top of every page.
- **Deep canopy green** (`green-deep`): primary button hover.
- **Focus green** (`focus`): the focus outline, one step lighter than the link colour.

### Neutral
- **Ink** (`ink`): body text and headings. **Slate** (`slate`): secondary text, resting tab labels, the data date line.
- **Line** (`line`): panel, card and shell borders. **Control line** (`control-line`): borders of buttons, inputs and selects, a literal and not a custom property.
- **Paper** (`paper`): panels, cards and the shell. **Surface** (`surface`): the page background.
- **Pale** (`pale`): hover fill, current-tab fill, table header fill, the tinted first metric.
- **Greys from the vendored layer** (`grey-text`, `grey-note`, `grey-quiet`, `grey-rule`): notes, tallies, sort arrows and table rules on the report pages. Still literals.

### Status and callouts
- **Status tags** (`status-*-bg` with `status-*-ink`): seven pairs, one per species status on the model-health table: reliable, adequate, ranking, unmeasured, hard, unreachable, out of scope.
- **Callouts**: amber for warn (`warn-bg`, `warn-line`), tan for caveat (`caveat-bg`, `caveat-line`), both with `callout-ink` text, and green for a recommendation (`status-reliable-bg`, `rec-line`, `rec-ink`).
- **Workflow roles** (`workflow-*`): amber for label steps, red for dropped data, grey-green for edges, on the workflow diagram only.

### Taxon colours
Map colours for clade, order and family are computed, not listed, by `dashboard/taxon_colours.py` (Tree Colors, Tennekes and de Jonge 2014). Each clade owns a slice of the hue wheel and children split their parent's slice. Lightness and chroma are fixed per depth: clade 62 and 60, order 70 and 50, family 77 and 40, with family lightness stepped so thin slices stay distinct.

### Named Rules
**The Canopy Gap Rule.** Taxon hues skip 95 to 165 degrees, because those greens vanish against canopy imagery.

**The Stated Contrast Rule.** A contrast ratio written in a CSS comment must be the ratio the two colours have. `tests/test_assets.py` checks each one. Text colours in `style.py` were chosen against the 4.5:1 floor.

### Token coverage (gap)
Ten custom properties exist in the shared shell: `--ink`, `--navy` (an alias of green), `--green`, `--slate`, `--line`, `--paper`, `--pale`, `--surface`, `--focus`, `--radius`. The workflow page adds six. Everything else is a literal. Hex literals in the Python source, counted by pattern match on 2026-12-21 (the count includes token definitions, SVG and script colours): 290 in total, 120 distinct, against 261 `var()` uses.

| Module | Hex literals | Distinct | `var()` uses |
|--------|-------------:|---------:|-------------:|
| `embedding_atlas_assets.py` | 119 | 39 | 16 |
| `style.py` | 97 | 46 | 0 |
| `assets.py` | 18 | 6 | 0 |
| `site_navigation.py` | 13 | 11 | 34 |
| `tree_map_workflow_assets.py` | 12 | 12 | 57 |
| `crown_map_assets.py` | 10 | 4 | 107 |
| `signin_assets.py` | 9 | 8 | 12 |
| `build_crown_map.py`, `queue_why_panels.py` | 4 each | 4 each | 0 |
| `retired_pages.py` | 2 | 2 | 0 |
| `landing.py`, `panels.py` | 1 each | 1 each | 0 |
| `build_index.py`, `tree_map_assets.py` | 0 | 0 | 13, 22 |

Known drift, not rules:
- The vendored blue (`status-adequate-ink`) still colours sort arrows, the sortable heading focus outline, and the highlight on a panel reached by a link.
- The Similar photos page redefines `--ink`, `--navy` and `--line` to a navy set and uses its own blue focus colour, so it does not match the green pages.

## Typography

**Body Font:** Avenir Next (with Avenir, system-ui, sans-serif). No font file is loaded, so the face is Avenir Next on Apple devices and the system face elsewhere.
**Label/Mono Font:** ui-monospace (with SFMono-Regular, Menlo, monospace), for commands and photo keys.

**Character:** One sans family at every level. Hierarchy comes from weight and size, not from a second face.

### Hierarchy
- **Headline** (650, 26px, 1.25, -0.6px tracking; 23px at 640px and under): the page `h1`.
- **Title** (700, 1.15rem): the heading of a group of panels. A plain section heading is 600 at 1.05rem, and a sub-heading inside a panel is 700 at 0.95rem.
- **Panel title** (650, 20px): the two page lists on the landing page. A page name in a list is 650 at 16px.
- **Body** (400, 15px, 1.5): running text. Landing and workflow prose is capped between 52ch and 86ch.
- **Table** (400, 0.85rem; headers 600): report tables. Numbers are right-aligned with tabular figures. Species names are italic.
- **Label** (700, 0.82rem): status tags. Notes, tallies and counts share the size at weight 400.
- **Mono** (0.82rem): commands and keys.

The root size is 15px, and 17.5px at 640px and under, so rem-sized text grows on a phone.

### Gaps
- The scale is not tokenised. The source carries about 30 distinct font sizes in two units: px in the shell and map modules (12px and 13px are the most used), rem in `style.py`.
- Weights in use are 400, 600, 650 and 700, with no stated rule for 600 against 650.

## Layout

Each page opens with the shell: a full-width paper band with a 4px green top edge and the tab bar, plus the data date line where the page has dated data. Content follows in one centred column.

- **Widths:** report pages 1168px, the shell and page header 1600px, the workflow page 1080px.
- **Gutters:** 24px on desktop, 14px for content and 12px for the shell at 640px and under.
- **Rhythm:** 32px between sections, 14px between panels, 8px as the common gap inside rows of controls (6px, 12px and 16px also recur). Callouts use 12px by 16px padding.
- **Grids:** headline metrics and the landing page lists sit two across and drop to one column on a phone. The four landing photos stay in one row at every width. Contact sheets auto-fill columns of 96px minimum.
- **Wide tables** scroll sideways inside their own box, never in height. Headings wrap to two lines so the table fits.
- **Breakpoints:** 33 media queries across the modules. 640px is the shared phone breakpoint (seven queries in six modules). Others are local to one page: 480px, 540px, 760px, 900px, 1100px, 1200px and 1360px. Four queries target coarse pointers, three honour reduced motion, and four are print rules that drop the shell and unclip tables.

Gap: breakpoints and spacing values are literals repeated per module. There is no shared list.

## Elevation & Depth

Report, landing and about pages are flat. Depth comes from a paper panel on the surface colour with a 1px line border. The vendored base gives panels and metrics a faint shadow, and the shell removes it on the report pages. Shadows appear only on things that float over a map.

### Shadow Vocabulary
- **Map overlay** (`box-shadow: 0 4px 16px rgba(33,62,51,.22)`): the review box and map popups.
- **Map notice and tooltip** (`box-shadow: 0 2px 10px rgba(33,62,51,.18)` and `box-shadow: 0 2px 8px rgba(33,62,51,.22)`): the notice strip and hover tips on the crown map.

## Shapes

Gently rounded corners (6px, `--radius`) on panels, cards, buttons, inputs and callouts. Tags use 4px. Inline code and contact-sheet photos use 3px. Tabs are rounded on top only and sit on the shell's bottom rule. Borders are 1px lines. The heavy strokes are the 3px underline on the current tab and the 4px page-top band.

Gap: `--radius` is used 21 times, but literal radii of 3px, 4px, 5px, 6px, 7px, 8px and 10px also appear.

## Components

### Navigation
- **Style:** a row of text tabs in slate at 14px, each 48px tall (44px on a phone) with 10px by 12px padding and square corners, 8px above the line that closes the bar. Hover gives a pale fill and green text.
- **Current page:** pale fill, green text at weight 650, 3px green underline, marked with `aria-current`.
- **Order:** the home page, the three pages of the map (Tree map, Predictions, Quality), then the rest. From 1140px every page is in the row, with a thin line before the close-up photo pages and before About.
- **Narrow:** below 1140px the row keeps the home page and the three pages of the map. The others sit in groups under More. On a phone the home link reads Home.
- **On the map page:** the three links keep the place on the map, and a switch between Predictions and Quality does not load the map again.
- **Skip link:** first in the page, off-screen until focused.
- **Data stamp:** one slate line under the tabs stating the day the labels were merged. Shown on the landing, model-health and queue pages, not on pages whose data has no single date.

### Buttons
- **Primary:** green fill, paper text, weight 600, 6px radius, 8px by 14px padding, 44px minimum height. Hover goes to deep green.
- **Other buttons:** control-line border, pale fill on hover, green border when pressed (`aria-pressed`).

### Page lists (landing page)
- **Style:** two paper panels with a line border and 6px radius, one for the map and one for the close-up photos. Each has a 20px title and a slate 14px line that says who can open the pages.
- **Rows:** each row is one whole link to a page: green 16px name, ink 14px purpose, and a slate 14px figure at the right when the page has one. A 1px line separates rows. Hover gives a pale fill and underlines the name.
- **Photos:** four drone photos above the lists, cropped to 2:1, or square on a phone. The species under each is read from the photo page at build time, and the photo opens itself there.

### Panels
- **Style:** a `details` block on paper with a line border and 6px radius. The summary is the heading, in green at 0.95rem and weight 600. When open, a faint rule separates summary from body.
- **Linked to:** every panel has an id, and the one in the address gets a tinted summary.

### Metrics
- **Style:** a bordered paper box holding a short label, one large figure (2rem, 700, line height 1.1), a line saying what it measures, and a quiet line for the sample. The first metric is tinted pale. The CSV behind a figure is linked at the right of its label row.

### Tables
- **Header:** pale fill, ink text, weight 600, 8px by 10px padding. Cells 7px by 10px with a hairline rule under each row.
- **Sorting:** sortable headings show an arrow, take keyboard focus, act as buttons and set `aria-sort`. A heading with a dotted underline carries its definition in its title.
- **Filter bar:** a search field, selects and a count sit above the table, 12px apart, wrapping. **Phone:** at 480px and under, cell padding and text tighten so six short columns fit.

### Status tags
- **Style:** a small filled label, 4px radius, 2px by 8px padding, weight 700, never wrapping. Seven colour pairs, each with its meaning written once in a legend next to the table.

### Warn, caveat, recommendation and note
- **Warn:** amber box with a 1px border, 6px radius, 12px by 16px padding, 0.85rem text. Used on the model-health page.
- **Caveat and recommendation:** the same box in tan, placed under the headline metrics because it applies to all of them at once, and in green, holding the next action and the primary button on the queue page.
- **Note:** not a box. A quiet grey paragraph at 0.82rem under the thing it explains, four sentences at most. The most used aside on both report pages.

### Inputs and workflow nodes
- **Inputs:** 6px radius, 1px border, paper fill, 6px by 10px padding, 0.85rem text, 44px minimum height for search fields and selects. The sign-in email field is 16px text, full width, with a slate border.
- **Workflow nodes:** paper boxes with a 6px radius and 44px minimum height on a grid, linked to an inspector that sticks to the side on wide screens.

### Focus and touch
- **Focus:** a 3px focus-green outline, offset 3px, on every focusable element. Where there is no room it becomes 2px with a 1px offset or an inset outline.
- **Touch:** 44px minimum for buttons, selects and search fields, 48px for tabs. Links in running text get 7px of vertical padding for a 32px tap area, and 11px to 12px on a phone.
- **Gap:** some map and workflow controls are 30px to 36px on fine pointers and reach 44px only under a coarse-pointer query.

## Do's and Don'ts

### Do:
- **Do** take colour from the shell's custom properties (`--green`, `--ink`, `--slate`, `--line`, `--paper`, `--pale`, `--surface`, `--focus`) in new CSS, and `--radius` for panels, cards, buttons, inputs and callouts.
- **Do** keep controls at 44px or taller and tabs at 48px.
- **Do** keep the visible 3px focus outline in `--focus`.
- **Do** state the contrast ratio in a comment when choosing a text colour, and add it to the checked list in `tests/test_assets.py`.
- **Do** add overrides after the vendored base. It stays byte-identical to its source.
- **Do** put the meaning of a status in the legend once, not in each row.

### Don't:
- **Don't** edit `_BASE_CSS` in `dashboard/style.py`.
- **Don't** put shadows on report, landing or about pages. Shadows are for map overlays.
- **Don't** cap a table's height. A height cap hid rows with no cue. Scroll sideways only.
- **Don't** use taxon hues between 95 and 165 degrees on a map.
- **Don't** assume a dark scheme. None exists.

## Known gaps

- No dark mode. No `prefers-color-scheme` rule exists in any stylesheet.
- Tokens are incomplete: ten shared custom properties against 290 hex literals. No tokens for type, spacing, status colours or breakpoints. Two colour themes ship: green on most pages, navy on the Similar photos page. No web font is loaded, so the typeface depends on the reader's device.
- No browser tests and no automated accessibility tests. Checks are string tests on the built HTML.
- No north star, mood or brand language has been confirmed by a person.
