# daily retro -- message form (owner-approved 2026-09-21)
Owner language: read ../i18n/ko.md (section "reference/daily-form.md") before matching or speaking; ko today.

For walk kind `experience`, read [experiences.md](experiences.md) first.
The lived-day list and missing-field queue own those rows; calendar recap
rules below apply only to the remaining calendar items.

Read when composing any daily-lane message (stages 2-4).
Examples = DEFAULT preset illustration. Copy source = i18n bundle, not this file.

## Bind the session date before any daily read

The `[daily-retro]` UserPromptSubmit context or `start-tap` result owns
`retro_date=D` and `tomorrow=D+1`. Keep these through every turn and close.
All `<today>` / "today" placeholders in the daily SKILL mean D, including
the header, task refreshes, events, facts and disposal answers. The clock
does not choose a card's retro date, even when it is answered next morning.

Without that context, run `retro-start "<exact action or full bridge reply
context>"`. It accepts `retro:daily:YYYY-MM-DD`, the dated callback metadata,
or a typed reply whose bridge context quotes the daily card. Pass the full
reply context, including the original card, not just the ko "start retro" button text (../i18n/ko.md "reference/daily-form.md"). `ASK_DATE`
means ask once which date; never silently substitute the current day.
For an unbound request, interpret the owner intent and resolve the requested day,
then run `retro-start --date YYYY-MM-DD`. Code never matches a retro start phrase. Weekly entry remains
the weekly lane; never bind a weekly card as daily.

Use the returned `commands`: `day-record-summary D`, `task-find D`,
`task-read D`, `task-overdue --before D` and `retro-items D`. D11 is D's
still-todo tasks plus the two oldest tasks strictly before D, deduplicated
by id. Exclude the session's own retro task. Refresh the same D before
each question; skip settled rows. Do not use unbounded `task-overdue` for
a dated session, since it defaults to the current day.

