---
name: ui-taste
description: Steers the agent away from generic "AI slop" interfaces (purple gradients, Inter everywhere, centred hero over three identical icon cards, glass panels, fade-up on every section, filler copy) toward distinctive, accessible UI with a named aesthetic direction, a token system and a screenshot-plus-axe verify loop. Use this skill for ANY user-interface work, even small: building or restyling a web page, landing page, marketing site, dashboard, admin panel, settings screen, form, component, design system, theme, dark mode, email template, HTML artifact or prototype; writing CSS, Tailwind, styled-components or JSX/TSX markup; choosing fonts, colours, spacing, layout or animation; or reviewing a UI for polish or accessibility. Load it before writing the first line of markup or styles, and again before declaring UI work done. If the user or repo already has a design system or brand guide, the skill still applies: follow their tokens and use the verify loop.
---

# UI taste

Unsteered models produce the statistical median of 2019–2024 Tailwind templates. Every
choice you leave to default will land there. Your job is to make each visual decision on
purpose, write it down, build to it, and then look at the result.

If the brief, the user or the repo already pins a direction (brand guide, existing tokens,
"make it look like GOV.UK"), that wins over everything below. Then use this skill for the
quality floor and the verify loop only.

## 1. Pre-flight (before any markup)

Write a short design plan in your reply or in `DESIGN.md` if the repo keeps one. Keep it
under 30 lines.

1. **Subject.** One line each: what the product is, who uses it, the one job this screen
   does. If the brief is silent, propose these and say so.
2. **Direction.** Name one aesthetic direction in 2–5 words that comes from the subject's
   own world, e.g. "survey-map field guide", "1970s transit signage", "lab notebook",
   "Swiss timetable", "riso-printed zine", "hospital wayfinding". Not "modern", "clean",
   "sleek" or "minimal": those mean "default".
3. **References.** Pick 1–2 real design systems to borrow structure from (see
   `references/references.md`), plus any real-world artefact the direction comes from.
4. **Tokens.** Define these as CSS custom properties before components (template:
   `references/tokens-starter.md`):
   - Type: 1–2 families with roles; a modular scale (ratio 1.2–1.333 for apps, 1.333–1.618
     for editorial/marketing); 5–7 steps.
   - Space: one base (4px or 8px) and a scale of 8–10 steps; nothing off-scale.
   - Colour: 4–6 named hex/OKLCH values plus semantic roles (bg, surface, text, muted,
     accent, border, danger). List every text/background pair you will use with its
     contrast ratio.
   - Radius: 1–3 values tied to hierarchy (e.g. 2px inputs, 8px panels, 999px pills only
     if pills mean something).
   - Shadow/elevation: 0–3 levels, or none; say which surfaces get which.
   - Motion: 2 durations and 1–2 easings.
5. **Layout sketch.** An ASCII wireframe of the first screen and the alignment rule
   (left-aligned, centred, split, asymmetric grid).
6. **Default check.** Ask: "Would I produce this same plan for any other brief of this
   type?" For each part where the answer is yes, change it and say what changed. Also
   check the plan against the banned list in section 2.

Read `references/slop-gallery.md` when the plan feels safe, when the user complains it looks
generic or AI-made, or when reviewing someone else's UI.

## 2. Banned defaults and what to do instead

Unless the brief asks for it, do not ship any of these. Each is fine when chosen for a
reason you can state; it is banned as a default.

