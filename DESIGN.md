---
name: Black-Bar
description: Local-first redaction review that reads like a contract blackline.
colors:
  redline: "#b3142c"
  redline-soft: "#fbeef0"
  insert: "#1f4fbf"
  insert-soft: "#edf2fc"
  ink: "#141518"
  ink-2: "#393b41"
  muted: "#5f6269"
  faint: "#6b6e75"
  declined: "#c2c5ca"
  shell: "#141518"
  shell-2: "#23252a"
  shell-text: "#f3f3f0"
  shell-muted: "#a6a9b0"
  redline-on-ink: "#ff8a98"
  redline-on-ink-soft: "#ffb3bd"
  ground: "#e5e7ea"
  panel: "#ffffff"
  panel-2: "#f5f6f7"
  panel-3: "#edeef0"
  rule: "#dfe1e4"
  rule-strong: "#c9ccd1"
  ok: "#1b6644"
  ok-soft: "#e7f2ec"
  danger: "#a3261b"
  danger-soft: "#fbece9"
typography:
  display:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', 'Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans KR', system-ui, sans-serif"
    fontSize: "clamp(26px, 3.2vw, 34px)"
    fontWeight: 650
    lineHeight: 1.15
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', 'Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans KR', system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 650
    lineHeight: 1.3
    letterSpacing: "-0.015em"
  title:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', 'Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans KR', system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 650
    lineHeight: 1.45
    letterSpacing: "-0.01em"
  body:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', 'Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans KR', system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.45
    fontFeature: "'tnum' 1"
  body-dense:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', 'Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans KR', system-ui, sans-serif"
    fontSize: "13px"
    fontWeight: 500
    lineHeight: 1.45
    fontFeature: "'tnum' 1"
  label:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', 'Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans KR', system-ui, sans-serif"
    fontSize: "12.5px"
    fontWeight: 500
    lineHeight: 1.45
    fontFeature: "'tnum' 1"
  group-label:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', 'Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans KR', system-ui, sans-serif"
    fontSize: "11.5px"
    fontWeight: 600
    lineHeight: 1.45
    letterSpacing: "0.05em"
  code:
    fontFamily: "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
    fontSize: "0.92em"
rounded:
  sm: "4px"
  md: "6px"
  lg: "10px"
  pill: "99px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "24px"
components:
  button:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    typography: "{typography.body-dense}"
    rounded: "{rounded.md}"
    padding: "6px 12px"
    height: "32px"
  button-hover:
    backgroundColor: "{colors.panel-2}"
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.panel}"
    rounded: "{rounded.md}"
    padding: "6px 12px"
    height: "32px"
  button-on-ink:
    backgroundColor: "{colors.shell}"
    textColor: "{colors.shell-text}"
    rounded: "{rounded.md}"
    padding: "6px 12px"
    height: "32px"
  button-on-ink-primary:
    backgroundColor: "{colors.shell-text}"
    textColor: "{colors.shell}"
    rounded: "{rounded.md}"
  button-icon:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.muted}"
    rounded: "{rounded.sm}"
    size: "28px"
  button-danger:
    backgroundColor: "{colors.danger}"
    textColor: "{colors.panel}"
    rounded: "{rounded.md}"
  export-bar:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.panel}"
    typography: "{typography.title}"
    rounded: "{rounded.md}"
    height: "44px"
    width: "100%"
  input:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    typography: "{typography.body-dense}"
    rounded: "{rounded.md}"
    padding: "6px 9px"
  top-bar:
    backgroundColor: "{colors.shell}"
    textColor: "{colors.shell-text}"
    typography: "{typography.title}"
    padding: "8px 16px 8px 20px"
    height: "52px"
  flow-stepper:
    backgroundColor: "{colors.shell-2}"
    textColor: "{colors.shell-muted}"
    typography: "{typography.label}"
    rounded: "8px"
    padding: "3px"
  segmented:
    backgroundColor: "{colors.panel-3}"
    textColor: "{colors.muted}"
    typography: "{typography.label}"
    rounded: "8px"
    padding: "2px"
  segmented-selected:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "4px 11px"
  finding-row:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    typography: "{typography.body-dense}"
    padding: "9px 8px 9px 13px"
  finding-row-selected:
    backgroundColor: "{colors.insert-soft}"
  change-bar:
    backgroundColor: "{colors.redline}"
    rounded: "2px"
    width: "3px"
  change-bar-accepted:
    backgroundColor: "{colors.ink}"
  chip:
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    padding: "3px 9px"
  chip-ok:
    backgroundColor: "{colors.ok-soft}"
    textColor: "{colors.ok}"
