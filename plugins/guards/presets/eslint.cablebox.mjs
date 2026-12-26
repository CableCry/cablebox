const USE_EFFECT_MESSAGE =
  "useEffect is banned here: derive state during render, handle it in the event handler, reset with a key, or use a framework/data-library primitive. If this is framework internals, add the path to an except list in .cablebox/guards.json (human-owned).";

const base = {
  linterOptions: { noInlineConfig: true, reportUnusedDisableDirectives: "error" },
  rules: {
    "no-restricted-imports": [
      "error",
      { paths: [{ name: "react", importNames: ["useEffect", "useLayoutEffect"], message: USE_EFFECT_MESSAGE }] },
    ],
    "no-restricted-syntax": [
      "error",
      { selector: "MemberExpression[object.name='React'][property.name=/^use(Layout)?Effect$/]", message: USE_EFFECT_MESSAGE },
    ],
  },
};

async function loadTsPlugin() {
  try {
    const mod = await import("@typescript-eslint/eslint-plugin");
    return mod.default ?? mod;
  } catch {
    return null;
  }
}

const tsPlugin = await loadTsPlugin();

const typescript = tsPlugin
  ? [
      {
        files: ["**/*.{ts,tsx,mts,cts}"],
        plugins: { "@typescript-eslint": tsPlugin },
        rules: {
          "@typescript-eslint/no-explicit-any": "error",
          "@typescript-eslint/ban-ts-comment": [
            "error",
            { "ts-ignore": true, "ts-nocheck": true, "ts-expect-error": true, "ts-check": false },
          ],
        },
      },
    ]
  : [];

export default [base, ...typescript];
