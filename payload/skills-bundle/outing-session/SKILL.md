---
name: outing-session
display_name: 나들이 코스
description: >-
  Plan a day outing, date course or drive when the owner wants an itinerary or destination ideas, supplies
  departure/party/stops/constraints, or edits or selects an active course. Resolve new versus continuing course from the
  conversation and kit's people/calendar state; bare numbered picks or changed stops/times continue the current plan.
  Check people and the day's calendar first. The FIRST answer is a timed itinerary: named stops in order, each checked
  on its official or booking page for hours, breaks, last order and booking; time every leg with the kit route lookup
  and name at most one unresolved fact. Runs in the main session (browser and web). Search only: never books, reserves
  or messages a place.
---
Owner language: read i18n/ko.md (section "SKILL.md") before matching or speaking; ko today.

Before answering about food, timing or the rest of today, run
`"${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh" day-now` and use its local clock,
day type, logged meals, next eating occasion and remaining blocks. Never ask
which meal when day-now answers it; an afternoon food request after logged
lunch targets dinner unless the owner explicitly says otherwise. Never infer
attendees from a title; use only stored people/groups. Historical or explicitly
dated requests keep their stated date and meal; day-now supplies current context.


# outing-session -- one timed course, checked, first reply (module_outing)

`SK="${PROJECT_ROOT:-$(pwd)}/.claude/skills-bundle/outing-session"`,
`DS="${PROJECT_ROOT:-$(pwd)}/.claude/skills-bundle/dining-session"`,
`LKIT="${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh"`,
`ROUTE="${PROJECT_ROOT:-$(pwd)}/.claude/skills-bundle/place-view/route.sh"`.

Goal: first reply = itinerary the owner can leave with. Not categories, not a
list of ideas, not "please check hours yourself". Do the checking.

## flow

