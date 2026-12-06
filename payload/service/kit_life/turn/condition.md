<!-- kit_life turn module: condition (base_contract target life-condition). -->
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
