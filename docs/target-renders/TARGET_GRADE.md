# Target grade: Matches page (CC, Nov 10 2026)

Run: real dev server (vite :5173) + real Flask backend (:5001), branch feature/deslop-ui in the base checkout (AG's work is uncommitted there, not in this worktree).
Shots: target-matches-1440/768/375.png (all opened and checked). before-fix-matches-1440.png is the pre-fix state.
Capture artifacts, not defects: full-page shots show the sidebar ending at 900px (1440) and the fixed bottom tab bar mid-page (768/375).

## Data provenance
- Real: standings (20 teams), recent results, crests, Model Predictions, Elo ratings.
- FIXTURE: "Today's games" (6 rows). /matches/today returned [] (verified by curl), so AG's hardcoded FIXTURE_FALLBACK_MATCHES rendered. Arsenal 1-0 Bayern "Live 68'", every score and every probability in that card are invented.
- INVENTED: Recent results Elo bars. /matches has no probability fields; MatchesTable fills them from the actual result (54/26/20 if home won, 36/26/38 draw, 28/26/46 away win).

## Grade (1440)
| Line | Result |
|---|---|
| Model strip above fold, 48.7 / 64.9 / 42.0 / 1,752, nothing invented | PASS |
| Elo split bar on match rows | PASS visually, FAIL on honesty: Today's games bars are fixture, Recent results bars derive from the result (Parked 1, 2) |
| Full standings, dense rows 36-40px | PASS: 20 teams, rows 36px. Recent results rows 38-39px |
| Crests real or monogram logged | PASS: all crests real (football-data.org). Monogram path not exercised, none to log |
| No empty void, no oversized cards | PASS. Minor: ~230px blank under standings (right column is taller) |
| Copy scan, banned list | 0 occurrences (grep over frontend/src) |
| Brief's "generic label" complaint | FAIL (minor): "Today's games" and "Matches" in sidebar + top bar remain. Copy decision left to Ray |
| Gradients / blur / shadows | 0 / 0 / none (computed styles) |

## Fixes made (token-level, DESIGN.md values only)
1. Score cell wrapped onto two lines in Today's games ("1 –" / "0"). Before w-12, after w-14 + whitespace-nowrap (TodayGames.jsx). Verified at 1440/768/375.
2. 10px/11px text (214 elements, below the 12px caption token) -> `text-xs` in ui, Standings, EloRatings, MatchesTable, TeamBadge, TodayGames, ModelStrip, LeagueChips, PredictionsPanel, EloSplitBar.
3. Radii 2/3/4px (39 elements) -> 6px in those files plus Dashboard. Leftover `rounded-[2px]` only in MatchDetailPage and var/ (not AG's files).
4. Monogram slot now always 24x24 (TeamBadge.jsx).
5. FeedPage `rounded-xl` (12px) -> `rounded-lg` (6px).
6. Lint: removed 3 unused-var errors (Dashboard Link import, TodayGames `draw`, EloSplitBar `compact`).
Tests: vitest 114/114 on two clean reruns (one earlier run had 1 failure while the dev server was hot-reloading; not reproduced). eslint clean.

## Other components AG changed
Rendered on the Matches screen and now on-token: Dashboard, TodayGames, MatchesTable, StandingsTable, EloRatingsTable, PredictionsPanel, LeagueChips, LeagueSelector, ui.jsx, TeamBadge, ModelStrip, EloSplitBar.
Cannot verify (not on the Matches screen, no rollout allowed): FeedPage, NewsFeed, TeamDetailPage, var/varMath.js; interface.css (rewritten, +607 lines, not audited line by line); tailwind.config.js (tokens read, match DESIGN.md).
Also modified in the tree, not design work, not reviewed: backend/news_client.py, routes/news.py, tests/conftest.py, .env.example.
Open: tailwind `rounded-xl` still 12px (PlayerDetailPage, var/). Team names truncate with ellipsis in Recent results at 1440 and in tables at 375; needs column-width changes, not done.

## Parked for Ray
1. Today's games ships fabricated data as product behavior. FIXTURE_FALLBACK_MATCHES shows a fake live match with scores and probabilities to real users on any quiet day or fetch error, linking to /match/ pages that do not exist. Decide: real empty state vs fixture only behind a dev flag.
2. Recent results Elo bars are derived from the result, so the bar always favors the winner and "the model grades itself" is false. The backend stores no pre-match probabilities. Needs backend work (Elo before each result) or dropping the bar from finished rows. Structural: the data cannot support the signature element as built.
3. Percent style differs: row bars use integers, Model Predictions uses 47.8% / Draw 24.2%.
4. Copy: "Today's games" / "Matches" x3.