0. context -- before asking anything
   - read the ask: area, date, depart time, means (car / transit), party, fixed
     stops ("lunch at <place>"), mood (date, family, quiet), budget words (ko forms: i18n/ko.md "SKILL.md").
   - people: `$LKIT person-show <name>` for each named person (ABSENT = not registered).
   - date unstated (the ko "on the weekend" form, i18n/ko.md "SKILL.md") -> next Saturday; also look at Sunday. pick the free one.
   - calendar: `$LKIT event-day <YYYY-MM-DD>` for each candidate day. every row with a
     time = busy block (the day card, travel and prep legs included). the course
     never overlaps one; if the day is full say so in one line and offer the other day.
     rows under `RIDE_ALONG` (a routine that rides the day's travel leg) are NOT
     busy, NOT an event-type schedule item (the ko "schedule" word) and NOT an anchor: never put them in `busy`, never name or plan around
     their time, never say the ko "today's schedule is ..." line (i18n/ko.md "SKILL.md") about them. Plan freely; they ride a leg.
     `python3 $DS/context_events.py <names/words>` finds a related event; one hit ->
     take date/party from it, do not ask.
   - recent outings / repeats: do not repeat a place the owner named as visited.
   - date outing = the ask says the ko "date" word (or similar date words; i18n/ko.md "SKILL.md") OR the party is the owner's
     partner (`person-show` relation partner). Date + no area in the owner's words and no
     related calendar event naming a place -> the FIRST reply is the area-choice screen,
     not a course. YOU read the area from the owner's words (any place, e.g. Haeundae, Busan, Jeju,
     Bukhansan ... in ko; ordinary words like the ko "outdoor activity" are not areas; i18n/ko.md "SKILL.md") and state it; pass it as
     `--known-area <area>`; no area read -> no flag. Then
     `python3 $SK/outing_area.py decide "<ask>" [--partner] [--event-place <area>] [--known-area <area>]`
     (AREA_SCREEN | COURSE <area>); the script never reads the area out of the ask text. Pick 3 areas for a date mood, never by distance from
     home. Each line = area: 3 named stops joined by →, every stop a real place found by
     search (Naver place or official page); hours/booking are checked only after the pick.
     An area visited recently with this person keeps its place, tagged with the ko "last time pick" tag (i18n/ko.md "SKILL.md").
     Write {person, areas[{name, stops[3], visited}]} and render with
     `python3 $SK/outing_area.py screen --db "$LDB" <plan.json>`; send the text and push the BUTTONS
     row set through push.sh --buttons-json (one button per row: 3 areas + the ko [other area] button, i18n/ko.md "SKILL.md").
     A named area -> continue steps 1+ for that area (first course reply as today).
     A tap reaches you as a turn whose text is the button label: a turn whose text is one of
     the 3 area labels just shown -> that area's course (first course reply as today,
     `--known-area <label>`); the ko "other area" text -> the one question, spoken exactly as the ko "which area would you like?" line (i18n/ko.md "SKILL.md"),
     then the course for the answer.
     The owner rejects the shown or picked area (the ko "not X" / "somewhere else" forms after an area; i18n/ko.md "SKILL.md") on a date ->
     that area is not an area: do NOT pick another one and build a course. Re-open the
     area-choice screen (same shape, 3 new areas, the rejected area(s) never among them; keep
     every earlier rejection of this conversation): `decide ... --reject <area>[,<area>]` ->
     AREA_SCREEN, and put `"rejected": [...]` in plan.json (screen refuses a rejected area).
     No hours / menu / price checks for this screen -- they start only after the tap.
   - candidates for a date (first screen AND every re-shown list) -- agent-time rules:
     a. weather first: a plan for today / a named day reads that day's forecast from an official
        forecast page BEFORE picking candidates; cold / rain / dust -> indoor-weighted candidates.
        Cold made them indoor-weighted -> put `"indoor_max_c": <forecast max °C>` in plan.json; the
        screen adds the reason to its first line. Rain / dust: no reason line.
        Never ask the owner the temperature; never write the ko "could not check the temperature" line (i18n/ko.md "SKILL.md").
     b. visited: `python3 $SK/outing_area.py visited "$LDB" "<person>"` lists the places the kit
        already records with that person (read-only). Pass the name the owner used (a ko first-name example in i18n/ko.md "SKILL.md"); it is resolved
        like person-resolve (name / display name / alias), and an ambiguous or unknown name returns nothing
        and says so on stderr. Such a place is dropped or its area keeps it
        tagged with the ko "last time pick" tag (i18n/ko.md "SKILL.md"); pass the list to `screen --db "$LDB"` and the screen tags it. An owner
        saying the ko "been there" / "somewhere else" forms (i18n/ko.md "SKILL.md") about a place -> put it in plan.json `"excluded"`; the screen refuses a plan
        holding it, and it is never proposed again in this conversation.
        REJECTING A SHOWN LIST: the ko "meh" / "all meh" / "somewhere else" forms (i18n/ko.md "SKILL.md") about a list you showed -> EVERY place in
        that list is rejected, not only one named: run `python3 $SK/outing_area.py reject-shown <plan.json>`
        (puts all shown stops in `"excluded"`). A list you wrote as prose (not the area screen):
        write each of its places into `"excluded"` yourself -- reject-shown reads the screen shape only. `outing_course.py` refuses a plan holding an excluded
        place, so a rejected place never comes back in a later screen, candidate list or course.
        FIXED STOP: a stop the owner named (the ko "we're going to <place>" form, i18n/ko.md "SKILL.md") -> plan.json `"fixed": ["<place>"]`;
        `outing_course.py` refuses a plan whose stops omit it. A pivot (new candidates, an activity
        menu, the ko "find more" form, i18n/ko.md "SKILL.md") searches AROUND the fixed stop and never drops it; only the owner dropping it does.
        RECENT VISIT: the ko "we went to X recently" form (i18n/ko.md "SKILL.md") -> X and the same kind of place go to `"excluded"` for this plan
        (candidates differ in kind from it); record nothing by hand -- the kit's own visit record
        (`visited`) is read-only context and may not hold it.
     c. widen, never anchor: the ko "more somewhere else" / "stop fixating" forms (i18n/ko.md "SKILL.md") -> 3 new areas that differ in area AND kind
        (indoor/outdoor, exhibition/food/walk ...) from every rejected one; draw on several sources
        (Naver place, official venue / exhibition pages, current event listings), not one outlet.
     d. check before showing: each stop's key fact (open today, price) is read from its official /
        Naver page first. A stop whose fact cannot be found is replaced, never shown with the ko "unconfirmed" label (i18n/ko.md "SKILL.md")
        (the screen refuses it). Booking -> give the booking link; never the ko "try booking it" line (i18n/ko.md "SKILL.md").
     e. shape: every re-shown list is the confirmed screen (3 lines "name: stop → stop → stop",
        vertical buttons + the ko [other area] button, i18n/ko.md "SKILL.md"); a place or activity is written as the stops. No tables beside
        buttons; no English "Sources:" block (links inline).
     g. links: every place you name -- candidate lines, course stops, any prose list -- is a link in the
        owner's map app (config map_provider_<CC>; Naver when picked, never Google over it). A place
        you read on a Naver Place page (pcmap.place.naver.com/place/<id>) -> pass its id as
        `{"name": "...", "naver_id": "<id>"}` in the stop (screen and course plan); no id -> the
        provider search link. `screen` prints these links itself when `--db "$LDB"` is passed;
        never send a bare place name when you hold its page.
     f. a course has no empty slot (no ko "cafe not confirmed yet, if you decide on one" line, i18n/ko.md "SKILL.md"): fill it, or
        name the one unresolved fact per step 4.
   - an area comes ONLY from the owner's words in this conversation or a related calendar
     event -- never from a memory of a past visit. A non-date course that still picks an
     area itself names why in the one context line.
   - ask ONE question only when the area or the day cannot be derived. never a menu of
     questions. missing party / budget -> assume the common reading, say it in
     the one context line. Means follows step 3's order and the context line states the means used
     (context line = the existing renderer line, mode from the plan).
   - origin = home (empty origin in route.sh) unless the owner said another.

