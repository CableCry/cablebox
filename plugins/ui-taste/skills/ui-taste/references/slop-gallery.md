# Slop gallery

Each entry: what the tell looks like, why it reads as machine-made, and the fix. A tell is
a *default*, not a crime: any of these is fine when the brief asks for it or you can say in
one sentence why this subject needs it. The problem is that models reach for them when no
one decided anything, so people now read them as "nobody decided".

Why the defaults exist: models sample the most common patterns in their training data, and
for web UI that is years of Tailwind tutorials, template kits and SaaS landing pages.
Tailwind UI's demo buttons used `bg-indigo-500`; Inter became Figma's UI font in 2022 and
the Next.js tutorial default. A 2026 benchmark (Design Creativity Bench, arXiv 2610.11539)
found designs from different frontier models resemble each other far more than human
designs do, and changing the product domain in the prompt barely changes the design. So
content alone won't steer you away; you must make explicit choices.

Sources for the catalogue are listed at the end. Text here is original; ideas credited
where they came from.

---

## Colour

### 1. The indigo-to-violet gradient
- **Looks like:** hero background or headline text fading from indigo/blue to purple or
  cyan; gradient primary button; "Get started" in a gradient pill.
- **Why it reads as AI:** the most-cited tell of all. Traced to Tailwind's indigo defaults
  copied across thousands of tutorials. Says "no brand decision yet".
- **Fix:** derive colour from the subject (materials, place, era, printing process). One
  dominant hue, one sharp accent, flat fills. If you need depth, use tone steps of the
  same hue, not a rainbow.

### 2. Timid evenly-spread palette
- **Looks like:** five pastel tints used equally; every card a slightly different soft
  colour.
- **Why:** colour with no job. Nothing is primary.
- **Fix:** 60/30/10. The accent appears where the primary action is and almost nowhere
  else.

### 3. Grey text on coloured backgrounds
- **Looks like:** `text-gray-500` on a blue or beige panel.
- **Why:** template grey dropped onto a tint; usually fails 4.5:1 and looks muddy.
- **Fix:** tint muted text toward the background hue and check the ratio.

### 4. Reflex near-black and pure white
- **Looks like:** `#0B0B0B` or `#111` backgrounds, `#000` text on `#fff`.
- **Why:** chosen by habit, not from a palette.
- **Fix:** choose bg/text as a named pair from your palette with a slight hue.

### 5. Second-wave "tasteful" defaults
- **Looks like:** warm cream page near `#F4F1EA`, high-contrast serif display, terracotta
  accent near `#D97757`; or near-black with a single acid-green/vermilion accent.
- **Why:** these became the default answer to "don't be purple" in late 2025–2026;
  Anthropic's own skill now lists them as tells (credit: anthropics/skills
  frontend-design, Apache-2.0). Impeccable's README shows the same "cream page, thin serif,
  italic accent, pill buttons" as its *without* example.
- **Fix:** same rule as purple: only if the subject calls for it.

## Typography

### 6. Inter (or Roboto, system-ui) for everything
- **Looks like:** one neutral grotesque at 400/600 for headings, body and buttons.
- **Why:** the most common UI font in training data; signals no type decision.
- **Fix:** pick a face that carries the direction. For a neutral product UI, keep a
  neutral body but give headings a distinct voice. Don't trade it for the next default
  (Space Grotesk, Geist, DM Sans, Playfair everywhere).

### 7. Timid scale
- **Looks like:** h1 36px, h2 30px, h3 24px, body 16px; weights 400 vs 600.
- **Why:** no hierarchy; everything is medium.
- **Fix:** a real ratio, and at least one decisive jump (display at 3×+ body on marketing
  pages) or a weight contrast (300 vs 800).

### 8. The accented word
- **Looks like:** "Ship your ideas *faster*" with one word in italic serif, gradient, or
  accent colour.
- **Why:** template headline trick, repeated across generated pages (credit: Anthropic
  frontend-design).
- **Fix:** treat the whole headline as type; size, weight, width and set it well.

### 9. Eyebrows, ALL-CAPS labels and fake numbering
- **Looks like:** `FEATURES` in tracked caps over every heading; `01 / 02 / 03` beside
  items that aren't steps; `A · B · C` meta lines; `→` after every link; mono font for
  small labels.
- **Why:** template chrome that appears whatever the content (credit: Anthropic
  frontend-design).
- **Fix:** labels only when they add information; numbers only for real sequences; links
  that say where they go.

### 10. Wall-width paragraphs
- **Looks like:** body text spanning 1200px.
- **Why:** no measure set; hard to read.
- **Fix:** `max-width: 65ch`.

## Layout

### 11. Centred hero over three cards
- **Looks like:** centred headline, grey subline, two buttons, blurred blob; below, a row of
  three cards each with an icon tile, bold title and two lines of grey text.
- **Why:** the layout of every Tailwind landing tutorial. Cards of equal weight tell the
  reader nothing matters more than anything else.
- **Fix:** lead with the most characteristic thing (real product UI, a photo, a live
  interaction, a number that matters). Break parallelism: one large lead item, then a
  list; or a comparison table; or a sequence if it really is one.

