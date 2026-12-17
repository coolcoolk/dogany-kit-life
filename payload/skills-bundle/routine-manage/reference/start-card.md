# Lead/start-card taps (postpone / get help / done / cancel; ko labels: i18n/ko.md "reference/start-card.md")
Owner language: read ../i18n/ko.md (section "reference/start-card.md") before matching or speaking; ko today.

`ASK_TIME`: the entire reply is the returned `question`, exactly as printed.
No acknowledgement, examples, or paraphrase. For Korean: the agent speaks the exact ko "when to postpone to?" line from i18n/ko.md "reference/start-card.md".
On the next answer parse the time and follow the command in `next`.

Read when the owner's message is exactly one lead/start-card button text: postpone,
get help, done, cancel, clock-labeled snooze choices, say-it-in-words, completion-time
choices
(en: Snooze, Help me start, Done, Cancel, In 30 min, In 1 hour, Tomorrow, Say when).

The kit posts every task/routine start reminder itself (the ko "task start" header, i18n/ko.md "reference/start-card.md" /
"<title> <dur>") with four buttons: [postpone] [get help] [done] [cancel] (ko labels). A tap arrives
as the button's text. The same plain task/routine lead alert (for example,
the ko "task 30 minutes before" header (i18n/ko.md) plus the existing title/time/place body) has
[postpone] [done] [cancel] (ko labels). Both cards use the same tap verb.

Main and lead buttons stack vertically, one button per row in the listed order.
Snooze choices also use one button per row so their full clock labels stay visible.

FIRST, before anything else:

`kit_life.sh start-tap "<that text, verbatim>"`

The kit finds the tapped card (the bubble the owner tapped), applies the tap
to exactly that occurrence once and edits the card itself. A lead "done" (ko label) settles
the task early; a lead "postpone" opens the same snooze choices; a lead "cancel" cancels this
occurrence exactly like the start card's "cancel" (ko labels: i18n/ko.md "reference/start-card.md"). Any of these taps suppresses
the original start alert (including while choices are open). A rescheduled
occurrence gets its own alerts at its new time. If the lead is untapped, the
start card posts normally and removes the lead's buttons, keeping its text.
Read `status`:

- `SESSION_OPEN` -> keep the workout task open and continue workout-session
  using `next`. Close the session before completing its task. The card's
  Done button remains available; do not claim completion or retry it now.
- `AWAITING_DONE_TIME` -> relay only the returned question CARD block and
  its final options marker, exactly once. Follow the Late Done rule below.
- `DONE` / `DONE_TIME` / `CANCELLED` / `SNOOZED` with a CARD block
  after the JSON line (state + time-block card) -> relay the returned card exactly once, verbatim, as
  your whole reply (no `NO_PUSH`, no success line of your own, never the
  CARD_* marker lines). The bubble was edited in place as before.
- `CANCELLED` / `DONE` (no CARD block) / `ALREADY_DONE` / `CHOOSING` / `SNOOZED` / `SPENT` -> the card
  already shows the result (the ko done state, the snooze choices, the ko postponed-to-<when> line; i18n/ko.md "reference/start-card.md").
  Reply exactly `NO_PUSH` and nothing else (the bridge's silent reply):
  no confirmation line, no placeholder such as the ko "(no output)" / "(no response)" (i18n/ko.md "reference/start-card.md"),
  no [[OPTIONS]]. Never call task-done / task-reschedule yourself for the
  same tap.
- `HELP` -> reply with ONE concrete first action only, in one message that
  names the item (`task.title`: the card may be far up the chat), by `type`:
  - `habit` (routine / recurring): shrink it to the smallest start, e.g.
    the ko example line from i18n/ko.md "reference/start-card.md" (open the app, just one lesson today, 5 minutes).
  - `prepared` (note / place / links on file): surface them so it can be
    done now (the link itself, the note line, the place).
  - `vague`: split off one first step.
  No reasons asked, no lecture, no list, no [[OPTIONS]]. The card keeps its
  postpone / done / cancel buttons (ko labels: i18n/ko.md "reference/start-card.md").
- `RETRY` -> say in one line it did not go through; nothing was changed.
- `NO_CARD` -> not a card tap: handle the message as ordinary chat (a typed
  the ko "done" label is the chat completion path, reference/completion-chat.md).

## Owner update (2026-10-18)

Clock-labeled choices replace the old evening/later buttons. Daily routines:
30m / 1h / 2h, only within today, plus the say-it-in-words button (ko label: i18n/ko.md "reference/start-card.md"). Other routines offer
[tomorrow HH:MM] (ko label) only if their next occurrence is after tomorrow. One-off tasks:
30m / 1h / tomorrow plus the say-it-in-words button. Every gap shows `gap · HH:MM`.
Snooze presets never skip a day or move a daily routine to tomorrow.
The separate cancel button (ko label) skips only the tapped occurrence.

`ASK_TIME`: ask `question` verbatim (the ko "when to postpone to?" line, i18n/ko.md "reference/start-card.md"). Parse the next
owner answer against returned `now` and `timezone`; resolve ambiguity with
one question. Then `start-tap "<answer>" --message-id <returned message_id>
--at YYYY-MM-DDTHH:MM`. Use the date/time the owner means, preserving duration
and the recurrence rule. Every successful snooze edits the card to
the ko postponed-until HH:MM line (i18n/ko.md) with no buttons, regardless of how many times the item was postponed. Old ko shorten / move / drop buttons (match i18n/ko.md "reference/start-card.md")
(Shorten it? / Move it? / Drop it?) taps return `SPENT`: reply exactly
`NO_PUSH`; do not change the item or send a message.

Late Done (strictly more than 30 minutes after the planned end) returns
`AWAITING_DONE_TIME`. The task is still open: no completion or planned-time
stamp is stored until the owner answers. Relay the returned CARD block and
its final `[[OPTIONS: ...]]` marker exactly once, verbatim, as the whole reply.
The kit owns the question and both labels (owner 2026-11-14 14:07):

the agent speaks the exact ko question from i18n/ko.md "reference/start-card.md" (a routine item, did you just do it?)
buttons: the ko "just did it" and "did it at 9" labels (i18n/ko.md "reference/start-card.md")

Pass either label or a typed time such as the ko "around 11" (i18n/ko.md) verbatim to `start-tap`.
The kit resolves the time and keeps the original duration. Just-now ends at
the initial Done tap, even if the answer arrives later. The planned button
keeps the original slot. `DONE_TIME` with no CARD block means the tapped question bubble is now the
done card: reply exactly `NO_PUSH`. With a CARD block (typed answer, or the
tapped bubble could not be edited)
relay the returned card exactly once, verbatim. Never ask a second question.
Within 30 minutes of the planned end and for untimed tasks, completion is
unchanged and no question is returned.

## Start-card cancellation (2026-10-20)

the ko cancel label / `Cancel` (match i18n/ko.md "reference/start-card.md") calls `start-tap` on the bound bubble. `CANCELLED`
edits that card with the existing cancellation mark and removes its buttons;
reply exactly `NO_PUSH`. One-off tasks settle as `abandoned`, leave open
lists and the calendar mirror, and stop reminding. Routine occurrences settle
only that date; never retire, pause, or delete the routine definition.
`task-undone <returned id>` restores a start-card cancellation, including a
skipped occurrence, and queues the mirror again. Past times may need
`task-reschedule` after restoring. The button copy is pending owner approval;
see docs/reports/2026-10-20-start-card-cancel/REPORT.md.