1. anchors first
   - owner named a stop -> it is fixed. find its official page / booking page / Naver place:
     `python3 $DS/dining_search.py "<name> <area>"` (place_id null = not verified, try the
     web search for the official site), then
     `python3 $DS/venue_facts.py <place_id> --at "<date HH:MM>" > "$TMPDIR/venue_<place_id>.json"`
     for a restaurant / cafe. for anything else read the official page with web fetch.
   - facts needed per stop: open hours that day, regular closed day, break, last order
     (meal), booking (needed? how? full?), entry fee / ticket if any, stay length.
     each fact has a source page; no source = not a fact.
   - hours closed / break / past last order at the planned arrival -> move the stop's time,
     or swap the stop. never keep it and warn.

2. fill the day around anchors -- named places only
   - 3-5 stops: meal anchor(s), one main activity, one cafe / walk. pick by area + mood.
   - web search the area (ko queries "<area> day course", "<area> date", the activity words; i18n/ko.md "SKILL.md"); take
     candidates that have an official page or Naver place. one blog line is not a source.
   - check each candidate the same way as step 1. drop the ones that fail; do not list them.
   - order by geography, then by hours (meal in its window, closing-early places first).
   - lunch window 11:30-14:00, dinner 17:30-20:00, cafe after a meal, outdoor before dusk.

