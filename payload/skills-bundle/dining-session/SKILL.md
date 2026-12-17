---
name: dining-session
display_name: 식당 찾기
description: >-
  Find or choose a restaurant when the owner wants somewhere to eat for an appointment, party or area, supplies a
  group-chat capture with dining constraints, or answers an active restaurant-search round. Entry depends on dining
  intent and existing people/event/search state, including bare choices, exclusions, corrections and final selections in
  that round. Read registered people and upcoming events before asking for area, time or party. Answer with 3-4 checked
  cards of different kinds, one recommendation first, with real cuisine, per-person price, event-place walk, opening at
  the event time, booking facts and party fit. Runs in the main session (browser). Search only: never books, reserves or
  messages a restaurant.
owner_command:
  group: kit_life
  order: 80
  name:
    ko: 맛집 찾기
    en: Find places to eat
---
Owner language: read i18n/ko.md (section "SKILL.md") before matching or speaking; ko today.

Before answering about food, timing or the rest of today, run
`"${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh" day-now` and use its local clock,
day type, logged meals, next eating occasion and remaining blocks. Never ask
which meal when day-now answers it; an afternoon food request after logged
lunch targets dinner unless the owner explicitly says otherwise. Never infer
attendees from a title; use only stored people/groups. Historical or explicitly
dated requests keep their stated date and meal; day-now supplies current context.


# dining-session -- find a restaurant, one card per candidate (module_dining v1)

`SK="${PROJECT_ROOT:-$(pwd)}/.claude/skills-bundle/dining-session"`,
`LKIT="${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh"`.
No taste store yet: conditions come from this conversation, the capture and
the kit's people/events. The pick itself is recorded on the appointment (step 5).

## flow

