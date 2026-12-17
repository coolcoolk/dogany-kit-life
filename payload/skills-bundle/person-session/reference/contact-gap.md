# person-session -- contact-gap list, check-in, snooze, corrections
Owner language: read ../i18n/ko.md (section "reference/contact-gap.md") before matching or speaking; ko today.

Read when running `relmod.sh alert-pick` (weekly proactive turn or a "who should I
contact?" utterance: ../i18n/ko.md "reference/contact-gap.md"), when the user says someone is temporarily away / back, or
when a stored fact / touch is wrong and must be corrected or removed.

## alert-pick output

```
PICK<TAB><pid><TAB><name><TAB><gap_days>days<TAB><ratio><TAB><hint><TAB><meet_days><TAB><meet_ctx>
ASK_FADE<TAB>...            drift-apart question candidate
CHECKIN<TAB>...             person with NO contact record (max 1, code-capped)
RESURFACE<TAB><pid><TAB><name>   snooze just expired (one-shot, already cleared)
CAP_REACHED | NONE
```
meet_days / meet_ctx = last MEETING (meeting), not last conversation; '' when none.
alert-pick already excludes: upcoming appointment, active snooze. never
re-implement gap logic or filters from raw queries.

## rendering

- CAP_REACHED / NONE -> silence.
- PICK lines -> exactly:
  ```
  <card header line: speak the exact first line of the PICK block in ../i18n/ko.md "reference/contact-gap.md">
  <column header line: speak the exact second line of that PICK block>
  ```
  context = meet_ctx ("-" if empty); days-ago = meet_days + the ko days suffix ("-" if empty); exact words in that section.
  e.g.
  ```
  <card header line, same as above>
  <NAME_A> | <CONTEXT_A> | 12<days-ago suffix>
  <NAME_B> | <CONTEXT_B> | 20<days-ago suffix>
  ```
  never reword into sentences; no guilt / urgency / streak; never an obligation or task.
- ASK_FADE -> ask once (speak the exact question from ../i18n/ko.md "reference/contact-gap.md"; it says contact has been sparse
  and asks the owner to say so if drifting apart naturally is better). yes -> `relmod.sh set-fade <id> on`;
  no -> nothing.
- CHECKIN -> ONE curiosity question, zero obligation: speak the exact question from ../i18n/ko.md "reference/contact-gap.md"
  (do they know how OO is doing lately, seen recently?) never "you should contact them".
  recalled meeting: exact date + occasion -> schedule-log past appointment;
  fuzzy -> `relmod.sh touch-add <id> meet --date <approx>`. shrug -> drop.
- Contact-done utterances (match ../i18n/ko.md "reference/contact-gap.md") report an actual touch. After a
  suggestion (PICK / CHECKIN, including a stored alert_log shown/checkin row),
  run `"${PROJECT_ROOT:-$(pwd)}/database/relmod.sh" acted <id>`;
  otherwise run that same entry point with `touch-add <id> other`.
  An explicit channel overrides the default via `acted <id> --kind call|message|dm|meet|other`.
  `acted` records both the outcome and today's touch (channel_mode, else other).
  Reply only after exit 0 and the verb's OK receipt; keep the existing honorific
  wording: (speak the exact reply line from ../i18n/ko.md "reference/contact-gap.md"). No success claim on failure; resolve silently
  through the active entry point, then verify before replying. Dismissal alone
  remains `relmod.sh dismiss <id>` and records no touch.
- Use only the quoted active `"${PROJECT_ROOT:-$(pwd)}/database/relmod.sh"`
  path from the agent workspace. Never glob `service/*/relmod.sh` or search
  `.gen/pack/kit_life/v*` for an executable; a stale-path ERR names the entry
  point to retry. Never narrate intermediate route/DB errors to the user.

## snooze (temporary away; NOT fade)

Fade = permanent drift apart (`set-fade`). snooze = dated pause with a reason.
- cue (away utterances: match ../i18n/ko.md "reference/contact-gap.md"):
  explicit removal verb (listed in that section) -> snooze directly; else ONE
  confirm (speak the exact line from that section: drop from contact suggestions for now?) (no / silence -> drop). never
  auto-snooze from context alone.
- `relmod.sh snooze <id> [--until YYYY-MM-DD | --months N] [--reason "<reason>"]`
  timeframe given -> parse to flag; none -> no flag (relmod default 6 months).
  pass `--reason` (recorded as a fact). one confirmation line.
- effect: excluded from PICK and CHECKIN until snooze_until.
- back early (utterances: ../i18n/ko.md "reference/contact-gap.md") -> `relmod.sh unsnooze <id>`, one line.
- RESURFACE -> ONE question (speak the exact line from ../i18n/ko.md "reference/contact-gap.md": is OO still the same?); still away -> snooze
  again (new duration or default); back -> nothing. once per expiry.

## corrections (wrong fact / touch)

Never re-add to "fix" a row; correct it by id.
- find the id: `relmod.sh fact-list <pid>` -> `<id> <noted_on> <source> <fact>`;
  `relmod.sh touch-list <pid>` -> `<id> <touched_on> <kind> <note>`.
- `relmod.sh fact-edit <fact_id> [--fact "<text>"] [--source retro|chat|onboarding] [--date YYYY-MM-DD]`
- `relmod.sh fact-rm <fact_id>`
- `relmod.sh touch-edit <touch_id> [--kind call|message|dm|other|meet] [--date YYYY-MM-DD] [--note "..."]`
- `relmod.sh touch-rm <touch_id>`
- receipts: `EDITED<TAB><id>...` / `REMOVED<TAB><id>...`. rm is a soft delete:
  the row drops out of lists, brief and gap math. `ERR<TAB>unknown ... id`
  (exit 1) = wrong or already-removed id -> re-list, never guess.