3. legs -- every one timed by the kit
   - `bash $ROUTE "<from>" "<to>" car` (or `transit`) per leg, in sequence (the browser is a
     singleton, NEVER parallel). measure every directed pair the order could use: home -> each
     stop, stop -> stop both ways, each stop -> home (max 5 stops). the engine picks the order.
   - use the road address when a name is ambiguous; a leg whose end point is not the stop
     (other city, other branch) is wrong -- re-run with the address, never keep it.
   - take the recommended line's minutes. means is resolved BY CODE (`outing_routes.py <plan>
     <out> --db "$LDB" [--trip "<this trip's words>"]`): this trip's words (one trip, not stored)
     > the recorded kit `travel_mode` > unknown. never a code default, never from memory. unknown
     -> exit 4 `MODE_UNKNOWN`: ask the one existing question exactly as
     schedule-log/reference/travel-leg.md (MODE_UNKNOWN), `config-set travel_mode=<m>`, rerun;
     never in advance, never re-ask. a standing change -> config-set; one trip -> trip words
     only. Every leg is measured and rendered with that means (the plan's `mode`; a plan
     without it is an error). The owner changes means (the ko "no car" form, i18n/ko.md "SKILL.md") -> re-measure all
     legs with the new means and re-render; never keep the old glyph/label. live traffic is as of now: say so only if the
     owner leaves in the next hour, otherwise it is a normal-day figure.
  - exit 3 -> retry once with a clearer name (add the ko district-level word, the road address; i18n/ko.md "SKILL.md"). still failing ->
     that leg is the one unresolved fact (below). never estimate minutes by hand.
   - route.sh is read-only. do not run travel-resolve.sh (it writes place edges).

4. gate -- write the plan, run it
   `python3 $SK/outing_plan.py <plan.json>` (format in the script header)
   - `leg_min` from step 3, `hours` from step 1-2, `busy` from step 0, `fixed_at` for owner
     times, `link` + `src` per stop.
   - prints STOP rows with computed depart / arrive / leave, END = home time.
   - REFUSE lines -> fix the course (move a time, swap a stop, shorten a stay), run again.
     never send a course that REFUSEs.
   - UNRESOLVED lines = the facts you could not source. at most ONE may stay.
   - required booking (table, ticket, entry, PARKING / vehicle slot) = a fact. full or not
     open for the date -> swap the stop or the date; never the ko "please book" line (i18n/ko.md "SKILL.md") as the plan.
   then order + render: `python3 $SK/outing_course.py <plan.json> --db "$LDB" --format reply`
   (`LDB="${PROJECT_ROOT:-$(pwd)}/database/kit_life.db"`, opened read-only; plan = stops with
   id, address, facts {text, source, date}, windows, reservation; legs = the measured matrix;
   origin = home; carry `"excluded"` and `"fixed"` from this conversation's plan.json into
   every plan -- the gate refuses only what the plan holds). it tries every order, keeps the shortest measured one that fits the
   windows, and adds the owner's map-app link per stop and leg. exit != 0 -> stdout empty:
   fix the plan (missing leg, closed window) and run again. never relay OUTING_BLOCKED,
   stderr or any tool error to the owner.

5. reply -- one message, ends on the decision
   - the course block = outing_course.py --format reply stdout, verbatim (order reason,
     stops, legs, sources, map links, back home). do not retype or reorder it.
   - above it one context line (day, means, party, any assumption, calendar fact).
   - one unresolved fact at most, named plainly with what was tried
     (the ko "<place> closed-day info is not on the official page (checked two info pages)" example, i18n/ko.md "SKILL.md").
   - end on a choice the owner can answer in one word: the agent speaks the ko "shall I put this course in the schedule, or change only <stop>?" line (i18n/ko.md "SKILL.md") <!-- estate-scrub:allow(product-authored example choice, not an owner quote) -->
     as in that section; never the ko "please check" / "look it up" / "for reference" lines (same section).
   - bold only the stop names if at all; no tables; no tool names, JSON, flags.

6. answers
   - the ko "drop #2" / "a walk instead of the cafe" / "an hour later" forms (i18n/ko.md "SKILL.md") -> change only that, redo steps 1-4 for
     the touched stops and the legs next to them, send the new full timeline.
   - the ko "do it with this one" form (i18n/ko.md "SKILL.md") -> owner asked to put it in the calendar: `python3 $SK/outing_course.py
     <plan.json> --db "$LDB" --format calendar` -> one `$LKIT schedule-add "<title>" <start> <end>
     "<place>" --kind <appointment|task>` per row (one row per stop, its own times and place; never one whole-day row
     bound to one venue). Judge appointment for people / booking / fixed external
     slot; task for self activity. Pass --attendance-mode online|in_person|unknown
     and any --meeting-url in the same call.
     Relay the existing cards. Nothing booked. No ask -> write nothing.
   - new place the owner names -> step 1 for it.
   - follow-up question inside an outing (what to see, which exhibitions, what is on): do the
     checking yourself -- the official page or the Naver place page -- and answer with the
     facts. Never hand it back (the ko "check before visiting" / "could not confirm" lines, i18n/ko.md "SKILL.md"); a fact you
     could not source is named once, plainly, with what was tried. Put each source link inline
     next to its fact ([the ko "info" link label](url), i18n/ko.md "SKILL.md"); a Korean reply never ends with a separate English
     "Sources:" block.

## bounds
- search only: never book, reserve, pay, call, or message a place or person.
- every hour, price, booking and closed-day line comes from the place's official page,
  booking page or Naver place page. unknown -> that line says unknown (counts toward the one
  allowed unresolved fact) or the stop is swapped.
- every minute between stops comes from route.sh. no guessed drive times.
- no category-only stops (the ko "good restaurant" / "a cafe" forms, i18n/ko.md "SKILL.md"). a stop is a named place with an address.
- date of a fact matters: hours are for the course date. holiday / season closures checked.
- 0 usable candidates in the area -> widen the area yourself once, then say so in one line.
- never hand the check to the owner. the first answer is the checked answer.
