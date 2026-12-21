---
name: Sports Analyzer
style: DATA-DENSE DASHBOARD
reference: Linear in-app density and IBM Carbon flatness (borders and surface steps, not shadows)
colors:
  canvas: "rgb(246 248 250)"
  canvas-dark: "rgb(15 17 19)"
  surface: "rgb(255 255 255)"
  surface-dark: "rgb(22 24 28)"
  raised: "rgb(238 241 245)"
  raised-dark: "rgb(30 33 38)"
  line: "rgb(218 222 229)"
  line-dark: "rgb(42 46 53)"
  fg: "rgb(18 21 24)"
  fg-dark: "rgb(240 243 246)"
  muted: "rgb(102 110 122)"
  muted-dark: "rgb(148 155 166)"
  faint: "rgb(140 148 159)"
  faint-dark: "rgb(100 107 118)"
  accent: "rgb(37 99 235)"
  accent-dark: "rgb(59 130 246)"
  accent-fg: "rgb(255 255 255)"
  accent-fg-dark: "rgb(255 255 255)"
  live: "rgb(220 38 38)"
  live-dark: "rgb(239 68 68)"
  elo-home: "rgb(37 99 235)"
  elo-home-dark: "rgb(59 130 246)"
  elo-draw: "rgb(100 116 139)"
  elo-draw-dark: "rgb(148 163 184)"
  elo-away: "rgb(22 163 74)"
  elo-away-dark: "rgb(34 197 94)"
typography:
  font-sans: "Inter, -apple-system, BlinkMacSystemFont, system-ui, sans-serif"
  font-mono: "'JetBrains Mono', 'SF Mono', Menlo, Consolas, monospace"
  scale:
    caption:
      fontSize: "12px"
      lineHeight: "16px"
    body:
      fontSize: "13px"
      lineHeight: "18px"
    body-lg:
      fontSize: "14px"
      lineHeight: "20px"
    heading-sm:
      fontSize: "14px"
      lineHeight: "20px"
    heading-md:
      fontSize: "16px"
      lineHeight: "22px"
    heading-lg:
      fontSize: "18px"
      lineHeight: "24px"
    heading-xl:
      fontSize: "20px"
      lineHeight: "26px"
spacing:
  base: "4px"
  density: "compact"
  row-height: "36px-40px"
radius:
  default: "6px"
  pills: "9999px (league chips and avatar monograms only)"
motion:
  duration-max: "120ms"
  easing: "ease-out"
---

# Design System: Sports Analyzer (Data-Dense Dashboard)

## Direction

A daily football scoring and predictive analytics tool for supporters. Styled with Linear's in-app information density and IBM Carbon's structural flatness (1px borders and surface tone steps, not elevation shadows).

Answers the core user question immediately above the fold:
"What is live, what finished, and what does the model think happens next?"

## Identity & Model Strip

Before any league table, the header carries the app's real, backtested performance metrics:
- 48.7% overall accuracy
- 64.9% on decisive matches
- 42.0% home-pick baseline
- 1,752 matches backtested (2024-25, 5 leagues)

No other statistics are invented.

## Signature Element: The Elo Split Bar

The Elo three-way probability bar is the core visual motif across all match displays:
- Every match row (live, finished, upcoming) carries the `[ Home % | Draw % | Away % ]` distribution bar.
- On live and upcoming matches, the bar immediately exposes the predictive model's expectation.
- On finished matches, the bar sits directly adjacent to the final match score, enabling immediate visual self-grading of the model against the actual result.

## Tokens

### 1. Colors
- **Accent**: Exactly one accent hue (`#2563eb` light / `#3b82f6` dark) reserved strictly for interactive actions and active navigation states.
- **Semantic color**:
  - Live indicator: red (`#dc2626` light / `#ef4444` dark).
  - Elo Home: blue (`#2563eb` light / `#3b82f6` dark).
  - Elo Draw: neutral slate (`#64748b` light / `#94a3b8` dark).
  - Elo Away: green (`#16a34a` light / `#22c55e` dark).
- **Team & League Identity**: Enters exclusively via official team crests and league competition logos provided by the data source. When no crest exists for a team, a 2-3 letter text monogram occupies a fixed 24x24px slot. Never render simulated crests, generic badges, or decorative colored circles.

### 2. Typography
- **UI Sans**: `Inter, -apple-system, BlinkMacSystemFont, system-ui, sans-serif` for labels, team names, navigation, and notes.
- **Data Mono**: `'JetBrains Mono', 'SF Mono', Menlo, Consolas, monospace` with `tabular-nums` for all scores, standings points, goal counts, kickoff times, Elo ratings, and probability percentages.
- **Scale**: Body 13px-14px; headings 14px-20px. Strict ceiling of 20px on headings.

### 3. Spacing & Density
- Grid: Multiples of 4px exclusively (4px, 8px, 12px, 16px, 20px, 24px).
- Corner radius: 6px standard on cards, containers, inputs, and buttons. Pill radius (`rounded-full`) is restricted strictly to league filter chips and status tags.
- Density targets:
  - Match rows: 36px - 40px height.
  - Table rows: 36px - 38px height.
  - Full league standings table: 20 teams (18 for Bundesliga), never truncated to two.
  - Fixtures & results: full column height, no wasted empty card margins.
  - Coverage: La Liga, Premier League, Serie A, Bundesliga, Ligue 1, plus Champions League.

### 4. Motion
- Max duration 120ms ease-out. No bounce, no spring, no decorative morphs.
- Live scores and data updates refresh without full-page replacement spinners.

## Bans

- No gradients
- No glass or backdrop blur
- No glow effects
- No oversized rounded cards (e.g. 20px+ radius)
- No empty hero fields or padded void space
- No stock or abstract decorative imagery
- No emoji icons (single stroke SVG icon set, 16px, 1.5 stroke)
- No decorative color without semantic purpose
- No placeholder-grade copy

## Copy Protection Rules

Copy must remain plain, specific, and fact-focused.
Every label and line must contain a real number, a named team/league, or a specific action.
Banned terminology list (0 occurrences permitted):
`delve`, `unlock`, `elevate`, `empower`, `seamless`, `robust`, `leverage`, `showcase`, `transformative`, `revolutionize`, `effortlessly`, `cutting-edge`, `game-changer`, `"transform your workflow"`, `"unlock the power of"`, `"in today's fast-paced world"`, `"supercharge"`.
Banned sentence patterns: `"not just X, but Y"`, rule-of-three filler padding, and repetitive triplet sentence structures.
Swap test: Any sentence that could apply to another sport without changes must be rewritten for football specificity.
