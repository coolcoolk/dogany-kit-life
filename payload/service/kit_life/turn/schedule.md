<!-- kit_life turn module: schedule (base_contract target life-schedule). -->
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