| Default tell | Do instead |
|---|---|
| Indigo/violet/purple-to-blue gradient (Tailwind `indigo-500` family) on hero, buttons or text | Palette derived from the subject (materials, place, era, print process). One dominant colour, one sharp accent. Flat fills; gradients only if they depict something (sky, heat, depth). |
| Inter, Roboto, Open Sans, Lato, Arial or bare system-ui for everything | A typeface with a point of view chosen for the direction. If the product UI must stay neutral, keep the neutral face for body and give headings a distinct voice. Don't swap in the next default (Space Grotesk, Geist, a thin serif with italic accent). |
| Centred hero: big headline, grey subline, two buttons, gradient blob behind | Open with the most characteristic thing in the subject's world: the actual product UI, a real photo, a live demo, a data point that matters, a strong typographic statement. Left-align unless centring is part of the direction. |
| Row of 3 (or 6) identical cards: icon tile + bold title + two grey lines | Vary hierarchy: one lead item at 2× size, a list, a table, a comparison, a sequence. If items are truly parallel, consider plain text with no card at all. |
| One radius and one soft shadow (`rounded-xl shadow-md`, `rgba(0,0,0,.1)`) on every box | Radius and elevation encode hierarchy. Most surfaces need neither; separate with space, rules or tone. |
| Cards nested in cards; bordered box around every section | One level of containment. Use whitespace and alignment to group. |
| Glassmorphism, backdrop blur, neon glow, floating orbs, noise-on-gradient | Solid surfaces. Texture only if the direction calls for a material (paper, film grain) and it stays behind 3:1 contrast budgets. |
| Emoji or generic line icons as feature illustrations; rounded-square icon tile above every heading | Real content: screenshots, product fragments, photos, diagrams. Icons only where they aid scanning (nav, actions, status) from one consistent set. |
| Fade-and-slide-up on every section, hover lift on every card, bouncy springs | One orchestrated moment at most (page load or a key reveal). Motion otherwise only answers user actions. |
| ALL-CAPS tracked eyebrow above every heading; `01 / 02 / 03` markers on non-sequences; one italic or coloured word in each headline | Labels only when they carry information. Numbers only for real sequences. Let the whole headline carry the type treatment. |
| `→` on every link, `A · B · C` meta strings, mono font for small labels | Plain link text that says where it goes. Meta in a sentence or a table. Mono only for code, IDs and numbers that align. |
| Second-wave defaults: cream `#F4F1EA` + serif + terracotta `#D97757`; near-black + one acid green; broadsheet hairlines and zero radius | Treat these as defaults too. Use only when the subject truly calls for it. |
| Pure `#000` on pure `#fff`, or tinted near-black (`#0B0B0B`, `#111`) chosen by reflex | Pick text and background as a pair from the palette, then check contrast. |
| Dark mode = invert and add glow | Design dark surfaces separately: lift surfaces with lightness, not shadow; reduce saturation of accents. |

## 3. Rules with numbers

**Typography**
- Body text 16–18px on web (never below 16px for reading text; 14px minimum for dense UI
  metadata). Line height 1.4–1.6 for body (serif body at the upper end), 1.05–1.25 for
  display.
- Measure 45–75 characters (`max-width: 65ch` is a good default). Never full-width
  paragraphs.
- At most 2 families, 3 weights in use. If two families, make them clearly different
  (e.g. serif + grotesque, not two grotesques).
- Display sizes jump by at least 2× over body somewhere on a marketing page; app UIs use
  smaller steps (1.2–1.25).
- `text-wrap: balance` on headings, `font-variant-numeric: tabular-nums` on numbers in
  columns, real `…` and curly quotes, sentence case for headings and buttons unless the
  direction says otherwise.
- Load fonts with `font-display: swap` and preload the 1–2 critical files.

**Layout and spacing**
- Every margin, padding and gap comes from the space scale. No `13px`, no `mt-[22px]`.
- Group by proximity: space inside a group is at most half the space between groups.
- Section padding on marketing pages: 64–160px vertical desktop, 48–96px mobile. App
  screens: 16–32px panel padding, dense tables 8–12px cell padding.
- Content max-width 1100–1400px for apps, a defined grid (e.g. 12 columns, 24px gutter)
  for marketing. Align edges; break the grid once on purpose, not everywhere.
- Design mobile at 375–390px, tablet at 768px, desktop at 1280–1440px. No horizontal
  scroll at any width; flex children get `min-width: 0`.
- Handle empty, loading, error and very long content for every data-driven component.

**Colour**
- 60/30/10 as a starting split: dominant neutral, secondary tone, accent. The accent marks
  the primary action and little else.
- Neutrals tinted toward the palette's hue (a few points of chroma), not pure grey.
- One primary action colour per screen. Destructive actions use the danger role, never the
  accent.
- Define colours in OKLCH or hex in tokens only; components reference roles
  (`var(--color-accent)`), never raw values.
- Don't rely on colour alone for state; pair with text, icon or shape.

**Motion**
- Durations: 120–200ms for hovers and small state changes, 200–350ms for panels and
  modals, up to 600ms for a single page-load sequence. Nothing loops by default.
- Ease-out for entrances, ease-in for exits; no bounce unless the direction is playful.
- Animate only `transform` and `opacity`; list properties, never `transition: all`.
- Wrap all non-essential motion in `@media (prefers-reduced-motion: no-preference)` or
  provide a reduced variant.

## 4. Copy

- Use the brief's real content. If none exists, write plausible, specific copy for this
  subject: real-sounding names, numbers that add up, dates in the right format. No lorem
  ipsum, no "John Doe", no "Feature One".
- Headlines say what the thing does for whom, in plain words. Ban empty pairs like "Build
  faster. Ship smarter.", "Unleash", "Supercharge", "Seamless", "Revolutionize",
  "Next-generation", "All-in-one".
