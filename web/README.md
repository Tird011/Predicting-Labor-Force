# Trabaho: the website

React 19, Vite 8, TypeScript, Tailwind 4, Motion, D3 (scales and shapes only), TanStack Query, and a raw WebGL shader for the background (no three.js). It shows the saved model working: a time-lapse of participation by age and sex, a prediction form with a step-by-step trace and a batch mode for pasted logs, one group's history, and an honest comparison with a simple average. Light and dark themes follow the system setting and can be switched in the header.

## Run

```
cd web
npm install
npm run dev
```

Start the API first (from the repo root): `uvicorn api.main:app --port 8000`. The dev server on http://localhost:5173 forwards `/api` to it. Use `VITE_PROXY_TARGET` to point at another address, or `VITE_API_URL` to call a deployed API directly (then set `LFPR_CORS_ORIGINS` on the API).

| Command | Does |
|---|---|
| `npm run dev` | dev server with hot reload |
| `npm run build` | type-checks, then writes `dist/` |
| `npm run preview` | serves `dist/` on port 4173 with the same proxy |
| `npm run typecheck` | TypeScript only |
| `npm test` | unit tests (Vitest) |

## Structure

```
src/
  main.tsx, App.tsx          entry, loading and error screens, page order
  index.css                  design tokens (colors, fonts) and a few shared classes
  api/
    client.ts                fetch wrapper, readable errors
    queries.ts               one hook per endpoint (TanStack Query, cached forever)
    types.ts                 response types that mirror api/schemas.py
  state/stage.tsx            the shared "stage": current survey round, play state, selected group
  lib/
    constants.ts             sexes, age groups, label helpers
    theme.tsx, palette.ts    light/dark theme and the matching chart colors
    evaluation.ts            numbers copied from the notebook (test MSE, backtest)
    useTween.ts, useSize.ts  smooth number transitions, element size
  components/
    ShaderBackground.tsx     the animated light-wave background (WebGL, with a CSS fallback)
    Chrome.tsx               glass header with theme switch, footer
    ui.tsx                   Section, Segmented control, Stat, loading and error states
  features/
    hero/                    headline and the main glass panel
    stage/                   PatternChart and Scrubber used by the hero
    predict/                 Predictor (form, result, batch, log), Trace, parseBatch
    timeline/                GroupTimeline
    evaluation/              HonestCheck
```

Each feature folder owns its components. They read shared state through `useStage()` and data through the hooks in `api/queries.ts`, so a new section needs no changes elsewhere.

## Design notes

- One data call (`/patterns`) loads all 132 rounds, so scrubbing and the time-lapse need no network.
- Neutral greys carry the interface; the only colors are the two data colors, men and women, validated for color-blind separation in both themes. Style means source: line is the model, dot is the PSA survey, hollow diamond is the 3-round average.
- Glass (translucent, blurred surfaces) is used only on things that float over the background: the header, the main panels and tooltips.
- Shape rule: actions and toggles are pills, panels are 28px, inner boxes 18px, inputs 14px.
- Type is Mona Sans (variable weight and width). Headlines use the wide cut; the main headline widens once on load, the one orchestrated animation on the page.
- The background shader pauses when the tab is hidden, draws a still frame when reduced motion is on, caps resolution at 1.5x, and fades as you scroll so text stays readable.
- The prediction log is kept in this browser (localStorage) and can be downloaded as CSV.
- Every chart has a text alternative (the table view), keyboard control (the dial is a native range input) and respects reduced motion.
- `lib/evaluation.ts` holds the notebook's evaluation numbers by hand. If the notebook is re-run and they change, update that file.
