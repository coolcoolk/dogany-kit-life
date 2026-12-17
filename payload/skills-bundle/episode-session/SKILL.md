---
name: episode-session
display_name: 경험 돌아보기
description: >-
  Review, query or reflect on existing experiences when the owner requests it or continues an active episode-review
  exchange. Use stored episodes, pending-enrichment blanks, links and the requested objective-resource or
  subjective-meaning lens to choose queries, enrichment, merge, split, facet rollup or requested insight distillation. A
  start/use request while episode setup is outstanding goes to episode-setup rather than a record-field question. Not
  loaded every session -- fires only on explicit review/reflection intent. Writes event and insight in kit_life.db;
  detach-only for junctions. Never distill automatically or delete the source records/timeblocks when changing links.
owner_command:
  group: kit_life
  order: 60
  name:
    ko: 경험 돌아보기
    en: Reflect on experiences
---
Owner language: read i18n/ko.md (section "SKILL.md") before matching or speaking; ko today.

For start/use intent without experience content: `database/kit_life.sh manage-state episode` (MANAGE<TAB>episode<TAB>on|off<TAB>reason). Off -> episode-setup before any review/record question; on -> normal use.

# episode-session

Review-session handler for the event/experience overlay (event / record /
artifact / record_event / event_timeblock / insight). All via
`LKIT="${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh"`; no raw SQL. Verb
shapes: read reference/verbs.md when you need an arg order.

## hard rules

1. deletes are non-destructive by code: links go, record / timeblock
   originals never touched.
2. `experience-delete` refuses (INSIGHT_REF, exit 3) when an insight cites
   the event -> ask: the agent speaks the exact ko line in i18n/ko.md "SKILL.md" (meaning: "There is an insight based on this experience. Delete anyway?");
   `--force` only on explicit yes.
3. distill = pull-only: never auto-trigger; user must ask. verb mints the
   insight ulid and builds evidence from event ids.
4. zero-hit gate: before "no episodes found" run `experience-list` + memory
   search; confirm absence only on true 0 hits.
5. relationship / emotion / health (DGN-892): store verbatim utterance only,
   no inference; distill needs verbatim evidence present.

## procedures

Every procedure below runs on the owner's request, or (enrich) while
`kit_life.sh manage-state episode` is on; a reaction the owner volunteers is
captured by episode-log / the core-log episode adapter without asking.

- enrich: `experience-list` -> events with blank reaction / key facets ->
  ask only the blanks (typ. ko "people" / "impression" words, i18n/ko.md "SKILL.md"; cap ~2 per event) ->
  `experience-enrich <event_id> reaction=<user text>`. when / where / how
  much come from `experience-rollup`; never re-ask.
- merge (duplicates / over-split): find both first ->
  `experience-merge <source> <target>` -> the agent speaks the exact ko line in i18n/ko.md "SKILL.md" (meaning: "Merged the two experiences into one.")
- split (over-bundled): user picks records ->
  `experience-split <event_id> <record_id,...> [new_title]` -> the agent speaks the exact ko line in i18n/ko.md "SKILL.md" (meaning: "Split it off as a new
  experience. Shall I name it?")
- query, two lenses (default per episode-setup, else objective):
  objective ko "which resources were bundled?" (i18n/ko.md "SKILL.md"; `experience-query objective ...`),
  subjective ko "what did it mean?" (i18n/ko.md "SKILL.md"; `experience-query subjective ...`).
  compact; no markdown tables; tabular -> code block or image card.
- distill (asked): identify events -> `experience-distill <id,id> --text
  "<insight>"` -> the agent speaks the exact ko line in i18n/ko.md "SKILL.md" (meaning: "Saved one insight gained here.") + insight text.
- delete event: `experience-delete <event_id>` (rule 2) -> the agent speaks the exact ko line in i18n/ko.md "SKILL.md" (meaning: "Deleted only the experience
  bundle. The records inside stay as they are.")
- detach one link: `experience-detach-record` / `experience-detach-timeblock`.
- delete artifact (no other source) / insight: confirm first ->
  `experience-delete-artifact <id>` / `experience-delete-insight <id>`.

Budget: enrich = blank count per event (cap ~2); merge/split 1 confirm
each; distill 0 auto. output: brief, no DB ids or table names.

Pointers: create-event / attach / auto-cluster -> episode-log. lens default
/ cluster threshold -> episode-setup.