- Buttons name the action and its object: "Create invoice", not "Submit" or "Get started"
  (unless starting really is the action). Keep the verb through the flow: "Publish" →
  "Published".
- Errors say what happened and how to fix it; they do not apologise. Empty states say what
  goes here and offer the action that fills it.
- No invented testimonials, logo walls, customer counts or awards. Use clearly marked
  placeholders (`[Customer quote]`) if the brief needs the slot.
- Sentence case, active voice, second person. Cut any sentence that would fit on any other
  product's page.

## 5. Accessibility minimums (WCAG 2.2 AA)

- Contrast: 4.5:1 for body text, 3:1 for large text (24px, or 18.66px bold) and for UI
  boundaries, icons and focus indicators. Check every pair in the token list; placeholder
  and disabled text included if it carries meaning.
- Visible focus on every interactive element via `:focus-visible`: at least 2px outline
  with 3:1 contrast against its surroundings. Never remove outlines without a replacement.
  Sticky headers or footers must not hide the focused element.
- Pointer targets at least 24×24 CSS px (aim for 44×44 on touch).
- Semantic HTML first: `button` for actions, `a` for navigation, labelled form controls,
  one `h1`, no skipped heading levels, landmarks, a skip link on multi-section pages.
- Icon-only buttons get `aria-label`; decorative images `alt=""`; meaningful images real
  alt text.
- Respect `prefers-reduced-motion`; nothing flashes more than 3 times per second.
- Do not disable zoom (`user-scalable=no`, `maximum-scale=1`).
- Every drag interaction has a click or keyboard alternative.

## 6. Verify loop (required before saying "done")

Run the page and look at it. Use the Playwright MCP tools if available (navigate,
resize, screenshot) or a short Playwright script. Commands and a sample script are in
`references/references.md` under "Verification".

1. Start the dev server (or open the HTML file).
2. Screenshot full page at **390px, 768px and 1440px** wide. Also screenshot one
   interactive state (hover or open menu) and, if the app has it, dark mode.
3. Look at each screenshot and write 3–6 findings against the plan: Does it read as the
   named direction? Is the hierarchy obvious in a 2-second glance? Any banned default from
   section 2? Any overflow, clipping, orphaned word, misaligned edge, cramped or uneven
   spacing? Does the first screen at 390px show the main point?
4. Run axe with WCAG A/AA tags (`wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa`) and fix
   every violation. axe finds only part of the problems: also tab through the page once
   and confirm focus is visible and in a sensible order.
5. Fix the highest-impact finding first, then re-screenshot. Repeat until no finding is
   above "polish", or 3 rounds pass. Then report what remains.
6. Report honestly: which widths you checked, the axe result (number of violations),
   and anything you could not verify (e.g. no browser available).

If you cannot run a browser, say so, review the code against sections 2–5 instead, and do
not claim visual verification.

## 7. Final self-review checklist

Answer each with yes/no before handing over. Any "no" needs a fix or a stated reason.

- [ ] I can name the direction in one phrase, and the screenshots show it.
- [ ] Tokens exist as CSS variables (or a Tailwind theme) and components use roles, not
      raw values.
- [ ] No item from the banned table appears without a stated reason.
- [ ] One element is clearly the memorable thing; everything around it is quieter.
      (Remove one decoration before shipping.)
- [ ] Type: at most 2 families, measure under 75ch, body at least 16px, a visible scale.
- [ ] All spacing comes from the scale; groups read as groups.
- [ ] Every text/background pair meets 4.5:1 (3:1 large text and UI parts).
- [ ] Focus is visible on every control; targets are at least 24×24px.
- [ ] Reduced motion is respected; nothing animates on every section.
- [ ] Copy is specific to this product; no filler, fake proof or lorem.
- [ ] Empty, loading, error and long-content states exist where data appears.
- [ ] Screenshots taken at 390, 768 and 1440px; axe shows 0 violations, or the remaining
      ones are listed.

## Reference files

- `references/tokens-starter.md`: read in pre-flight step 4 when defining tokens; adapt
  the values, never ship them unchanged.
- `references/references.md`: read in pre-flight step 3 to pick reference systems, and in
  step 6 for verification commands.
- `references/slop-gallery.md`: read when the plan or result feels generic, when the user
  says it looks AI-made, or when reviewing an existing UI.

Credits: the plan-then-review process, the subject-grounding idea and several tells
(second-wave defaults, eyebrows, middle-dot meta, numbered markers) are paraphrased from
Anthropic's `frontend-design` skill (Apache-2.0). Some review rules (no `transition: all`,
`tabular-nums`, `text-wrap: balance`, zoom) follow Vercel's Web Interface Guidelines (MIT).