---

# Design System: Black-Bar

## Overview

**Creative North Star: "The Blackline"**

The review app reads like a contract comparison. Every detected finding is a marked change awaiting a decision: it carries a redline crimson change bar in the rail and in the page margin, and the span itself sits under a crimson wash with an underline. Accepting a change strikes it to solid ink; rejecting it leaves the text in place and quiets it to grey. The reviewer's job is to clear the crimson, and the whole screen is built so that what is left to decide is the loudest thing on it.

The shell is a literal black bar: an ink-black top band holds the mark, the file name, the Detect · Review · Export stepper and the global actions. Below it, bond-paper white rails sit on a cool stone ground that frames the document page. Density is that of a working tool, not a brochure: 13px controls, 12.5px metadata, tabular figures everywhere, hairline rules instead of cards, and one stroke icon set. Depth is quiet and soft; color carries meaning, not decoration.

The world refuses the grey three-pane SaaS card list with a blue brand accent. Blue exists here only as the blackline's insertion color.

**Key Characteristics:**
- Three review states drawn from blackline markup: open (crimson), accepted (struck to ink), rejected (kept, grey).
- An ink-black top bar as the product shell.
- White panels on a cool stone ground, divided by 1px hairlines.
- System UI faces with Korean fallbacks and tabular figures.
- Gentle 6px corners, pill chips, one 16px stroke icon set.

## Colors

A near-monochrome ink-and-paper palette with two markup colors: redline crimson for what is undecided and insertion blue for what is selected or inserted.

### Primary
- **Redline Crimson** (`redline`): the open-change color. Change bars in the findings rail and the page margin, the pending segment of the review meter, the underline and wash on proposed boxes on the page, the "needs review" sensitivity and weak-confidence labels, and the warning mark on the export checklist. Its washes (`redline-soft`, plus 11% and 19% alpha washes in CSS) tint proposed spans and the reject hover.
- **Solid Ink** (`ink`): text, primary buttons, the Export bar, and the accepted state. An accepted finding's change bar, its meter segment, its checklist mark and its box on the page all turn to this ink.

### Secondary
- **Insertion Blue** (`insert`): selection, focus and insertions. Focus outlines, the selected margin bar, the selected row tint (`insert-soft`), resize handles, drawing boxes, the dropzone hover, the replacement arrow, and the underline under an inserted alias or pseudonym on the page.

### Tertiary
- **Outcome Green** (`ok`, `ok-soft`): verified results only (the verified-export banner, the search-match count, the environment-ready dot).
- **Refusal Red** (`danger`, `danger-soft`): errors, refusals and the destructive legend confirm. A brick red kept distinct from redline crimson.

### Neutral
- **Shell Ink** (`shell`, `shell-2`, `shell-text`, `shell-muted`): the top bar, its stepper well, its text and its secondary text.
- **Cool Stone** (`ground`): the field behind the document page and around panes.
- **Bond Paper** (`panel`), **Paper Tints** (`panel-2`, `panel-3`): rails and toolbars; hover rows, group headers and wells; segmented and meter tracks.
- **Hairlines** (`rule`, `rule-strong`): dividers between rows and sections; control borders.
- **Ink Grades** (`ink-2`, `muted`, `faint`): secondary text, metadata, placeholders.
- **Declined Grey** (`declined`): the rejected state: hollow change bar, rejected meter segment and legend swatch.

### Named Rules
**The Three States Rule.** Review state is shown only by crimson (open), ink (accepted) and declined grey (rejected). No other hue, and never green, signals review state.

