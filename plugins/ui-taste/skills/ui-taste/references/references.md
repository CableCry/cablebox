# References: design systems, resources, verification

Pick 1–2 systems per project to borrow *structure* from (scales, component behaviour, form
patterns, content rules). Do not copy their look wholesale; their visual identity is
theirs, and a page that looks exactly like shadcn's demo is its own kind of default.

## Design systems: which to use when

| System | Link | Use it for | Watch out for |
|---|---|---|---|
| GOV.UK Design System | https://design-system.service.gov.uk | Forms, validation, error summaries, question pages, plain-language content, anything a stressed person must complete | Its look is the UK government brand; borrow patterns and copy rules, not the styling |
| IBM Carbon | https://carbondesignsystem.com | Data-dense enterprise apps, tables, dashboards; 2x grid, 8px spacing, "productive vs expressive" type and motion split | Can feel heavy for consumer products |
| Radix Primitives / Themes / Colors | https://www.radix-ui.com | Accessible unstyled behaviour (dialogs, menus, popovers); Radix Colors' 12-step scales with a documented role per step | Step roles are a good model even if you don't use the library |
| shadcn/ui | https://ui.shadcn.com | Copy-in React components on Radix + Tailwind; fast scaffolding you then restyle through tokens | Its default neutral theme is recognisable; always replace the theme variables |
| Material 3 | https://m3.material.io | Android apps; tonal palettes from a seed colour, type scale, motion and state-layer rules | Material look on the web reads as "Google template" |
| Apple Human Interface Guidelines | https://developer.apple.com/design/human-interface-guidelines | iOS, iPadOS, macOS, visionOS apps; navigation patterns, touch targets, platform conventions | Web pages that imitate iOS chrome feel fake |
| Atlassian Design System | https://atlassian.design | Collaboration tools, complex navigation, content guidelines | Heavy product context |
| Shopify Polaris | https://polaris-react.shopify.com | Admin and merchant tools, content and voice guidance | Admin-specific |
| USWDS | https://designsystem.digital.gov | US public services, accessible form and layout patterns | Government look |

Rule of thumb: forms and flows → GOV.UK; dashboards and tables → Carbon; component
behaviour → Radix; native mobile → HIG or Material 3.

## Typography

- Google Fonts (https://fonts.google.com): free, easy to load; filter by "variable".
- Fontshare (https://www.fontshare.com): free commercial-use faces from Indian Type
  Foundry, less overused than Google's top 20.
- Velvetyne (https://velvetyne.fr) and Collletttivo (https://www.collletttivo.it): open-source
  display faces with character.
- Utopia (https://utopia.fyi): fluid type and space scale generator.
- Typescale (https://typescale.com): preview modular scales.
- Practical Typography (https://practicaltypography.com) and *The Elements of Typographic
  Style* (Bringhurst): measure, leading, hierarchy.

Pairing approaches that avoid the default: serif display + grotesque body (editorial);
condensed grotesque display + humanist sans body (signage, transport, sport); one variable
family across widths and weights (product UI with personality); slab or mono display +
sans body (technical, industrial). Whatever you pick, state why it fits the direction.

## Colour

- OKLCH picker (https://oklch.com): perceptually even ramps.
- Radix Colors (https://www.radix-ui.com/colors): ready scales with role guidance.
- Huemint (https://huemint.com): palette exploration; still check contrast after.
- WebAIM contrast checker (https://webaim.org/resources/contrastchecker/): WCAG 2 ratios.
- APCA (https://apcacontrast.com): newer perceptual model; useful as a second opinion, but
  WCAG 2.2 AA ratios remain the compliance bar.

## Motion

- Material 3 motion (https://m3.material.io/styles/motion): duration and easing tokens.
- Carbon motion (https://carbondesignsystem.com/elements/motion/overview/): productive vs
  expressive curves.
- MDN `prefers-reduced-motion`
  (https://developer.mozilla.org/docs/Web/CSS/@media/prefers-reduced-motion).

## Accessibility

- WCAG 2.2 quick reference (https://www.w3.org/WAI/WCAG22/quickref/).
- What's new in WCAG 2.2 (https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/):
  focus not obscured, 24×24 target size, dragging alternatives, accessible authentication.
- WAI-ARIA Authoring Practices (https://www.w3.org/WAI/ARIA/apg/): keyboard patterns for
  menus, tabs, dialogs, comboboxes.
- Vercel Web Interface Guidelines (https://github.com/vercel-labs/web-interface-guidelines):
  a terse review checklist for focus, forms, motion, typography details and anti-patterns.

## Inspiration (for humans choosing a direction)

Mobbin (real app screens), Godly and Awwwards (marketing sites), Fonts In Use (type in
context), Are.na boards, museum and archive collections (posters, signage, packaging). When
the user supplies references or screenshots, describe what makes them work (grid, type
contrast, palette, density) and build from that description; don't trace them.

## Verification

### With the Playwright MCP tools

If `browser_navigate`, `browser_resize` and `browser_take_screenshot` (or similarly named)
tools are available:

1. Navigate to the local URL.
2. For each width in 390, 768, 1440: resize to `width × 900`, take a full-page screenshot,
   look at it.
3. Hover or open one interactive element and screenshot again.
4. Run axe in the page (inject `axe.min.js` from the `axe-core` package via the evaluate
   tool, then `await axe.run(document, { runOnly: { type: "tag", values: ["wcag2a",
   "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] } })`) and read `violations`.

### With a script

Needs `@playwright/test` and `@axe-core/playwright` as dev dependencies; ask before adding
them to a project that doesn't have them.

```ts
import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const url = process.env.UI_URL ?? "http://localhost:5173/";
const widths = [390, 768, 1440];

for (const width of widths) {
  test(`screens at ${width}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto(url);
    await page.screenshot({ path: `ui-shots/${width}.png`, fullPage: true });
  });
}

test("axe WCAG A/AA", async ({ page }) => {
  await page.goto(url);
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(results.violations).toEqual([]);
});

test("reduced motion renders", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(url);
  await page.screenshot({ path: "ui-shots/reduced-motion.png" });
});
```

Run with `npx playwright test <file>` and open the PNGs. Keep screenshots out of git unless
the project already tracks visual baselines.

### Other checks

- Keyboard pass: Tab through the page; every control shows focus, order follows reading
  order, nothing is hidden under sticky bars, Escape closes overlays.
- Lighthouse: `npx lighthouse <url> --only-categories=accessibility,performance --view` for a
  second opinion on contrast, image sizing and layout shift.
- Impeccable's detector (`npx impeccable detect <url-or-dir>`, Apache-2.0,
  https://github.com/pbakaus/impeccable) flags many slop patterns deterministically; it
  downloads an engine binary, so ask before running it in someone's repo.

Limits: axe catches only a subset of WCAG failures, and model judgement of screenshots
agrees only moderately with human designers. Report what you checked; don't claim more.
