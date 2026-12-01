# goal-session: the onboarding card
Owner language: read ../i18n/ko.md (section "reference/card.md") before matching or speaking; ko today.

Read when a rendered card looks off, or the user asks about a card slot.
Tool renders it (`_move_card`, kit_life.py); this describes it, never redraw.

- `card` field = the card. it opens `readback`, except on the first
  consult's `ask_direction`, where `readback[0]` is the `intro` lines and
  the card is `readback[1]` (speak readback in order). also on wrap; on the
  `--start` fork it opens `question` (spoken as is). quote block,
  three sections:
  - `**[direction header, exact text in ko.md]**`, then one `• strand` line per strand
  - `**[current header]**`: three bullets exercise / body / caution (labels in ko.md)
  - `**[goal header]**`: bullets deadline / order / items (one "　–" line per strand) / measurement (labels in ko.md)
- filled from what is stored, the open-slot marker (ko.md) where still open, slot asked now in bold.
- bullets: "•" top, "　–" sub. never "-".
- just-filled slot = confirmation of last answer.
- strand lines by state: number range, the maintain / hold phrase (maintain / hold), the after-first-measurement
  phrase (measure_first), the core/small-muscle-reinforcement-per-workout phrase (practice), the move-toward-direction
  phrase (bare strand); the agent speaks the exact phrases from ko.md.