For example, the 10/21 card answered at 2026-10-22 11:12 KST opens
the typed ko "daily retro" date form, 10/21 + weekday (../i18n/ko.md "reference/daily-form.md"), reads 10/21 tasks/events and the 10/20 carry;
`tomorrow=2026-10-22`. A 10/22 20:00 task belongs only in that tomorrow
preview, never the 10/21 leftover questions. On a past-day done answer,
use `task-done <the displayed id>`, never `task-done-today` (which resolves
today's occurrence). the ko "tomorrow" button uses `task-reschedule <id> D+1`, not clock+1.
The close reads `appt-find D+1` and `task-read D+1`; reader failure still
prevents a complete close. Ordinary same-day and routine-skip rules remain.
Read and display D+1's schedule only at stage 4, including dashboard
children. Stages 2-3 list D's tasks/events and older carry only; an answered
10/21 card must not open by listing the not-yet-happened 10/22 rehearsal.

## copy and layout keys (D13 / D21)

Resolution order = `kit_life.py._i18n` (DGN-1789): the framework's
`routines/lib/i18n_lookup.py` merged_bundle (kit layers
`config/packs/<id>.i18n.<lang>.json` in dependency order > framework default
`config/i18n/<lang>.json`); old framework without that helper: kit copy
`service/kit_life/i18n/<lang>.json` > `config/i18n/<lang>.json`. `AGENT_LANG`
first, `en` fallback. Kit keys ship in `config/i18n/<lang>.bundle.json`.

- copy: `retro.daily.*` (title, notices, questions, button labels, summary
  chips, close line).
- layout: `retro.daily.layout.<preset>.<slot>`. preset = `RETRO_DAILY_LAYOUT`
  in `config/agent.conf`, default `default`; missing slot in custom preset ->
  `default`. slots: `dashboard.head|stage|item|count|result`,
  `card.title|attr`, `event_block.head|attr|context`, `list.*`, `opener`.
- shared with morning brief: `schedule.header.today|tomorrow`,
  `schedule.time_range`, `schedule.line.sep` (tomorrow block D27 renders
  from same constants).
- new user-facing sentence -> add a key. never write Korean into skill/script.

## Daily opener replies

The offered card starts with one evidenced visit/event, otherwise the unchecked
count. There is no start button. A reply is already the conversation: do not ask
whether to start or require a start label.
After opening D, read its saved `opener` identity. Interpret an event-opener
answer as that event's reaction; record it with `retro-item-set ID` or
`experience-enrich ID reaction=... verbatim=...` as appropriate, keeping the
owner words. Then resume the same ordered walk; keep its item asks and close gate.
Do not invent an experience from a task or an untyped capture note.
A count opener binds no individual task. Resolve a named task before recording
its disposition; a general reply must not complete an arbitrary task.

With walk items, `entry_mode=automatic`: the sender posts the existing first
step immediately after the card, even when the card has an opener. When
`first_step_sent=true`, act on the answer to that current item and advance it;
do not resend the first step. An empty day remains silent.

## Kit-owned ordered card walk

After binding D, run `database/kit_life.sh retro-walk D open` before
questioning. For an ordinary task card, first relay `current.question` (whether it was done).
Unchecked means unknown. Record a completed answer by id; only if the owner says
it was not done ask the existing disposal question. Keep wait-specific asks.
At disposal, relay `current.options` verbatim as its last line. Its four
labels come from i18n and override the menu example in the top-level skill.
Relay `current` only, in the returned `items` order, including
untimed and module rows. Use each item's `kind` and `id`, never a title
match. Preserve merged `signals` on that item; do not open a second section
for them. For a module row, use the named provider's section only for that
current item. Do not append a separate sweep of unlisted module sections.

After the owner's answer and the usual kit disposition/record verb succeeds,
run `retro-walk D advance KIND ID RESULT` (done, recorded, skipped, deferred,
discussed, or removed). Relay its next `current` and wait for the owner again.
Do not advance an unanswered item, rebuild the list on refresh, or mark a
question complete merely because it was displayed. `remaining=0` permits
stage 4; close with `retro-walk D finish`, which refuses unfinished walks.
Only an explicit owner stop uses `retro-walk D stop "owner words"`; that
preserves all unwalked items. The kit owns selection, dedupe, age, cursor and
close eligibility; this reference only relays its output.

## message anatomy (stages 2, 3)

One message per item, five slots:

```
<dashboard>        blockquote, state panel        (D23 correction)
<stage notice>     one line, first item of the stage only   (D28)
<item card>        bare text, bold title + inline-code attribute lines
<question>         one line, the verb of this turn (D25, D30)
<buttons>          [[OPTIONS: a | b | c]] on its own LAST line, only at
                   disposal / skip positions (bridge/options.py builds the
                   keyboard from labels; no numbered list in body)
```

- hierarchy from FORM: dashboard quoted, item bare. both in one message
  (never an empty shell). buttons same message.
- On the verified HTML whitelist delivery path (routine push / pin), use
  one `<blockquote>...</blockquote>` per item, joined by one newline with
  NO blank line between item blocks, as the life agent's daily pin does. Keep all
  attributes of an item inside its block; section gaps may remain.
- Agent replies use the bridge markdown path: contiguous `> ` lines merge
  into ONE blockquote. Separate adjacent item blocks without blank lines
  require a bridge feature; do not invent HTML markup in agent replies.
  Keep the markdown examples below until that feature is available.
  Text after `> ` is verbatim: two-space child indent survives; type `•`
  literally (`- ` in a quote stays a hyphen).
- inline code only in BARE item cards, never inside a blockquote (D20-correction 4).

## dashboard (D23 correction, D24; ko sample in ../i18n/ko.md "reference/daily-form.md")

```
> **Daily retro** 9/21 (Mon)
> ✓ To-dos
>   ✓ cancel apple tv (done)
>   ✓ compare car insurance (later)
> ▸ Today's schedule 1/3
>   ▸ work
>   · dental checkup
>   · jazz room
> · Tomorrow's schedule
>   · 09:00 - 18:00 work
>   · 19:00 - 21:00 dinner with Hana
```

- glyphs: `✓` done / `▸` in progress / `·` upcoming.
- stages expand D's children, upcoming included; expand tomorrow's children
  only at stage 4. no-material stage = no row (D7).
- count on IN-PROGRESS stage only, `this round / total` (ko labels in ../i18n/ko.md "reference/daily-form.md"): `▸ To-dos 1/2 (total 6)`
  when D11 compressed backlog. finished stage: no count.
- child line records the CHOICE (`(done)`, `(later)`, `(record)`, `(skip)`; ko forms in ../i18n/ko.md "reference/daily-form.md").
- schedule children carry time: `work: 09:00 - 18:00`.
- shown from stage 2; redrawn on STAGE change only, not between items.
- no column alignment; `item (result)` inline.

## stage 2 card

```
Checking to-dos first.

**Compare car insurance**
`9/18 (Fri) (3 days overdue)`

How shall we handle it?
[[OPTIONS: done | tomorrow | unschedule | delete]]  (English gloss; speak the exact labels from ../i18n/ko.md "reference/daily-form.md")
```

- today's item: NO date line (D23), but always show a stored timed task's
  local start-end clock. attribute line only when there is something to say.
- no UI guidance line ("choose a button or tell me directly", ko line in ../i18n/ko.md "reference/daily-form.md"): D17 attaches it
  only to turns whose buttons do NOT cover the answer; daily flow has none.

## undated block (stage 1)

- Stage 1 may carry a undated to-dos heading (ko, ../i18n/ko.md "reference/daily-form.md") block: loose undated to-dos
  (`-> <project>?` = unconfirmed guess, never state it as fact) and one
  project step stalled > 3 days as `<project>: <step> (day N, ko form in ../i18n/ko.md "reference/daily-form.md")`.
- offer each for a date in the retro conversation (today / tomorrow / a day,
  or drop); never list them again under overdue/today.

## stage 3: event block (list of several events)

Each event = ONE blockquote, attributes = `•` bullets inside (D20-correction/correction 4):

```
> **Dinner with Hana**
> • 19:00 - 21:00
> • Seongsu
> • Hana
> • Prep items / bag
> It has been 2 weeks since you met last week in Seongsu.
```

- attributes bulleted, memory line bare.
- missing attribute drops its LINE, never the ko "none" word (../i18n/ko.md "reference/daily-form.md") (D18).
- prep items (053) = `sub_event(kind='prep_item')` -> `carry_item` rows,
  never free text (D20 correction 3). `prep-list` already collapsed ("bag" covers
  belt/sheet music). item pulled from bag today shows individually again. check off:
  `prep-set <event> <item> 1`.
- context line ONLY when a record supports it.
- travel time NOT displayed (D20-correction 4); input to stage-4 arrangement only.
- all of one event stays inside its block.

## stage 3: one-at-a-time card (D23 correction)

Read `appt-find <today> --retro` for this walk (and refresh before each
question). It excludes ongoing appointments and stays, including an ended
appointment extended by a same-place stay. Do not ask about or settle an
excluded item. Unanswered overnight visits return on their ending day;
the actual appointment and stay times remain unchanged. Tomorrow's preview
still uses ordinary `appt-find <tomorrow>`.

```
Checking today's schedule.

**Dental checkup**
`19:00 - 20:00`
`Seongsu`

Anything you remember from the dentist?
```

- question always names its subject (D30). one sentence fits every event
  kind: no per-kind wording, no mood buttons (D19).
- routine event: `[[OPTIONS: type it | skip this time | always skip this routine]]` (English gloss; speak the exact labels from ../i18n/ko.md "reference/daily-form.md").
- module-typed event may add kind-specific buttons; kitless event = open line.
  ("I put gum treatment on next week's to-dos.", speak the exact ko line from ../i18n/ko.md "reference/daily-form.md")
  keep owner detail in title ("gum treatment (lower side)").

## stage 3: nested item = one card (retro batch, owner 2026-10-09)

Source: `retro-items <today>` (same gate as `appt-find --retro`). An outer
event with things inside it (outing bundle legs, contained_by children,
attached meals, a continuing same-place stay) is ONE item: one list line,
one card, one question with a flow recap of the children in time order
(places/visits/meals, max 4 names, never travel/buffer). Send the item's
`card` verbatim. Answer -> `retro-item-set <item id> "<his line>"`: lands on
the outer and on every child without its own line.

```
Checking today's schedule.

**Jamsil date**
`14:00 - 20:00`
`Seokchon Lake`

How was the Jamsil date? It seems you stopped by a cafe and Momo Restaurant.
Momo Restaurant
[[OPTIONS: again | fine | meh]]  (English gloss; labels in ../i18n/ko.md "reference/daily-form.md")
```

- the rating row exists only when a module that rates its own children
  (dining / place taste, `service/<ns>/retro-child-rating.tsv`) claims one
  child; one row, same message, never its own turn. A tap is that module's
  answer, not the retro line.
- carried item (visit that started on an earlier day, asked on its ending
  day): NOT under the ko "checking today's schedule" opener; its card opens with its own lead:

```
Yesterday's Harin-Jiho housewarming stay ended today, so I am asking now.

**Harin-Jiho housewarming**
`10/8 (Thu) 19:00 - 10/9 (Fri) 09:45`

How was the Harin-Jiho housewarming? It seems you stayed over.
```

## stage 4: one message (D32, D15, D27)

```
> **Daily retro** 9/21 (Mon)
> ✓ To-dos
>   ✓ cancel apple tv (done)
> ✓ Today's schedule
>   ✓ dental checkup (recorded)
>   ✓ work (skipped)
> ▸ Tomorrow's schedule
>   · 09:00 - 18:00 work
>   · 19:00 - 21:00 dinner with Hana

Wrapped up today.
1 to-do done / 1 event recorded / gum treatment registered

📅 Tomorrow's schedule
- 09:00-18:00 work / office
- 19:00-21:00 dinner with Hana / Seongsu / Seoyoung

Dental after work, then straight to the jazz room, so no time for dinner.

If you want to add or change something, tell me. If not, today's retro ends here.
```

- order: dashboard -> summary (today) -> tomorrow list -> arrangement line
  -> close line. NO stage notice here (`retro.daily.stage.tomorrow.notice`
  is not used): the the ko tomorrow-schedule header (../i18n/ko.md "reference/daily-form.md") header already opens the block; a notice
  line above the summary dangles (owner 2026-09-30).
- tomorrow = morning-brief list (D27): `time title / place / person`, one line
  each, no context, no travel time. data: `appt-find <tomorrow>` plus
  `task-read <tomorrow>`, the validated local-day task reader. A failed read
  is not an empty result and cannot produce a complete close. A timed
  item before the morning brief (e.g. 05:00) MUST be listed with its time:
  remind_select drops the standalone night-before ("eve") alert while this
  retro (or the Sunday weekly review) is still to run, so this list is where
  the owner meets it.
- body repeats tomorrow even though dashboard lists it (owner 14:15/14:18:
  dashboard = progress, body = what he judges). accepted.
- summary (D15) = chip keys: completed / later / dropped / recorded / newly added.
- arrangement line (D20): conflict that exists only in the sequence. travel
  time is an input. no collision -> no line.
- NO BUTTONS (D32). retro closes open.
- day-record-summary (interactive start): linked meal stays inside its outer
  event; unlinked meal shown once as a standalone fact. recorded workouts
  same way, no health coaching.
- task-read: stored start/end + local clock; no date line does not hide the
  clock.

## task answers (stage 2)

- done button -> `task-done <id>`
- tomorrow button -> `task-reschedule <id> <tomorrow>`. no time question (D5).
- unschedule button (also a typed "later") -> `task-undate <id>` (dateless backlog; weekly D26 places it).
  never fake with a far date. routine occurrence refuses -> treat as tomorrow or delete.
- delete button -> `task-archive <id>`
- worded answer beats nearest button. A stated clock goes through
  `task-postpone <id> "<owner time text>"`: at 21:18, a typed ko "push to 9:30" request (../i18n/ko.md "reference/daily-form.md")
  means today 21:30; at 07:00 it means today 09:30. ko "tomorrow 9:30" means
  tomorrow 09:30; ko "9:30 pm" means 21:30. Never default a bare clock to
  tomorrow or make a replacement with task-add; move the existing id.
- The third button says the unschedule label (ko, ../i18n/ko.md "reference/daily-form.md"), using `retro.daily.btn.later` (en:
  `Unschedule`), and keeps task-undate behavior. The former ko "later" label
  is a bridge defer word and is dropped from buttons.

An owner-reported arrival or completion resolves an existing wait with
`plan-wait-resolve ID --said "exact owner words"`; select the existing wait id
yourself. The words never select or authorize a wait. For corrections to a
visited stop use `experience-enrich EVENT_ID verbatim=WORDS`; for requested
clock moves use `task-postpone TASK_ID WHEN`. Keep the current retro id/date.

### Correct a retro in session

Use `event-retro-clear` / `event-retro-undo` for one line, or
`retro-item-clear` / `retro-item-undo` for the outer answer and inherited
children. Existing set verbs replace the answer; independent child lines stay.
`retro-walk D back` returns to the last disposed item; `reopen` reactivates a
finished/stopped walk; `undo` reverses the latest cursor transition. These never
post, repeat a provider command, or undo a task/module disposition. Correct that
value using its own module verb too. See verbs.md for guards and readback.

## Morning continuation of unanswered tasks

The morning brief posts its unfinished-task question and localized keyboard
itself. Inspect `morning-tasks D show`; when the prompt hook identifies a
morning answer, run `morning-tasks D answer LABEL` with the issued label.
The kit reuses the task verbs above, moves the "today" choice to D while
preserving the clock and duration, saves the answer, and posts the next item.
Do not repeat the posted question or advance the evening retro for this answer.
An explicit reply to a morning card keeps that identity even after a new
evening walk starts; otherwise the new evening walk owns its task labels.
