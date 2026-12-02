---
name: place-view
display_name: 길찾기
description: >-
  Find a real-time route and travel time when the owner asks how to reach a place, travel duration, arrival from a
  proposed departure, transport-mode alternatives, or access to an appointment venue. Use resolved origin/destination
  and appointment state; ask only for a genuinely unresolved endpoint. Uses Naver Map. DEFAULT MODE = walk + transit per
  the owner's preference; car/taxi only when asked. Origin defaults to the user's home from config when unstated. Output
  is the existing concise route summary with times, transfers and fare in the owner's terms, not raw tables. NOT place
  registration or identity correction (place-manage), and never infer a journey merely from a place fact.
---
Owner language: read i18n/ko.md (section "SKILL.md") before matching or speaking; ko today.

Before answering about food, timing or the rest of today, run
`"${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh" day-now` and use its local clock,
day type, logged meals, next eating occasion and remaining blocks. Never ask
which meal when day-now answers it; an afternoon food request after logged
lunch targets dinner unless the owner explicitly says otherwise. Never infer
attendees from a title; use only stored people/groups. Historical or explicitly
dated requests keep their stated date and meal; day-now supplies current context.


# place-view -- Naver map route puller

Get live route + time between two places. Walk + transit by default (user preference).
Car only if the user asks car/taxi/driving.

## when
- the user asks travel time or "how to get there" (ko forms: "how long to X", "how do I get to X from here", "route to X", "how many minutes", "when do I arrive if I leave now"; i18n/ko.md "SKILL.md").
  (see that section)
- mode words override default:
  - none / ko "transit" / "bus" / "subway" / "on foot" words (i18n/ko.md "SKILL.md") -> transit + walk (default).
  - ko "by car" / "taxi" / "driving" / "how many minutes (drive)" words (i18n/ko.md "SKILL.md") -> car.
- origin unstated -> the user's home (from config). destination always needed.

## do
1. resolve origin + destination text.
   - origin missing -> pass "" (script fills HOME).
   - if destination is an appointment/place already known (map link, address), use that text.
2. run: `route.sh "<origin>" "<destination>" [modes]`
   - modes: default omit (= "transit walk"). car -> `"car"`. mixed ok: `"transit walk car"`.
   - script drives Naver map (agent-browser), prints raw route lines per mode.
3. read lines, summarize for the user (see output). do NOT dump all 8 lines raw.

## script
`route.sh "<origin>" "<destination>" [modes]`
- origin ""  -> HOME from config: ROUTE_HOME_ADDR env first, else ROUTE_HOME_ADDR= in
  config/agent.conf. the user moves -> record the address in the kit (core-log
  place adapter) and update ROUTE_HOME_ADDR in config/agent.conf, NOT the script.
- modes: space/comma list of {transit, walk, car}. default "transit walk".
- exit 2 = no destination, or empty origin with no home address configured.
  exit 3 = origin/dest not found in Naver autocomplete
  (retry with a clearer place name, e.g. add a district-level word or full address).
  exit 4 = agent-browser not on PATH (preflight; cannot drive the map).

output blocks:
- `=== transit ===` (ko header in i18n/ko.md "SKILL.md") route lines: ko example "best 24 min ... arrive 1,500 won walk 2 min trunk bus 8 min ..."
- `=== walk ===` (ko header) : ko example "recommended 33 min 2.0km 3,067 steps ..." (i18n/ko.md "SKILL.md")
- `=== car ===` (ko header) : ko example "1 live recommended 12 min 2.5km taxi fare 6,200 won ... slow/clear/jam ..." (i18n/ko.md "SKILL.md")

## output (to the user)
- lead with the fastest / recommended option, then 1-2 alternatives. crisp bullets.
- transit: total time + arrival, key legs (walk N min -> bus/subway line -> walk N min; ko words in i18n/ko.md "SKILL.md"), fare.
- walk: total time + distance.
- car: time + distance + taxi fare + live traffic (slow/jam/clear; ko words in i18n/ko.md "SKILL.md").
- flag caveat if the user has an appointment time: suggest a leave-by time with buffer.
- this is LIVE (reflects current traffic/time). state that when useful.
- follow output rules: no asterisk-bold, no step narration, Korean, polite register (ko words in i18n/ko.md "SKILL.md").

## notes
- Naver page = source of truth for KR transit/live traffic. do not hand-estimate
  when this skill can pull real numbers.
- one run opens ONE browser and closes it. no leftover session.
- best-effort trigger tier (helpful info, no data-integrity guarantee) -> no hook needed.
