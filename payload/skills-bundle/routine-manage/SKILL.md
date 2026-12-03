---
name: routine-manage
display_name: 생활 루틴
description: >-
  Create, edit, list, pause, resume or retire recurring routines, inspect their occurrences, adherence or health, and
  adjust cadence or timing when this is the owner's intent. Entry depends on recurring-action intent and current
  routine/management state, including office/home work patterns and supplement schedules. An explicit wish to start
  using routines with no routine definition yet enters this skill’s register lane (manage-set routine on, then
  capture-readback routine), rather than a generic completion-log question. Register uses cadence parsing, metadata
  inference, notification question and question-form confirmation; edits distinguish a rule change from a
  single-occurrence exception. Writes through kit_life.sh routine verbs only (SoT=sqlite; mirror rides the outbox).
  Final output remains the registration echo with this week's occurrence dates. NOT a one-off task/appointment/stay
  (schedule-log), nor domain workout prescription.
owner_command:
  group: kit_life
  order: 30
  name:
    ko: 루틴 관리
    en: Manage routines
---
Owner language: read i18n/ko.md (section "SKILL.md") before matching or speaking; ko today.

Before answering about food, timing or the rest of today, run
`"${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh" day-now` and use its local clock,
day type, logged meals, next eating occasion and remaining blocks. Never ask
which meal when day-now answers it; an afternoon food request after logged
lunch targets dinner unless the owner explicitly says otherwise. Never infer
attendees from a title; use only stored people/groups. Historical or explicitly
dated requests keep their stated date and meal; day-now supplies current context.


# routine-manage -- recurring routine register / edit / retire

Own the routine_def lifecycle conversation (DGN-240). every write =
`kit_life.sh routine <verb>`; never write event rows or DB by hand, never
create GCal/GTasks entries (outbox owns the mirror). Tier: BEST-EFFORT.
Cadence strings + notify mapping: read reference/cadence-notify.md when
parsing a cadence or a notify answer. Owner reports a task/routine done in chat, or sends any evidence of an activity done today (a photo, a sheet, a record just captured): read reference/completion-chat.md (`task-done-today` with that evidence first). A start-card button tap (postpone / get help / done / cancel buttons, or a snooze choice; ko labels: i18n/ko.md "SKILL.md"): read reference/start-card.md (`start-tap` first).

## register

On intent to start routine management, register, schedule or be reminded:
`kit_life.sh manage-state routine` (MANAGE<TAB>routine<TAB>on|off<TAB>reason),
then `kit_life.sh manage-set routine on` and `capture-readback routine`, then
steps below; existing routine facts are not asked again. A habit merely stated is recorded by the core-log routine
adapter (`.claude/skills-bundle/core-log/reference/routine.md`) and is
not registered; registering it later starts from `kit_life.sh
capture-readback routine` (its habit rows), never re-asking them.

