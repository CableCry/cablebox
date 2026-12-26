---
name: ui-check
description: Looks at a finished web UI in a real browser at phone, tablet and desktop widths, runs an accessibility scan, and fixes what it finds. Use after building or changing a page, component or styles, before calling the work done.
---

Judge the page by looking at it, because code that reads well can still render badly.

Use the Playwright tools. Without them, use a short Playwright script; if the project doesn't already have
Playwright, ask before adding it. If there is no browser at all, say the UI was not visually checked.

Capture the full page at 390, 768 and 1440 px wide, plus one interactive state such as an open menu, and dark mode
if there is one. Then look for:

- overflow, clipping, overlap, uneven spacing, and text too small or too wide to read
- whether the main point and main action are obvious at 390 px without scrolling
- empty, loading, error and very long content, wherever the page shows data
- anything that contradicts the project's own design tokens or the direction the user gave

Run axe in the page with the tags `wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa`. axe finds only part of the
problems, so also tab through once: focus should stay visible, follow reading order and never sit under a sticky
bar.

Fix what you find and capture again. Report the widths you checked, the axe violation count before and after, and
what is left. Keep the screenshots out of git unless the project already tracks them.