**The Insertion Rule.** Blue marks selection, focus and inserted substitutes. It is never a brand accent, a fill for a primary action, or a decorative highlight.

**The Two Reds Rule.** Redline crimson means undecided; refusal red means something failed or is destructive. Do not swap them.

## Typography

**UI Font:** the platform system face (SF Pro Text / Segoe UI) with Korean fallbacks (Apple SD Gothic Neo, Malgun Gothic, Noto Sans KR)
**Code Font:** ui-monospace (SF Mono, Menlo, Consolas)

**Character:** One native face at working sizes, made firm with 600 to 650 weights and slight negative tracking on titles. Tabular figures are on for the whole app so counts, pages and percentages line up.

### Hierarchy
- **Display** (650, 26 to 34px fluid, 1.15): the upload screen's single heading.
- **Headline** (650, 18px): dialog and overlay headings (scan progress). The dropzone title is the same step at 19px / 600.
- **Title** (650, 15px, -0.01em): brand wordmark, change summary, export pane heading.
- **Body** (400, 14px, 1.45): base text; the upload tagline runs at 15.5px / 1.55.
- **Body dense** (500, 13px): buttons, inputs, notices, finding text (13.5px).
- **Label** (500, 12.5px): metadata, segmented controls, stepper, checklists, readiness rows; 12px for the smallest meta.
- **Group label** (600, 11.5px, 0.05em, uppercase): sticky category headers in the findings rail only, always paired with a count and a disclosure caret.

### Named Rules
**The Tabular Rule.** `font-variant-numeric: tabular-nums` is set on the root; never turn it off for counts, pages, zoom or percentages.

**The Native Face Rule.** No webfonts. The system stack, including its Korean fallbacks, is the identity.

## Layout

A fixed-height app shell: the 52px top bar, optional notice and warning strips, then a three-column workspace (findings rail 320px, viewer flexible, export pane clamp(296px, 24%, 360px)). Each column scrolls on its own; the shell does not.

Spacing runs on a 4px base with 8, 12, 16 and 24px as the working steps. Section padding inside rails is 14px by 16 to 18px; rows pad 9px vertically. The document viewer centers pages on the stone ground with 24px top padding and 16px between pages.

Responsive: below 1240px the stepper collapses to marks only and page counts hide. Between 761px and 1100px the workspace becomes two columns with the export pane spanning underneath. At 760px and below everything stacks (rail 44dvh, viewer 70dvh, export below), the stepper hides, top-bar actions wrap to a full-width second row, and the upload steps go single-column. Reduced motion removes all animation and transitions.

## Elevation & Depth

Mostly flat. Structure comes from hairline rules and the ground/paper contrast, not from lifted cards. Shadows are soft, ink-tinted and reserved for three things: the document page sitting on the stone ground, floating layers (environment popover, scan card, preview dialog), and the checked segment of a segmented control.

### Shadow Vocabulary
- **Small** (`0 1px 2px rgba(20,21,24,0.06), 0 1px 4px rgba(20,21,24,0.04)`): checked segment, dropzone, primary button hover.
- **Medium** (`0 2px 6px rgba(20,21,24,0.08), 0 10px 28px rgba(20,21,24,0.08)`): popovers, scan card, expanded preview.
- **Page** (`0 1px 2px rgba(20,21,24,0.1), 0 6px 22px rgba(20,21,24,0.09)`): document pages in the viewer and preview.

### Named Rules
**The Hairline Rule.** Rails, rows and sections are separated by 1px rules, not by cards with shadows. A container earns a shadow only when it floats above the workspace or is the document page itself.

## Shapes

Gently rounded and consistent: 6px for buttons, inputs, notices and panels inside panes; 4px for mini and icon buttons; 10px for floating cards, popovers and the dropzone; 8px for the stepper and segmented wells; pill (99px) for chips and meters. Change bars are 3px wide with 2px ends. Redaction boxes on the page are nearly square (1px) and alias covers are square. Icons sit on a 16px grid with a 1.6 stroke, round caps and joins.

## Components

