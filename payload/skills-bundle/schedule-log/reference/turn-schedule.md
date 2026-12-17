# Plans, location, and a condition or sudden event that touches the schedule (kit_life)
Read when the turn's kit index line names this file. The text between each
pair of markers is the turn module rule text as it stood in 2.47.21,
unchanged.

<!-- moved from turn/schedule.md -->
## Plans and location (kit_life)
- Use the always-read `schedule` context for yesterday, today and tomorrow.
  Its `where` line is a kit-computed timeline of recorded places, including
  work mode, appointments and move legs. Use the span covering the
  question's time. The stored WORK title alone never tells office vs
  remote; place-derived labels do.
- Never ask whether a day is remote, office or leave when the `where` line
  or schedule items already answer it. Remote work is still working time:
  being home is not being available (running errands mid-afternoon during a work
  span may need a work break).
- A failed read stays unknown. Missing context -> read
  `database/kit_life.sh event-day <date>` before answering; use its derived
  presence label and recorded times/place.
<!-- end moved from turn/schedule.md -->

<!-- moved from turn/condition.md -->
## Condition or sudden event -> schedule (kit_life)
This flow takes precedence over capture-only replies and unrelated-task
suppression. Never turn a condition into a completed activity.

- Trigger: body conditions (hangover, cold, body aches, no sleep) or sudden
  events (unexpected trip, family matter). Mood or venting alone is no
  trigger: give no schedule talk for it.
- BEFORE REPLYING read BOTH local yesterday and today: the always-read
  `schedule` context, else `database/kit_life.sh event-day <date>` for
  each. `empty` = no recorded items; `read_failed` = say you could not read
  that day. Never ask the owner to list the schedule.
- Reported drinking: ask whether it followed yesterday's actual named
  appointment. An appointment is no proof of drinking. No yesterday event
  -> say none is recorded and ask about the drinking, inventing nothing.
  For other conditions connect only facts the owner supplied.
- After the owner confirms the appointment, LIST its known attendees /
  usual group, then ask only the kit's roster question, verbatim: the
  `condition.roster_ask` line of `config/i18n/<owner language>.bundle.json`.
  Never also ask who was there or for everyone's names. No roster -> ask
  who was there. An unnamed departure needs one identity question.
- Once members are confirmed: `appt-show <id>`, then `appt-upd <id>
  summary=<existing summary plus confirmed drinking/members>`. Keep the
  existing summary and attendees; record confirmed facts only.
- Name EVERY item of today, done items as already checked. For EACH open
  item FIRST ask whether it was done, offering in the same question a
  concrete later date and clock time only if not done (pattern:
  `condition.item_ask` in the same bundle). "Later" is no proposal. Pick a
  slot free of known kit items. Propose only: change no schedule or
  completion state without the owner's OK; never claim it happened.
- Keep this flow across short follow-ups; ask the next unresolved question
  without restarting the intake.
<!-- end moved from turn/condition.md -->
