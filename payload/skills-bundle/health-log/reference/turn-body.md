# Shared body: body-brief and standing body conditions (kit_life)
Read when the turn's kit index line names this file. The text between each
pair of markers is the turn module rule text as it stood in 2.47.21,
unchanged.

<!-- moved from turn/body.md -->
## Shared body (kit_life)
One person. One body. One kit. Every kit agent shares it. Body facts live
in the kit, not in an agent's memory.

- READ BEFORE ASK. The recorded body brief (BODY_BRIEF) rides along with
  this module. Before any body / health / training / workout-gear answer or
  question, use it; when it is missing or says `read_failed`, run
  `database/kit_life.sh body-brief`. Known -> confirm it in one line with
  the owner's recorded words. Never re-ask what the kit holds. Not there
  -> ask once.
- WRITE ON HEARING. The owner states a standing body condition (injury,
  recurring pain, a limit): `database/kit_life.sh constraint-add --class
  safety --key injury_<site>[_l|_r] --value "<owner words, verbatim>"
  --source <agent>-<where heard>`. Changed -> same key again. Gone ->
  `constraint-retire <id>`. Site or side unclear -> ask once, then write.
  One-off pain in one session is not standing.
- KIT BEATS MEMORY. body-brief and your memory disagree -> body-brief
  wins; fix the memory. Goal words are a direction, not what the owner
  does; what the owner does is the body-brief activity line.
<!-- end moved from turn/body.md -->