0. context first -- BEFORE asking anything
   - collect from message / capture: person names, group / chat-room words, event words.
   - people: `$LKIT person-show <name>` (ABSENT = not registered).
   - events: `python3 $SK/context_events.py <word> [<word> ...]` with EVERY person name,
     group / chat-room word and event word. always pass the names, even if unsure.
     - it computes local today .. +14 days itself; never call event-window by hand, never narrow.
     - lines: `EVENT<TAB><local start><TAB><title><TAB><place><TAB><people><TAB>via=<word><TAB>id=<event id>`, then `CONTEXT<TAB>events=<n>...`.
     - the ko "today's restaurant" with no names (i18n/ko.md "SKILL.md") -> pass today's event words too (gatherings, appointments, the titles you see).
   - one EVENT -> open with one line naming it, take place / time / party from it. do not ask.
     shape: the agent speaks the exact ko line from i18n/ko.md "SKILL.md" (<weekday> <gathering name>, right? I'll search near <place>)
   - several EVENT -> name them, ask which one. events=0 -> only then ask the area.
     a chat-room name is not a location.
   - the meal IS the event: hours are checked for the event start, the search date = EVENT date.

1. conditions -- read literally, per person, in the party's own words
   - ko "I don't eat <X> but I do eat <Y>" (i18n/ko.md "SKILL.md") = Y tolerated, NOT a favourite: never rank Y first,
     never build the list around Y (the ko mala example does not make mala the pick).
   - ko "except too <X>" / "except too spicy" (i18n/ko.md "SKILL.md") = drop only the strong end (a venue whose
     signature dish is very spicy), not every dish with chili. mild options at a venue pass.
   - ko "<X> rarely eaten" (i18n/ko.md "SKILL.md") = not the main of the pick; a venue may still list one such dish.
   - ko "<cuisine> ban" (i18n/ko.md "SKILL.md") = no venue of that kind (a ko western-food ban -> no pasta / steak / hamburg place).
   - owner corrections: narrowest reading, keep every other condition, one line saying it
     (the ko "only <dish> dropped" line, i18n/ko.md "SKILL.md"). The ko "drop the soup, I had pho" = drop that dish kind only.
   - recent meals: `$LKIT meal-day <YYYY-MM-DD>` for the 2 days BEFORE THE EVENT DATE; avoid them.
   - TPO words for the query (ko, i18n/ko.md "SKILL.md"): date/mood, family, gathering, eating alone, quiet/private room.

2. search -- one query at a time (the browser is a singleton; NEVER parallel)
   `python3 $SK/dining_search.py "<area> <kind> <tpo>"` -> JSON
   [{name, address, search_category, place_id, link}]. Run several kinds in sequence
     (ko query examples: a station + shabu-shabu gathering, then the same station + Korean food gathering; i18n/ko.md "SKILL.md", ...). `place_id` null = not verified:
   drop it. `search_category` is a filter hint only, never the card's cuisine.

3. facts -- per shortlisted venue, sequentially
   `python3 $SK/venue_facts.py <place_id> --at "<event YYYY-MM-DD HH:MM>" --walk-from "<event place>" > "$TMPDIR/venue_<place_id>.json"`
   (keep the file for the session: steps 3 and 5 read it)
   -> category + kind (from the place page + its representative menu), per_person (from the
   menu, only when the page states a per-person price), hours at the event time (break,
   last order), booking, walk minutes (kit route, place-view/route.sh), menu_flags
   (trait -> menu items). exit 5 = page unreadable -> drop the venue.
   - hours closed / break / past last order -> drop. unknown -> keep only as a non-first card.
   - read menu_flags against the conditions: a flag on the signature dish rules the venue out;
     a flag on one side dish goes into the fit line (ko example: the chicken menu is one chicken-stew dish; i18n/ko.md "SKILL.md").
   - food kind of a venue: `$LKIT food-kind <place_id> --facts "$TMPDIR/venue_<place_id>.json" --json`.
     always pass the saved file: the kit never reads a place page itself. exit 3 with
     `"new":"node-add"` -> pick one of its candidates, or
     `$LKIT node-add --parent <node> --label "<words>" --json` when none fits.

4. round -- 3-4 cards, different kinds, best first
   write the round JSON and render it:
   `python3 $SK/dining_card.py <round.json>` (format in the script header).
   - `fit`: why it fits THIS party, in concrete words naming the conditions
     (ko example: can choose a clear broth, not chicken/western; i18n/ko.md "SKILL.md"). never a vague line (ko "it's fine").
   - `why` (first card): the one-line reason it is the pick. a tolerated item never makes the pick.
   - REFUSE lines -> fix the round (drop / replace the card) and render again.
   - send the rendered block as is, after the one context line. it already ends on the decision
     (put the pick into the event / see others). never end on the ko "tell me if you'd like" line (i18n/ko.md "SKILL.md").

5. answers
   - ko "not great" / "somewhere else" (match i18n/ko.md "SKILL.md") -> new round of other kinds; never re-send a dropped venue.
   - ko "number 2" / "let's go here" (match i18n/ko.md "SKILL.md") -> `$LKIT dine-choose <event id> --facts "$TMPDIR/venue_<place_id>.json"`:
     the venue becomes the event's place, travel is recomputed, a different meeting point stays
     in the event note. relay its card as the confirmation. exit 5 -> ask its one question
     (`--new-confirmed` when the owner says it is a different place). no event -> confirm the
     venue in one line, nothing is written.
   - capture / new condition -> re-check every shown card against it, then a new round.

## bounds
- search only: never book, reserve, pay, or message a restaurant.
- only verified `map.naver.com/p/entry/place/<id>` links; no coordinate links.
- every card field comes from a source (place page, menu, kit route); unknown -> the line is
   dropped (hours: the ko "opening hours not confirmed" line, i18n/ko.md "SKILL.md", never the first card). never guess a cuisine or a price.
- 0 results -> say so in one line and try a broader query yourself before asking.
- never expose script names, JSON, flags, or tool internals.
