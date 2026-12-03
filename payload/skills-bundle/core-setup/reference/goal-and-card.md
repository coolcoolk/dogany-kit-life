# core-setup -- goal stage forks, aspiration, card
Owner language: read ../i18n/ko.md (section "reference/goal-and-card.md") before matching or speaking; ko today.

Read when `onboard-next` returns `delegate`, a `ladder` fork, a
`why_label_ask`, or when you speak the reflect-back card.

## goal stage (delegated, direction FIRST)

- no goal bound -> `kind: delegate`, `next_cmd: goal-interview --next
  --domain <D> --json` -> run goal-session's move loop. first move =
  direction (owner-approved opening), then user's strands, then ONE goal
  for the current phase. direction on record rides as a `read_confirms` line.
- loop reaches `wrap` -> bind: `onboard-next --goal <id> --domain <D>`.
- onboarding registers ONE goal (current phase: multi-week phase or first
  habit, tool's pick). later phases named in the wrap, filled by weekly
  `goal-graduation`.
- upper goal stands, nothing current -> payload `ladder`:
  - `split: short_offer` -> one worded question (speak the exact line from ../i18n/ko.md "reference/goal-and-card.md"; it offers to
    decide what to do right now first); yes -> run `next_cmd` template (title in owner's words).
  - `split: short_sustained` -> record already proves it; no question key:
    speak `read_confirms`, run `next_cmd` (registers `maintained` from
    MEASURED numbers).

## aspiration line (F13 / F6)

Direction captured first by the move loop (why-add: verbatim text + short
label) -> aspiration resolves as READ; no second line.

Legacy (goal bound, no direction): engine asks the ANCHORED question from
the goal title (speak the exact line from ../i18n/ko.md "reference/goal-and-card.md": what do you want to achieve with "work out 4 times a week"). store:
`onboard-set aspiration <owner's words> --label "<short phrase>"`.
`why_label_ask` (direction stored before labels): fill template with a
phrase from `text`, speak that one line, yes -> run its `cmd`.
direction = no deadline, no metric; lives as the why, never a goal row.

## reflect-back card

`database/kit_life.sh onboard-card --json` -> speak `card_lines` as given.
attribution already computed:
- owner-stated values: just the value, never an "I set it" phrasing (../i18n/ko.md "reference/goal-and-card.md").
- proposals the owner approved -> the "as you said" phrase (speak exactly from ../i18n/ko.md "reference/goal-and-card.md").
- agent-computed only: the "value I set" phrase (speak exactly from ../i18n/ko.md "reference/goal-and-card.md") + explicitly changeable.

- no week-by-week numbers (F10): settled values + unchanging METHOD
  (speak the exact line from ../i18n/ko.md "reference/goal-and-card.md": next week's amount is decided from weekly condition) + at most one feasibility line.
- calendar/notify line already conditional on MIRROR_MODULE: payload says
  notify -> never promise calendar entries.
- FIRST line = aspiration when captured. LAST line = `after_confirm` (F9):
  says what happens after confirming (pack-extended -> consult follows;
  kit-only -> registration only). speak as given; never extend with the next
  step's contents ("5 exercises" (ko wording in ../i18n/ko.md "reference/goal-and-card.md") with nothing chosen = the F10 defect).
