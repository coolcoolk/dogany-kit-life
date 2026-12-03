# weekly retro -- weaving mode + recommendation gate
Owner language: read ../i18n/ko.md (section "reference/weaving.md") before matching or speaking; ko today.

Read when zero goals survive mode detection (whole session weaves), or when
the weekly-review pending marker carries a recommendation block.

Purpose: surface and connect missed week fragments. no goal compare, no
forced goal creation.

## W1 -- anchor (react-not-recall)

One concrete fragment (done task titles, appointments, episode clusters) +
one question. no blank "how did you spend your week?" (ko line in ../i18n/ko.md "reference/weaving.md").
e.g. (ko example line in ../i18n/ko.md "reference/weaving.md": saw you had the scallion cream pasta last week; did you make it yourself?)

W1-1 episode slot: strong-signal clusters already made silently by
episode-log; weak hints unfold here: show the ko "these tie together" line (speak the exact line from ../i18n/ko.md "reference/weaving.md"), let user react.
corrections = delta (reconcile-before-write). merge/split/enrich -> episode-session.

## W2 -- connect fragments

Link by pattern/context. emergent observation -> `hypothesis-add` weak
prior. never assert. tone: the ko "I see a pattern, is that right?" line (../i18n/ko.md "reference/weaving.md")

## W3 -- next-week briefing + placement (owner 2026-08-22 Q4)

Weaving mode DOES place. zero goals still -> short briefing (what is on next
week's calendar) + ONE concrete recommendation from the week's fragments,
placed per reflection.md Step 4 (marker + `--at`). steady state, nothing
derived -> explicit zero-placement close, briefing still given.

## W4 -- recommendation gate (owner 2026-08-22 Q4)

- trigger = EVIDENCE (repeated signal in owner's own fragments that week),
  never the calendar. no signal -> no recommendation (correct outcome).
- cap ONE per retro, combined with level-up / promotion. strongest only.
- declined item never resurfaces.
- SKILL never originates one. `routines/weekly-review.sh` ->
  `.claude/skills/mint-agent/scripts/weekly_eval.py` ->
  `config/minting-state.json` (`recommendations` / `declines`) computes it
  and prints AT MOST one block. render verbatim if present; silent if absent.
  no second path.
- ask-weight ladder (not equivalent):
  1. module / pack intro (lightest): the ko "there is a household-ledger module" line (speak the exact line from ../i18n/ko.md "reference/weaving.md"). repeated signal enough,
     only inside the retro block it was computed for; recorded rows alone never earn an intro
     and a capture reply never carries one.
     kit_life 2.x: never introduce or offer the household ledger on your own, here or anywhere else; the owner
     asking for it is the only entry.
  2. dedicated-agent mint (middle): needs weekly_eval thresholds.
  3. consult offer (heaviest, ~30 min of owner attention): needs a visibly
     stuck decision AND lighter rungs taken or declined. never present as
     same size as a module intro.

Promotion hook (rare): clear direction + behavior corroboration -> ONE offer
the ko "shall we go properly now?" line (speak the exact line from ../i18n/ko.md "reference/weaving.md"). counts against the one-per-retro cap.
