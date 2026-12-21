# Sports Analyzer deslop: capture, grade, minor-fix (CC lane)

## Lane and scope

This runs on CC, solo in this repo. It supersedes the CX
capture prompt for the same job
(SPORTS_DESLOP_TARGET_SHOT_CX_PROMPT.md, do not run that
one). Ray moved this lane to CC because the real question
is whether AG's build is any good, and if it is close but
off, CC can fix it in the same session instead of a second
round trip.

Context: AG ran phase 1 of SPORTS_ANALYZER_DESLOP_PROMPT.md
overnight Nov 9-10, 2026. It wrote a DESIGN.md that Muse
graded faithful to the brief, and it built code (new
ModelStrip.jsx, EloSplitBar.jsx, TeamBadge.jsx; restyled
MatchesTable, StandingsTable, Dashboard, PredictionsPanel,
TodayGames; tailwind config and interface.css, ~12:12-12:47
AM PT). What it never did: save a single target screenshot.
The phase 1 gate has no artifact. This job produces it,
grades it, and repairs small misses. It does not redesign.

## Job

1. Read DESIGN.md in the repo root and the anti-target
   failure list in SPORTS_ANALYZER_DESLOP_PROMPT.md (the
   "its just so nothing" screenshot: ~60% empty gray field,
   2-team table, 1-result card, no crests, Elo bar buried).
2. Run the app the way a user would (dev server, real
   routes, real data where the app can fetch it; fixture
   data only where a fetch genuinely fails, and say which).
3. Screenshot the Matches page at 1440, 768, and 375 into
   docs/target-renders/ as target-matches-1440.png,
   target-matches-768.png, target-matches-375.png. Wait for
   the page to fully settle before each shot. Open every
   saved PNG and confirm the full page is visible, nothing
   clipped, mid-animation, or blank. A screenshot you have
   not looked at does not count as saved.
4. Grade the 1440 shot against DESIGN.md and the
   anti-target list, line by line, in
   docs/target-renders/TARGET_GRADE.md:
   - model strip above the fold with the real numbers
     (48.7 / 64.9 / 42.0 / 1,752), nothing invented
   - Elo split bar on match rows, not only in a tips card
   - full standings (all teams the data has), dense rows
     in the 36-40px band
   - crests real, or monogram slots logged; no fake crests
   - no empty gray void, no oversized cards
   - copy scan: banned list from the brief, count only
   - every component AG changed beyond the Matches target
     screen, listed, graded against DESIGN.md tokens
5. Minor-fix allowance: where the grade fails on a
   token-level miss (spacing, radius, a color value off
   DESIGN.md, density off the band, a crest slot or
   monogram wrong), fix it in the same pass, re-screenshot
   the affected widths, and note each fix in
   TARGET_GRADE.md with before/after. Tokens come from
   DESIGN.md only; introducing a new color, font, radius,
   or shadow is not a minor fix.
6. Hard park: if a failure is structural (layout direction
   wrong, a surface needs rebuilding, the data cannot
   support the design), STOP. Write it in TARGET_GRADE.md
   as a redesign finding for Ray's decision. Do not start
   a redesign, do not roll the system out to new pages,
   and do not delete AG's work to start over.
7. Keep tests green; if a minor fix breaks a test, the fix
   is wrong, revert that fix and log it.
8. End with the grade summary in your final message (pass /
   fail / cannot verify per line, fixes made, anything
   parked for Ray), then run
   ~/Desktop/agent-hub-archive/fleet_state.sh as the last
   step.

This lane runs in parallel with the Straydar dedup
re-render on CX. Separate repos, no shared files.
