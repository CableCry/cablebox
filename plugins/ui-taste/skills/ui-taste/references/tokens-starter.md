# Token starter

A worked token set for one sample direction, in plain CSS variables and in Tailwind
(v4 `@theme` and v3 config). **Do not ship these values unchanged.** Copy the structure,
then replace every value with choices that come from your own direction. The sample shows
what "decided" looks like: named colours, checked contrast pairs, a real scale.

Sample direction: **"harbour signal flags"**: a ferry timetable and booking tool. Cool
grey-green paper, deep navy ink, signal-flag yellow for the one primary action, flag red
reserved for danger. Condensed grotesque headings like painted pier signage, a highly
legible sans for body text.

## 1. Decisions in prose (write yours like this first)

- Type: `Archivo` (variable, condensed widths 62–75) for display and headings; `Atkinson
  Hyperlegible Next` for body and UI. Scale ratio 1.25 from 16px (app-like, with one
  display step that jumps).
- Space: 4px base; steps 4, 8, 12, 16, 24, 32, 48, 64, 96, 128.
- Colour: paper `#F2F4F3`, ink `#14213D`, slate `#4B5768`, signal `#F2B705`, flag red
  `#B00E27`, buoy green `#1E6B4A`, rust `#9A6200`.
- Radius: 2px for inputs and buttons (signage plates), 6px for panels, none on tables.
- Elevation: one level, used only on overlays (menus, dialogs). Panels separate by tone.
- Motion: 150ms and 280ms; `cubic-bezier(0.2, 0, 0, 1)` out, `cubic-bezier(0.4, 0, 1, 1)`
  in.

## 2. Contrast-checked pairs

WCAG 2 relative-luminance ratios, computed for these exact hex values. Recompute for yours
(WebAIM checker or a 10-line script). Targets: 4.5:1 text, 3:1 large text and UI parts.

| Foreground | Background | Ratio | Allowed use |
|---|---|---|---|
| ink `#14213D` | paper `#F2F4F3` | 14.46 | all text |
| ink `#14213D` | white `#FFFFFF` | 15.97 | all text on raised surfaces |
| slate `#4B5768` | paper `#F2F4F3` | 6.64 | secondary text |
| ink `#14213D` | signal `#F2B705` | 8.79 | primary button label |
| flag red `#B00E27` | paper `#F2F4F3` | 6.47 | error text, danger outline |
| white `#FFFFFF` | flag red `#B00E27` | 7.15 | destructive button label |
| buoy green `#1E6B4A` | paper `#F2F4F3` | 5.84 | success text |
| rust `#9A6200` | paper `#F2F4F3` | 4.61 | warning text (body size OK, barely) |
| border-strong `#6B7686` | paper `#F2F4F3` | 4.17 | input borders, focus-adjacent UI (≥3:1) |
| hairline `#C9CFCC` | paper `#F2F4F3` | 1.43 | decorative dividers only, never a control edge |
| signal `#F2B705` | paper `#F2F4F3` | 1.65 | **never** as text or a lone control boundary |

Dark theme:

| Foreground | Background | Ratio | Allowed use |
|---|---|---|---|
| fog `#E8ECEA` | night `#0F1726` | 15.05 | all text |
| fog `#E8ECEA` | deck `#18233A` | 13.14 | text on raised surfaces |
| mist `#A7B0BE` | deck `#18233A` | 7.16 | secondary text |
| night `#0F1726` | signal `#F2B705` | 9.87 | primary button label |
| coral `#FF8A8A` | night `#0F1726` | 7.90 | error text |
| border-strong `#7A8699` | deck `#18233A` | 4.25 | input borders |

Note what the table caught: the signal yellow fails as text on paper, so it can only be a
fill behind ink text. Flag red on the navy deck (2.19) also fails, which is why dark mode
uses coral for errors.

## 3. CSS custom properties

