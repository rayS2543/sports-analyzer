# Sports Analyzer: deslopify the UI (redo, CX pass 2)

## Lane assignment: AG, with guardrails

This job runs on AG (Antigravity, Gemini pool). CC is NOT
to be used for any part of it: CC usage is precious and
Ray is saving it for other work, so this job must cost
zero CC tokens.

AG's record on design work is the reason for these rules
(hub, Oct 27-28, 2026: invented styling in a private render
harness, dark-slab and glow drift, renders shipped that did
not match the real app). They are not optional:

- Phase 1 target renders are built IN THE ACTUAL APP: real
  components, real routes, the real dev server, fixture data
  where data is missing, screenshotted from the running app.
  No standalone mock harness, no invented component styles,
  no design-tool exports.
- Composition over locked tokens only. The tokens in this
  brief are the entire color / type / spacing / radius
  system. Introducing any value not in DESIGN.md is an
  automatic fail, and AG must self-report it, not hide it.
- Phase 1 is a HARD STOP. AG does not begin phase 2 on its
  own judgment that the target is "close enough." Only
  Ray's explicit yes after seeing the target starts code
  beyond the target screen.
- If a phase 2 screenshot loop misses the approved target
  twice on the same surface, STOP: write what differs and
  park the lane. Do not invent a third direction.

## Why this job exists, in Ray's words

CX already ran a redesign pass on this app. The result is the
current Matches page, and Ray's verdict on it, verbatim:

> "its just so nothing"
> "AI slop sites always have the same kinda text"
> "how do we deslopify the sports analyzer and straydar"

That screenshot is the ANTI-TARGET. Before changing anything,
run the app, screenshot the current Matches page at 1440px,
and grade it against this failure list. A result that resembles
it in spirit, even with different colors, is a failed pass:

- ~60% of the viewport is empty light-gray field
- Oversized white rounded cards holding tiny information
  (a 2-team table, a 1-result "recent results" card)
- No team crests, no team/league color, no identity: plain-text
  team names in blank slots
- Generic sans, generic labels ("Today's games"), the same
  navigation label repeated in sidebar, top bar, and page
- The only strong element, the Elo split bar in Match Tips,
  is buried at the bottom of the page

## The direction (locked, do not reinterpret)

Style: DATA-DENSE DASHBOARD with sports identity. Reference
language: Linear's in-app density and IBM Carbon's flatness
(borders and surface steps, not shadows), applied to football
data. This is a tool a fan checks many times a day. It should
feel like a scores product, not a marketing page and not an
admin template.

First screen question, answered at the top: "What is live,
what finished, and what does the model think happens next?"
Above the fold, before any table: a model strip carrying the
app's real, backtested numbers, in the app's own words:
48.7% overall accuracy, 64.9% on decisive matches, vs 42.0%
for always picking the home team, 1,752 matches backtested
(2024-25, five leagues). These numbers are the identity.
Do not invent any other statistic.

## Tokens (write them into DESIGN.md in the repo root, phase 1)

- One accent hue, used for actions and active states only.
  All other color is semantic: red = live, and the Elo split
  colors (home / draw / away) on prediction bars.
- Team and league color enters ONLY through real crests and
  league marks the data source already returns. If the data
  has no crest for a team, leave a text monogram in a fixed
  slot and log it. Never draw fake crests or colored circles
  pretending to be them.
- Type: one sans for UI, one mono for all numbers, scores,
  and stats. Tabular numerals everywhere numbers change.
  Body 13-14px in-app, headings 14-20px.
- Spacing on a 4px scale only. Radius 6px, pills only for
  league filter chips and avatars/marks.
- Density targets: match/table rows 36-40px, full league
  table (every team the standings data has, not two), a
  fixtures/results list that fills its column, all five
  leagues (La Liga, Premier League, Serie A, Bundesliga,
  Ligue 1) plus Champions League where data exists.
- Motion: 120ms ease-out max, no bounce, no decorative
  animation. Live scores update without a spinner taking
  over the page.

## Signature element

The Elo split bar becomes the system's visual language:
every match row (live, finished, upcoming) carries the
home/draw/away probability bar with percentages, so the
model's opinion is visible at a glance everywhere, not
only in a tips card. Finished matches show the bar next
to the actual result, so the model visibly grades itself.

## Bans

No gradients, no glass, no glow, no oversized cards, no
empty hero space, no stock/abstract imagery, no emoji as
icons (one icon library, 16px, 1.5 stroke), no color that
does not mean something, no placeholder-grade copy.

## Copy protection (all UI text)

Write copy plain and specific. Banned: delve, unlock,
elevate, empower, seamless, robust, leverage, showcase,
transformative, revolutionize, effortlessly, cutting-edge,
game-changer, "transform your workflow", "unlock the power
of", "in today's fast-paced world", "supercharge".
Banned shapes: "not just X, but Y", rule-of-three padding,
feature triplets with identical sentence structure, uniform
sentence lengths. Specificity rule: every label and line
must contain a real number, a named team/league, or a
specific action. Swap test: if a sentence still works with
a different sport swapped in, rewrite it. Before finishing,
scan your own copy for the banned list and report the count.
Zero is the only pass.

## Process and gates

- Phase 1: DESIGN.md (style name, the tokens above, bans,
  component rules) plus a target render of the redesigned
  Matches page only. PARK. Ray gives a yes/no on the target
  before any other page is touched. This gate is the job's
  whole point: CX's last pass skipped it and shipped the
  anti-target.
- Phase 2 (after Ray's yes): implement the Matches page to
  the target. Screenshot loop: run it, screenshot at 1440 /
  768 / 375, list the 5 biggest differences from the target,
  fix, re-screenshot. Max 3 loops, then report what still
  differs and why.
- Phase 3: roll the same system to Elo, Your News, and VAR
  pages. No new surface styles. Reuse the components built
  in phase 2.
- Self-grade against this brief before reporting done:
  density targets met, full table, crests real or logged,
  copy scan = 0, no invented stats, screenshots attached.
- This lane runs IN PARALLEL with the Straydar deslop lane
  (separate repo, no shared files). Do not wait for it.
- Keep all existing data behavior working: the FotMob JSON
  client and its scrape fallback are data plumbing, not
  design surface. Tests must stay green.
- Final step, mandatory: run
  ~/Desktop/agent-hub-archive/fleet_state.sh before you finish.