### Buttons
- **Shape:** gently curved (6px), 32px minimum height, 6px by 12px padding, 13px / 500.
- **Default:** bond paper with a strong hairline border; hover darkens the border to ink-2 and tints to panel-2; press nudges down 1px.
- **Primary:** solid ink with white text; hover goes to pure black with a small shadow. Disabled primary becomes a panel-3 bar with a dashed rule-strong border and an ink-2 label, so it never reads as the enabled ink bar.
- **On ink:** transparent with a translucent white hairline inside the top bar; the on-ink primary inverts to off-white with ink text; the ghost variant drops the border.
- **Icon:** 28px square, transparent, muted icon, panel-3 tint on hover.
- **Danger / danger ghost:** refusal red fill, or red text on paper with a danger hairline.
- **Focus:** a 2px insertion-blue outline offset 2px (lighter blue on the top bar).

### Chips
- **Style:** pill, 12px / 500, 3px by 9px. The ok chip uses outcome green on its soft tint; environment chips on the top bar are outlined in the shell hairline.

### Inputs / Fields
- **Style:** bond paper, strong hairline, 6px corners, 13px text; search fields carry a leading 16px stroke icon.
- **Focus:** border turns insertion blue with a 3px 30% blue ring; the caret is blue.

### Navigation
- **Top bar:** ink shell, 52px, mark plus wordmark, a hairline-separated file name, the workflow stepper in a shell-2 well, then actions. The active step gets a translucent white fill and a crimson-pink marker with its n/N count; done steps fill their marker with off-white.

### Findings rail (signature)
- **Change summary:** title with percent reviewed, a 6px segmented meter (ink accepted, grey rejected, crimson open) and a legend with square swatches.
- **Category groups:** sticky panel-2 headers in the group label style with a count and rotating caret.
- **Finding row:** a three-column grid of change bar, text with metadata, and actions. Open rows carry a crimson bar; accepted rows turn the bar to ink and strike the text with a solid 0.24em ink line through the x-height (skip-ink off), names still legible; rejected rows hollow the bar and grey the text. Selection tints the row insertion-soft and fills the accept button with ink. Actions sit at 70% opacity until hover, focus or selection.

### Page overlay (signature)
- **Proposed span:** crimson wash with a 2px crimson underline; high sensitivity uses the stronger wash; review-sensitivity uses a dashed crimson underline.
- **Accepted span:** a solid ink box that wipes in left to right (260ms).
- **Label / Replace styles:** an opaque white cover with the full substitute text and a blue insertion underline.
- **Margin change bar:** a 3px bar 16px left of the page edge for every finding; ink when accepted, widening to 5px insertion blue when selected.

### Export pane
- **Checklist:** rows divided by hairlines with 18px circular marks: ink-filled when done, crimson-outlined when open changes remain, hollow when to do.
- **Export bar:** one full-width solid ink button, 44px, 14.5px / 600. Nothing else in the pane competes with it.

### Scan progress
- A 10px-cornered card over a translucent stone veil; the loader is three blackline strikes (two ink, one crimson) filling in turn, above a 4px ink progress meter.

## Do's and Don'ts

### Do:
- **Do** show review state only with crimson (open), ink (accepted) and declined grey (rejected), in the rail, the meter, the margin and on the page at once.
- **Do** keep insertion blue for focus, selection and inserted substitutes.
- **Do** separate rows and sections with 1px hairlines (`rule`) and keep shadows for floating layers and the document page.
- **Do** use the system UI stack with its Korean fallbacks and keep tabular figures on.
- **Do** draw new icons on the 16px grid with a 1.6 stroke, round caps and joins, `currentColor`.
- **Do** keep one solid ink primary action per pane.

### Don't:
- **Don't** use green, amber or blue to mean a finding is accepted, open or rejected.
- **Don't** use redline crimson for errors, or refusal red for open changes.
- **Don't** turn rails into stacks of shadowed cards.
- **Don't** load a webfont or a display face for the review app.
- **Don't** mix in a second icon set, filled icons or glyph characters as icons.
- **Don't** tint the page or the paper rails warm; the ground is cool stone and the page is white.