```css
:root {
  color-scheme: light;

  --font-display: "Archivo", "Arial Narrow", sans-serif;
  --font-body: "Atkinson Hyperlegible Next", "Segoe UI", sans-serif;

  --text-xs: 0.8rem;
  --text-sm: 0.875rem;
  --text-base: 1rem;
  --text-lg: 1.25rem;
  --text-xl: 1.5625rem;
  --text-2xl: 1.953rem;
  --text-3xl: 2.441rem;
  --text-display: clamp(2.75rem, 1.5rem + 5vw, 5.25rem);

  --leading-tight: 1.1;
  --leading-snug: 1.3;
  --leading-body: 1.55;
  --measure: 65ch;

  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-12: 3rem;
  --space-16: 4rem;
  --space-24: 6rem;
  --space-32: 8rem;

  --paper: #f2f4f3;
  --white: #ffffff;
  --ink: #14213d;
  --slate: #4b5768;
  --signal: #f2b705;
  --flag-red: #b00e27;
  --buoy-green: #1e6b4a;
  --rust: #9a6200;
  --hairline: #c9cfcc;
  --border-strong: #6b7686;

  --color-bg: var(--paper);
  --color-surface: var(--white);
  --color-text: var(--ink);
  --color-text-muted: var(--slate);
  --color-accent: var(--signal);
  --color-on-accent: var(--ink);
  --color-link: var(--ink);
  --color-border: var(--hairline);
  --color-border-control: var(--border-strong);
  --color-danger: var(--flag-red);
  --color-on-danger: var(--white);
  --color-success: var(--buoy-green);
  --color-warning: var(--rust);
  --color-focus: var(--ink);

  --radius-control: 2px;
  --radius-panel: 6px;

  --shadow-overlay: 0 1px 2px rgb(20 33 61 / 0.12), 0 8px 24px rgb(20 33 61 / 0.16);

  --duration-fast: 150ms;
  --duration-base: 280ms;
  --ease-out: cubic-bezier(0.2, 0, 0, 1);
  --ease-in: cubic-bezier(0.4, 0, 1, 1);

  --focus-ring: 0 0 0 2px var(--color-bg), 0 0 0 4px var(--color-focus);
}

[data-theme="dark"] {
  color-scheme: dark;
  --color-bg: #0f1726;
  --color-surface: #18233a;
  --color-text: #e8ecea;
  --color-text-muted: #a7b0be;
  --color-accent: var(--signal);
  --color-on-accent: #0f1726;
  --color-link: #e8ecea;
  --color-border: #26324a;
  --color-border-control: #7a8699;
  --color-danger: #ff8a8a;
  --color-on-danger: #0f1726;
  --color-focus: var(--signal);
}

:focus-visible {
  outline: 2px solid var(--color-focus);
  outline-offset: 2px;
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

Components reference only roles: `background: var(--color-accent); color:
var(--color-on-accent);`. Raw palette names (`--signal`) appear only inside the token
file.

## 4. Tailwind v4 (`@theme` in CSS)

Tailwind v4 reads tokens from CSS. Clear the default colour palette so `indigo-500` and
friends cannot sneak back in.

```css
@import "tailwindcss";

@theme {
  --color-*: initial;
  --font-*: initial;

  --font-display: "Archivo", "Arial Narrow", sans-serif;
  --font-body: "Atkinson Hyperlegible Next", "Segoe UI", sans-serif;

  --color-bg: #f2f4f3;
  --color-surface: #ffffff;
  --color-text: #14213d;
  --color-muted: #4b5768;
  --color-accent: #f2b705;
  --color-on-accent: #14213d;
  --color-border: #c9cfcc;
  --color-control: #6b7686;
  --color-danger: #b00e27;
  --color-success: #1e6b4a;
  --color-warning: #9a6200;

  --text-display: 5.25rem;
  --text-display--line-height: 1.05;

  --radius-control: 2px;
  --radius-panel: 6px;

  --shadow-overlay: 0 1px 2px rgb(20 33 61 / 0.12), 0 8px 24px rgb(20 33 61 / 0.16);

  --ease-out: cubic-bezier(0.2, 0, 0, 1);
}
```

Usage: `bg-accent text-on-accent rounded-control`, `font-display text-display`. For dark
mode, override the same variables under `[data-theme="dark"]` in a normal CSS layer.

## 5. Tailwind v3 (`tailwind.config.js`)

Replace `theme.colors` (not `extend`) so the default palette is gone.

```js
export default {
  content: ["./src/**/*.{html,js,jsx,ts,tsx,svelte,vue}"],
  theme: {
    colors: {
      transparent: "transparent",
      current: "currentColor",
      bg: "var(--color-bg)",
      surface: "var(--color-surface)",
      text: "var(--color-text)",
      muted: "var(--color-text-muted)",
      accent: "var(--color-accent)",
      "on-accent": "var(--color-on-accent)",
      border: "var(--color-border)",
      control: "var(--color-border-control)",
      danger: "var(--color-danger)",
      success: "var(--color-success)",
      warning: "var(--color-warning)",
    },
    fontFamily: {
      display: ["Archivo", "Arial Narrow", "sans-serif"],
      body: ["Atkinson Hyperlegible Next", "Segoe UI", "sans-serif"],
    },
    spacing: {
      0: "0", 1: "0.25rem", 2: "0.5rem", 3: "0.75rem", 4: "1rem", 6: "1.5rem",
      8: "2rem", 12: "3rem", 16: "4rem", 24: "6rem", 32: "8rem",
    },
    borderRadius: { none: "0", control: "2px", panel: "6px", full: "9999px" },
    extend: {
      boxShadow: { overlay: "var(--shadow-overlay)" },
      maxWidth: { measure: "65ch" },
    },
  },
};
```

Replacing `spacing` means off-scale classes like `p-5` stop existing, which is the point.

## 6. Choosing your own values quickly

- Palette: start from 2–3 physical things in the subject's world (a material, a place, a
  printed artefact) and sample their colours. Then build roles, then check every pair.
- OKLCH makes tints predictable: keep hue fixed and step lightness (e.g. L 0.97, 0.92,
  0.80, 0.62, 0.45, 0.30, 0.20) with chroma 0.01–0.03 for neutrals.
- Scale ratios: 1.2 (dense app), 1.25 (app/docs), 1.333 (marketing), 1.5–1.618 (editorial
  display). Use `clamp()` for the top one or two steps only.
- Fluid space and type: generate with Utopia (https://utopia.fyi) instead of hand-tuning
  breakpoints.
