# Web performance: Core Web Vitals and budgets

## Thresholds (current as of 2026-12; unchanged since INP replaced FID in March 2024)

| Metric | Measures | Good | Needs improvement | Poor |
|---|---|---|---|---|
| LCP, Largest Contentful Paint | loading | ≤ 2.5 s | 2.5–4.0 s | > 4.0 s |
| INP, Interaction to Next Paint | responsiveness | ≤ 200 ms | 200–500 ms | > 500 ms |
| CLS, Cumulative Layout Shift | visual stability | ≤ 0.1 | 0.1–0.25 | > 0.25 |

- Judge each metric at the **75th percentile of real page loads, split by mobile and desktop**. A page passes when all three are good at p75.
- Stable Core Web Vitals change at most once a year, with notice in the web.dev changelog. Treat any claim of a new threshold (for example "LCP is now 2.0 s") as false until web.dev says so. Google tested 2.0 s and rejected it as not achievable.
- **Soft navigations** (SPA route changes) shipped unflagged in Chrome 151 (July 2026). Each route change gets its own LCP/INP/CLS. web-vitals v6 supports them. Expect SPA percentiles to get *worse* with no code regression, because slow in-app routes are now measured. Don't double-count with analytics virtual-pageview shims. How CrUX will report soft navigations was undecided as of mid-2026.

## Lab vs field

- **Field** (CrUX, RUM via the `web-vitals` library) is what the thresholds apply to. Use it to decide *whether* there's a problem and which pages matter.
- **Lab** (Lighthouse, DevTools, WebPageTest) is for reproducing and iterating. INP needs real interactions, so in the lab script the interaction (DevTools Performance with interactions, or a Playwright/Puppeteer trace) and use Total Blocking Time only as a proxy.
- Lab numbers vary run to run. Run Lighthouse ≥5 times per side (`lhci autorun` does `numberOfRuns`) and compare medians, as in the main loop.
- Throttle to the users you have: a mobile profile with 4× CPU slowdown and a slow-network preset, unless field data says your users are on desktop.

## The loop applied to web

1. Pick the failing metric and page from field data (p75, mobile first).
2. Reproduce in the lab on a production build (`NODE_ENV=production`, minified, same CDN or compression where possible).
3. Profile with DevTools → Performance:
   - **LCP:** split it into its four parts (TTFB, resource load delay, resource load time, element render delay) and attack the largest. Typical fixes: preload or `fetchpriority="high"` on the LCP image, don't lazy-load it, server-render the LCP element, cut render-blocking CSS/JS.
   - **INP:** split it into input delay, processing time and presentation delay. Typical fixes: break long tasks (`scheduler.yield()` where supported, or `setTimeout` chunks), move work off the main thread, cut React re-renders (Profiler tab, memoize only what the profile shows), and avoid layout thrash.
   - **CLS:** use the Layout Shift regions. Typical fixes: set width/height or `aspect-ratio` on media, reserve space for ads and embeds, use `font-display` with metric-matched fallbacks, and don't insert content above existing content.
4. Change one thing, rerun the lab median, and keep or revert (ledger as in SKILL.md).
5. Confirm in the field after deploy. CrUX uses a rolling 28-day window, so RUM gives a faster signal.

## Bundle and resource budgets

Derive budgets from the metric rather than copying a magic number. Measure how many KB of JS the LCP/INP targets can tolerate on your throttled profile, then pin it.

`.size-limit.json`:

```json
[
  { "path": "dist/assets/index-*.js", "limit": "150 kB", "gzip": true },
  { "path": "dist/assets/*.css", "limit": "30 kB" }
]
```

```sh
npx size-limit
npx size-limit --why
```

```js
// lighthouserc.js
module.exports = {
  ci: {
    collect: { numberOfRuns: 5, url: ['http://localhost:4173/'] },
    assert: {
      preset: 'lighthouse:recommended',
      assertions: {
        'largest-contentful-paint': ['error', { maxNumericValue: 2500 }],
        'cumulative-layout-shift': ['error', { maxNumericValue: 0.1 }],
        'total-blocking-time': ['warn', { maxNumericValue: 200 }],
      },
    },
  },
};
```

```sh
npx @lhci/cli autorun
```

- The KB limits above are placeholders. Set them from your measured baseline plus a small margin, and tighten after each win.
- Also budget: requests on the critical path, the LCP image's bytes, third-party script count, and web-font bytes.
- Report web results like any other: "LCP p75 lab 3.1 s → 2.3 s, median of 5 Lighthouse runs per side, Moto G Power profile, 4× CPU, Slow 4G; field confirmation pending (28-day CrUX window)."

## Sources

web.dev: "Web Vitals" (vitals), "Largest Contentful Paint", "Interaction to Next Paint", "Cumulative Layout Shift", "Defining the Core Web Vitals metrics thresholds" (thresholds, p75, the rejected 2.0 s LCP); Google Search Central "Core Web Vitals" (Dec 2025); 2026 status from emit-solution.com "The Core Web Vitals thresholds did not change in 2026" (Aug 2026) and ignis.au (soft navigations in Chrome 151, web-vitals v6), both secondary; Lighthouse CI configuration docs; size-limit README; React Profiler docs. For the LCP and INP breakdowns and fixes, check web.dev's current "Optimize LCP" and "Optimize INP" guides.
