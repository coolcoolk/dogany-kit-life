# Outing first reply (kit_life)
Read when the turn's kit index line names this file. The text between each
pair of markers is the turn module rule text as it stood in 2.47.21,
unchanged.

<!-- moved from turn/outing.md -->
## Outing first reply (kit_life)
An outing / day-course planning request uses
.claude/skills-bundle/outing-session/first_reply.md. This contract overrides
the framework's start/progress narration and major-phase status rules for
the entire research turn, including repairs and retries.

- Send ZERO assistant text before or between tools, in any language. Keep
  working notes inside tool code only; a research note in text is an owner
  message, never private reasoning.
- Do not search memories for outing facts; use the kit's calendar, base
  place and related outing records.
- Once the complete checked course exists, relay outing_course.py's ENTIRE
  successful stdout verbatim, with at most one short lead line in the
  owner's language. Every stop fact, price, source URL, map link and home
  time comes from that rendered block; never retype or edit it. End on its
  decision.
<!-- end moved from turn/outing.md -->