### 12. Card everything, cards in cards
- **Looks like:** every section in a rounded bordered box with the same shadow; boxes
  inside boxes.
- **Why:** containment used as decoration; one radius and one `rgba(0,0,0,.1)` shadow on
  every element regardless of hierarchy.
- **Fix:** one level of containment. Group with space and alignment. Radius and shadow
  only where they mean something (an overlay floats; a panel is a separate tool).

### 13. Uniform section rhythm
- **Looks like:** every section 96px padding, centred title, grid below; the page is a
  stack of identical slabs.
- **Why:** no pacing.
- **Fix:** vary density: a tight run of facts, then an open moment, then a dense table.

### 14. Bento grid by reflex
- **Looks like:** a 2×3 mosaic of rounded tiles of mixed size with icons and short claims.
- **Why:** 2024–2026 trend now produced on demand.
- **Fix:** use only if the content really is a set of small, unequal, visual items.

## Surfaces and effects

### 15. Glassmorphism and glow
- **Looks like:** frosted panels over blurred orbs, neon outer glows, noise on gradients.
- **Why:** high-frequency 2021–2024 Dribbble style; contrast usually fails over the blur.
- **Fix:** solid surfaces. Material texture only when the direction is a material.

### 16. Decorative blobs and floating 3D shapes
- **Looks like:** gradient orbs behind the hero, a floating geometric shape top right.
- **Why:** fills space without meaning.
- **Fix:** delete it, or replace it with something from the subject.

## Imagery and icons

### 17. Emoji and generic line icons as content
- **Looks like:** 🚀 ⚡ 🔒 beside feature titles; thin-stroke icons in rounded tiles above
  each heading.
- **Why:** interchangeable; they could illustrate any product.
- **Fix:** show the real thing: product screenshots, UI fragments, diagrams, photos.
  Icons only for navigation, actions and status, from one set.

### 18. Fake proof
- **Looks like:** "Trusted by 10,000+ teams", grey logo wall of made-up companies,
  "Sarah J., CEO" testimonials, five-star rows.
- **Why:** invented social proof; reads as filler and can mislead.
- **Fix:** omit, or leave a clearly marked slot (`[Customer quote, name, role]`).

## Motion

### 19. Fade-up on every section, hover lift on every card
- **Looks like:** each block slides up 20px as it enters; every card rises on hover;
  springs bounce.
- **Why:** default animation library recipe; scattered effects cancel each other.
- **Fix:** one orchestrated moment at most; motion otherwise only answers user actions.
  Respect reduced motion.

## Copy

### 20. Weightless slogans
- **Looks like:** "Build faster. Ship smarter.", "Unleash your potential", "The all-in-one
  platform for modern teams", "Seamless", "Supercharge".
- **Why:** sentences that fit any product say nothing about this one.
- **Fix:** say what it does, for whom, with a concrete noun and number where possible.

### 21. Generic CTAs and placeholder content
- **Looks like:** "Get started", "Learn more", "Submit"; lorem ipsum; "Feature one";
  "John Doe"; numbers that don't add up.
- **Fix:** name the action and object ("Book a crossing"); realistic sample data for the
  subject; totals that compute.

## Hidden quality gaps (slop under the surface)

### 22. Missing states and broken basics
- **Looks like:** forms with no labels, validation or error messages; no focus ring
  (`outline: none`); `div` with onClick; no empty or loading state; horizontal scroll on
  mobile; text over images failing contrast.
- **Why:** generated UI is built from static examples of happy paths. Practitioners
  (SmoothUI, prg.sh) report these gaps as part of the slop look.
- **Fix:** section 5 of SKILL.md, then axe and a keyboard pass.

---

## Quick scoring for reviews

Count the tells present. 0–2: fine if each is justified. 3–5: generic; fix the biggest
three (usually palette, type, hero/card layout). 6+: start again from the pre-flight
plan. Ken Imoto proposes a weighted "Slop Score" (gradient 30%, Inter 25%, grid uniformity
20%, colour convergence 15%, element predictability 10%); the weights are the author's
opinion, not measured.

## Sources

- Anthropic, `frontend-design` SKILL.md (Apache-2.0):
  https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md
- Anthropic, "Improving frontend design through Skills" (Nov 2025):
  https://www.claude.com/blog/improving-frontend-design-through-skills
- Impeccable README (Apache-2.0): https://github.com/pbakaus/impeccable
- Ken Imoto, "3 UI Slop Patterns in AI UI Generators" (Nov 2026):
  https://dev.to/kenimo49/3-ui-slop-patterns-in-ai-ui-generators-purple-gradients-inter-fonts-uniform-cards-11l6
- SmoothUI, "AI slop UI: why generic AI design happens" (Jun 2026):
  https://smoothui.dev/blog/ai-design-slop
- prg.sh, "Why Your AI Keeps Building the Same Purple Gradient Website":
  https://prg.sh/ramblings/Why-Your-AI-Keeps-Building-the-Same-Purple-Gradient-Website
- 925Studios, "AI Slop Fonts and Gradients" (Jun 2026):
  https://www.925studios.co/blog/ai-slop-design-tells
- Rusia et al., "Design Creativity Bench" (arXiv 2610.11539, Oct 2026):
  https://arxiv.org/html/2610.11539v1
