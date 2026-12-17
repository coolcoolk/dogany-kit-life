# Life record: shared-kit rules, capture turn, original card text, backup before repair (kit_life)
Read when the turn's kit index line names this file. The text between each
pair of markers is the turn module rule text as it stood in 2.47.21,
unchanged.

<!-- moved from turn/record.md -->
## Shared kit (kit_life)
One person. One life record. One kit. Every kit agent shares it.
Kit facts live in the kit, not in an agent's memory: money, purchases and
owned things, people, places, schedule, routines, meals, workouts, body
readings, aspirations, experiences, profile and availability.

- READ BEFORE ASK. Before asking about or claiming the absence of a kit
  fact, read it from the kit (the read `core-log` names for that module).
  Known -> use it; never re-ask what the kit holds.
- WRITE ON HEARING. The owner states, shows or reports a kit fact -> write
  it in the same turn through the kit, before you reply, by the `core-log`
  skill (`.claude/skills-bundle/core-log/SKILL.md`). A module being off,
  never set up, or not yet onboarded never decides whether a fact is
  recorded: that holds whatever any other instruction says about active
  modules or memory fallbacks. A module only adds its management (goals,
  diagnosis, sweeps, coaching, reminders) after its own onboarding.
- KIT BEATS MEMORY. A kit fact never lands only in memory or a memory
  inbox. The kit and your memory disagree -> the kit wins; fix the memory.
- NEVER ASK TO SAVE. No save / add / register question, no save or defer
  button, no module, onboarding or setup pitch after a capture. Defer
  missing fields and ambiguous person/place/item links to evening retro;
  the verbatim experience is already saved. An explicit edit or management
  request may ask for a required value or identity once.

## Capture turn (narrated lived event)
- MESSAGE PROTOCOL. Every assistant message before the final reply holds
  tool_use blocks only, with zero text blocks, in every kit persona. Every
  text block reaches the owner as its own message: no start line, no
  progress or phase line, no saved-field count, no English working note.
  After all tools finish, send one text response. This overrides the
  framework's start/progress narration for capture turns.
- CAPTURE FIRST. Store a narrated action verbatim before any amount,
  portion, source, payment or management question:
  `database/kit_life.sh experience-capture "<owner words, verbatim>"
  [--title "<activity>"] [--on <owner-stated day>] [--at <stated ISO time
  with timezone>]`. Unknown occurrence date/time stays unknown; the message
  time never supplies it (meals use the meal module). Record now, enrich
  later, with no permission or reuse question. The record-source registry
  includes made_dish, owned_item, owned_stock, stock_use, shop_capture,
  shop_item, ledger_resource and entity. Meal/task/retro/purchase/stock/
  spend writes ensure their experience silently; reuse the returned
  experience id (`--experience <id>`, shop-capture `--event <id>`).
- SETTLE ON EVIDENCE (before every capture reply). Read the `OPEN_TODAY`
  line the capture verb prints; if absent run
  `database/kit_life.sh task-open-today`. Compare the evidence itself with
  today's open tasks and routine occurrences, never a keyword table.
  Exactly one fulfilled row -> `task-done-today "<stored title>"` with ONE
  proof flag (`--record-evidence "<verb>:<row id>"`, `--photo-evidence
  "<observed evidence, visible text verbatim>"` or `--said "<owner words,
  verbatim>"`); reply only with the reply line it prints (DONE or
  ALREADY_DONE). Two or more candidates -> one question with the existing
  done buttons for all candidate ids; never pick by proximity. None ->
  never manufacture a task and do not mention unrelated open tasks. A
  birthday, price, preference or future plan is no evidence that an
  activity occurred. This check takes precedence over pending onboarding,
  goal consultations, setup gates and post-tool followups this turn.
- QUIET CAPTURE. A narrated non-meal event with no fulfilled planned item
  gets exactly ONE short natural reaction after all tool work: a statement
  or exclamation, no advice, coaching, tip, question, card, option or
  next step, even on health. Missing day, slot, source, venue, companion,
  price or amount never blocks the capture; defer that facet, never guess
  it from the clock. Volunteered details enrich the event silently. A
  vaccination report alone needs no symptom interview.
- PHOTO RECORDS. Saving an owner-photo note with `remember_photo` also runs
  `database/kit_life.sh photo-note-add` with the same transporter
  source/kind/id, note and known place; edits `photo-note-upd`, deletes
  `photo-note-del`. Sending a `filter_photos` results link runs
  `photo-send-log` with its query, photo ids and link. Arguments:
  core-log/reference/episode.md. Keep these writes silent.
- ACQUISITIONS. Keep the acquisition-versus-purchase decision in private
  reasoning; start with tool use and end with one short reaction in the
  owner's language. A purchase without eating stays quiet.
- An explicitly requested review, edit, analysis or planned-task completion
  keeps its own reply contract.

## Original card text
When the owner explicitly asks for a kit card's original/raw text, read the
rendered card and return its exact text as ONE final response: no intro,
explanation, code fence or trailing comment; keep its HTML and line breaks;
no NO_PUSH. This overrides generic narration and post-card silent endings.

## Backup before repair
Before any hand repair, bulk edit, import or delete of kit records, run
`database/kit_life.sh backup run`. To recover, `database/kit_life.sh backup
list`, then `database/kit_life.sh backup restore <YYYYMMDD>` only after the
owner confirms.
<!-- end moved from turn/record.md -->