0. kind, three-way:
   - HEALTH (fitness / workout / gym / diet / meal-plan / nutrition) and the
     estate mounts a health-trainer module -> NOT this skill's. do not write
     it here, do not send the user to that agent. relay the utterance per
     `database/crew-agents.md` "lane-edge rule" (test the relay, check
     "handoff lane status"; slug = health peer's mailbox slug = lowercase
     basename of matching `HANDOFF_PEER_*` root in config/agent.conf), then
     say only that it was handed over, and STOP. send fails -> say the
     handover failed, stop. lane down -> say it is the health peer's and the
     handover path is not available here, stop. never `decision.notice` (it
     only lands in a log). no health module mounted -> proceed normally.
   - STAY (presence): subject names a place the user occupies for the span
     (registered place, or plainly location-shaped: ko words for company, home, office, parents' home; see i18n/ko.md "SKILL.md"; a
     trip destination) -> presence, NO question (the ko "company routine" example = this).
   - ACTION (task): a thing to do at a time (default for activities).
   - ANYWHERE action (app lesson, podcast, vocab, reading -- needs no
     place, fits in a ride): offer the ride, no internals ->
     reference/cadence-notify.md "ride=travel".
   - genuinely unclear -> ask with examples on BOTH sides ("stay-at-a-place
     routine like company / remote work / trip (ko words: i18n/ko.md "SKILL.md"), or thing-to-do routine like workout / medication /
     study?"), never "being at a place vs doing something".
1. cadence -> reference/cadence-notify.md. unparseable -> ONE clarify
   question with the 2 nearest readings. recurring owner item = `routine
   add` only; NEVER a hand plist/cron/push script (ref "recurring = routine").
2. meta, NO interrogation:
   - area: pass `area=<name>` only when it exactly matches an existing area
     (verb errors with the ko "no area" message, i18n/ko.md "SKILL.md", otherwise); unsure -> omit.
   - project: `project=<id|title>` only when confident; else omit.
   - purpose: goal phrase from utterance/context; none -> ride the confirm.
   unresolved after confirm -> register NULL; retro backfills.
3. confirm = ONE question total, notify included: restate what the user
   said, ask what you inferred, always state the notify default (or echo
   theirs) and invite adjustment.
4. write after OK:
   `kit_life.sh routine add "<title>" "<cadence>" time=HH:MM duration=N area=<name> project=<title> purpose="<one line>" ask=1 [until=<event words|YYYY-MM-DD|+Nd|+Nw|+Nm|open>] [notify=...]`
   - `ask=1` always; settle the end this turn: event -> `until=<words>`, date/length -> `until=...`, nothing said -> relay `END_ASK` question + buttons, tap -> re-run; never invent an end. `ROUTINE_CLASH` line said as written, appointment never moved. `RETIRE_ASK` relayed with its buttons. Read reference/ends-and-clashes.md before any routine add/update.
   - anywhere action, ride accepted: `routine add "<title>" "<cadence>"
     duration=N ride=travel fallback=HH:MM` (no `time=`, no notify
     question). reply from the `RIDE` lines.
   - `EXISTS n` (exit 3) = same-title active routine -> show it, ONE
     question: modify existing or `--new`.
   - success prints materialized dates -> reply with THIS WEEK's dates.
   - today included for all_day, and for timed only if the time is ahead
     (engine rule).

Presence (STAY) instead of steps 2-4:
- place required (utterance, else ask). `place-resolve` it; NEAR_MATCH ->
  ask its ASK line (yes -> `near-match-accept place <ref> "<name>"`, use that
  place; no -> `near-match-refuse ...`, then as ABSENT); ABSENT ->
  place-manage (address at most once, never minutes first). known place ->
  never re-ask. `routine-add ... place=` / `presence-add` answering
  NEAR_MATCH (exit 5) -> same question, then re-run.
- daytime stay (company / remote work, the common case): ASK hours (the ko "from what time to what time?" question, i18n/ko.md "SKILL.md")
  -> timed, `duration` = end - start minutes (09:00-18:00 -> 540).
  overnight (trip / parents' home across nights; ko words in i18n/ko.md "SKILL.md") -> all_day dates. recurring
  workplace/home stay defaults to daytime-timed.
- no notify question (presence carries no alerts). confirm = place +
  cadence + hours.
- `kit_life.sh routine add "<title>" "<cadence>" kind=presence place=<name> time=HH:MM duration=<min> ask=1`
  or all_day: `... kind=presence place=<name> [start=YYYY-MM-DD] [end=YYYY-MM-DD]`.
- reply with this week's stay dates.
- appointment-shaped routine -> verb refuses; say so, offer a plain
  repeating appointment discussion.

## edit (ask which when ambiguous, 1 question)

- this instance only: find its ulid with `kit_life.sh event-window` ->
  `kit_life.sh routine exception <event_ulid> date=YYYY-MM-DD` (date-only
  move, keeps shape) | `start_at=... end_at=...` | `title=` / `note=`.
- rule change: `kit_life.sh routine update <def_ulid> time=07:00 [effective_from=YYYY-MM-DD]`.
  conversation edit -> omit effective_from (today). retro decision -> next Monday.
- routine alerts: `routine update <def_ulid> notify=silent|start_only|<lead-min>`
  (empty = default). engine re-stamps only roller-made, non-exception future
  instances; hand-moved ones (rec_exception=1): list via `event-window
  <today> <+28d>`, apply `event-notify <event_ulid> <policy>` each.
- one instance's alert: `kit_life.sh event-notify <event_ulid> silent|default|start_only|<lead-min>|''`
  (works on one-off tasks and appointments too).

## lifecycle

- `routine pause <def_ulid>` (future instances withdrawn) /
  `routine resume <def_ulid>` (window refreshed, re-materialized).
- `routine retire <def_ulid>`: cancels ALL future occurrences incl.
  hand-moved. confirm first (undo = re-register).

## query

- `routine list [active|paused|retired]` -> `id ulid title cadence
  schedule[:time] status retro_skip`. `retro_skip=1` = retro never asks;
  NOT paused, not a lifecycle state. the retro owns that flag.
- `routine show <def_ulid>` (KEY=VALUE incl. notify_policy, notify_lead_min, retro_skip;
  a ride routine adds placement/fallback_at and RIDE lines).
- `routine health [window=28]` -> JSON done/missed/skipped/rate/anomaly.
  ad-hoc asks get a short human summary, never raw JSON.
