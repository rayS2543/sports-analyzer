# Claude Code / Codex: Sports Analyzer, direct FotMob client for match details

Staged Nov 9, 2026. Source: the convergent top pick of three independent
audit reports (~/workspace/rae-sports/RESULTS.md). This is the one build
the RAE investigation actually produced. RAE itself is not used here.

Work in the Mac checkout: ~/Desktop/Personal Projects/sports-analyzer/
Current branch and uncommitted work stay intact. No commit, no push.

## The job

Replace the FotMob HTML scrape in the match-detail flow with a direct
JSON client, preserving the existing API response contract exactly.

Today (verify in the checkout, line numbers from the audit may drift):
- backend/fotmob_client.py GETs FotMob pages and extracts the
  `__NEXT_DATA__` script tag to resolve a fixture and fetch lineups.
- backend/routes/matches_detail.py builds the response from that
  scrape: lineups, formations, player ratings and events, shot
  coordinates with xG/xGOT, team colors and crests.

Verified live Nov 9, 2026 (keyless, HTTP 200, from two machines):
- GET https://www.fotmob.com/api/data/matches?date=YYYYMMDD
- GET https://www.fotmob.com/api/data/matchDetails?matchId=<id>
  Sample (Arsenal vs Crystal Palace, Oct 26, 2025, matchId 4813456)
  returned content.lineup (formations, starters, subs, performance
  rating and events), content.shotmap.shots (x, y, expectedGoals,
  expectedGoalsOnTarget), content.stats, content.playerStats,
  seo.eventJSONLD logos, general.teamColors.
- GET https://www.fotmob.com/api/data/leagues?id=47
- GET https://www.fotmob.com/api/data/playerData?id=737066

## Contract

1. Golden samples first, before any code change: capture the JSON for
   (a) one completed match with lineups, (b) one match with no
   published lineup, (c) one match from each of the other four leagues.
   Save them as test fixtures. Diff every field the current route
   consumes against the JSON. Any consumed field missing from JSON
   gets logged in the report, not silently dropped.
2. New client path uses matchDetails (and leagues or matches for
   fixture resolution instead of the league page scrape). Same public
   functions and return shapes the route uses today, so the route and
   frontend do not change.
3. The `__NEXT_DATA__` scrape stays in the tree as a fallback behind
   the new client (JSON failure or missing lineup falls back once),
   clearly marked fallback. Do not delete it in this pass.
4. Response contract is frozen: same JSON keys, same null handling for
   unavailable lineups and empty shot lists, same error behavior.
   Existing backend tests pass, plus new tests on the golden fixtures
   (completed match, no-lineup match, empty shotmap).
5. Do not touch in this pass: player profiles and the FotMob vs
   API-Football ID mapping, standings, fixtures horizon, Elo. Those
   are separate follow-ups from the same audit.
6. Honesty rules: FotMob /api/data/ is still an unofficial endpoint.
   Say so in the client docstring and the report. No claim that it is
   more stable than the scrape until it has run; the win claimed is
   only: no dependence on page markup.

## Deliverable

Report back: field-diff table (consumed field, JSON path, present or
missing), tests run and results, which fixtures were captured, any
field that had to fall back, and the exact diff summary. No commit;
leave the change staged in the working tree for Ray's review.
