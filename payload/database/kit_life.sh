#!/bin/bash
# Appointment arrival margins (no schema migration):
#   buffer-set --scope default --minutes N
#   buffer-set --scope situation --target after-work --minutes N
#   buffer-set --scope person --target person:ID|group:ID --minutes N [--strict]
#   buffer-set --scope appointment --target ID|ULID --minutes N [--strict]
#   buffer-show                 active rules in plain language
#   buffer-undo                 undo the last setting; refresh future rows only
# Precedence: appointment > person/group > situation > default > product (0).
# The physical margin shrinks when the previous block leaves too little room.
#
# Corrections (the existing set/add verbs restore explicitly retracted facts):
#   place-coord-reset <place> / place-region-reset <place>
#   travel-edge-retract <from> <to>    one ordered pair, refresh derived legs
#   portion-del <name>                serving definition only
#   metric-edit <date> <metric> <value> [note]
#   regimen edit <id> [--amount N] [--unit U] [--at HH:MM | --meal SLOT | --before-workout]
#
# kit_life.sh -- kit_life.py wrapper
# The real core is kit_life.py in the same directory. This script is a thin wrapper for compatibility,
# Only invokes the kit_life.py CLI from python (interface preserved 100%).
# Subcommands, arguments and stdout format are reproduced by kit_life.py without a single character differing from the old kit_life.sh.
#
# Operator archive/reset (docs/owner-reset.md):
#   owner-reset backup|plan|apply|restore --db PATH --ag ROOT --health ROOT
#     --archive DIR [--expect DIGEST] [--writers-idle]
# plan is read-only. apply needs the exact plan digest and an unchanged backup.
#
# DB: <database>/kit_life.db (SQLite, WAL)
#   meals    -- meals. area_id -> "eating habits". kcal is generated (protein x4 + fat x9 + (carbs - fiber) x4 + alcohol x7) -> INSERT forbidden.
#   workouts -- exercise. area_id -> "physical health". kcal is calories burned (entered directly). avg_hr = average heart rate (bpm, optional).
#   v_daily_energy -- per-date cross-tab view of intake/burn.
#
# Agent-neutral capture:
#   schedule-add <title> <start> [end location purpose summary]
#       --kind appointment|task|auto [--activity workout]
#       [--booked | --appointment] [people=<refs>] [--new]
#   schedule-migrate [id ...] --owner <creator> --title <exact training title>
# The agent judges meaning: appointment for people/booking/fixed external slot,
# task for self activity. The kit accepts the judgment and supplies structure
# from matching owner routines/history, without classifying title words.
# Auto with no stored/typed signal returns exit 9 SCHEDULE_NEEDED with both
# --kind choices for the agent to resolve silently from the conversation.
# Legacy appt-add defaults to appointment unless self-activity data matches;
# new callers pass --kind explicitly. Appointments without end/runtime use
# start +3h; typed task captures keep a missing duration unknown.
# Attendance mode is an independent axis; kind does not imply travel policy.
#
# Usage (delegated to kit_life.py):
#   kit_life.sh day-now [--json] [--now <local-or-offset-ISO>]
#         Read-only local clock, work mode, meals, next meal, remaining blocks,
#         stored attendees and workout done/planned. No title-based attendees.
#   kit_life.sh meal-add <date> <meal> <name> [carb protein fat fiber sugar alt_sugar grams alcohol] --source <brand_official|package_label|owner_stated|owner_measured|agent_estimate>
#         alcohol = grams of pure alcohol (optional, 7kcal/g). For drinks, compute volume_ml x ABV x 0.789 and pass that in.
#         --ref <phrase>: remember the owner's phrase as an alias; never a question.
#         --shake: use product-directed mixing water when volume is unstated.
#         --mix-water-ml <ml>: stated water mixed into this item, not side water.
#         --mix-liquid milk|none: no added water; log milk as its own food.
#         --mix-water-default-ml <ml> --mix-water-source <label>: other product directions.
#         output: id<TAB>name<TAB>kcal, RESOLVED sentence, meal card, then satiety buttons.
#         2.37.0: then the kit meal card (MEAL_CARD_BEGIN..END + MEAL_CARD_RELAY)
#         and, once, the simple-target offer (TARGET_OFFER / TARGET_BUTTON);
#         the kit card always prints; a pack hook may post it instead (CARD_POSTED).
#   kit_life.sh meal-track-add <metric> [--goal N] | <supplement-name> --regimen
#   kit_life.sh meal-track-del <metric> | <supplement-name> --regimen
#   kit_life.sh meal-track-list [<date>]   config + per-name supplement taken flags (JSON)
#   kit_life.sh meal-card [--body] [<date>]    the kit meal card alone (read only);
#         --body prints only the card body (no markers, no log)
#   kit_life.sh meal-target-ask       the simple-target question (TARGET_ASK)
#   kit_life.sh meal-target-set height=<cm> weight=<kg> age=<y> sex=male|female
#         direction=lose|keep|gain   the kit's simple daily target (2.37.0)
#   kit_life.sh meal-find <date>      list that day's meals (TSV: id name meal kcal)
#   kit_life.sh meal-day  <date>      list that day's meals (human-readable)
#   kit_life.sh meal-del  <id>        delete one meal
#   kit_life.sh meal-upd  <id> field=value [field=value ...]   partially update one meal
#         --amount <total>: correct the row's total amount; nutrients and the name follow.
#         A slot or date move leaves the old eating's answer and asks fullness
#         for the new eating. Eating time alone decides an eating.
#         meal-add in an owner turn refuses a food already recorded that day unless
#         --again (eaten another time).
#         meal-add --same-as <food id>: added to that food's eating (slot, event, question).
#   kit_life.sh meal-ask-next   post a fullness question that is still owed (KLF-150)
#         field: date meal name carb protein fat fiber sugar alt_sugar grams alcohol mix_water_ml
#         updates only the given fields (the rest are preserved). kcal is recomputed automatically. output: id<TAB>name<TAB>kcal
#   kit_life.sh workout-add <date> <category> <subtype> [minutes kcal note avg_hr]
#         category=major category, subtype=detail (same positions as the old <type>/<name> -- kept for compatibility).
#         looks up type_id in the workout_types dictionary and stores only type_id (type/name cache columns removed).
#         if the classification is not in the dictionary, auto-registers it in workout_types and records with that id (warning only, does not fail).
#         the label is always restored via the type_id -> workout_types join.
#         output: id<TAB>type<TAB>name<TAB>kcal<TAB>avg_hr (if avg_hr is not given, the last column is empty)
#         avg_hr = average heart rate (bpm, REAL, optional). Stored as NULL if not given.
#         leaving kcal empty means not recorded (NULL, 064) -- it is not 0. The kcal column in the output is also empty.
#         [--kcal-origin measured|computed|default|declared|unknown|estimated] origin of the number,
#         unknown if omitted (it is not inferred and stamped as measured).
#   kit_life.sh workout-find <date>   list that day's workouts (TSV: id type name minutes kcal)
#         empty kcal column = not recorded.
#   kit_life.sh workout-del  <id>     delete one workout
#   kit_life.sh workout-classify <workout_id> <category> <subtype>   add a classification to one workout (many-to-many)
#   kit_life.sh agg-day  <date>           that day's intake/macros/burn/balance (KEY=VALUE)
#   kit_life.sh agg-week <Monday date>    that week's (Mon-Sun) totals + comparison with the previous week
#   kit_life.sh rotation-current [Monday date]   workout rotation/weekly summary (KEY=VALUE, deterministic)
#         without arguments, uses this week (KST). Derived from actual logs via the workouts x session_type join (no guessing).
#         keys: week_monday completed_this_week cardio_this_week last_split next_split deferred remaining_this_week
#         next_split = first split not yet done in the current pass of the cycle (a skipped split stays next; deferred = splits skipped past).
#         rotation cycle = session_type with sort<99 in sort order (wrap-around). Cardio = session_type_id NULL.
#   kit_life.sh body-state                current body/goal state (KEY=VALUE)
#         the last line body_stats_defaults= is the list of keys among the numbers above that come not from stored values but from code defaults
#         (DEFAULT_STATS, not a real person). Empty value = all measured (2.20.0).
#   kit_life.sh config-set key=value ...  upsert body stats/settings into the config table (updated is automatic)
#   kit_life.sh config-get <key> [--json]  read one config value (read-only, counterpart of config-set). Stored value as is;
#   kit_life.sh weekly-retro-start|weekly-retro-done|weekly-retro-status <week_end Sunday>
#         Agent-scoped durable reviewed-week fact in config; prints STARTED|DONE|MISSING + week_end.
#         Both conversational and button sessions call done only on successful close.
#         a missing key gives empty stdout + exit code 1 (with --json, prints {"set":false} then exits 1)
#   kit_life.sh life-skeleton-get         read the daily-rhythm profile (KEY=VALUE, empty values if not entered)
#         keys: life_skeleton_weekday_bed/wake, weekend_bed/wake, work_days, work_start, work_end
#         work_days storage format (fixed): English 3-letter weekdays joined by commas, in week order -- "Mon,Tue,Wed,Thu,Fri".
#           regardless of input language, it is normalized to this format when config-set writes.
#         write: config-set life_skeleton_weekday_bed=HH:MM ...
#   kit_life.sh health-agent-get          health-domain owner slug + source (env|crew|derived|default) + fact
#   kit_life.sh health-agent-set <slug>   manual OVERRIDE of the derived owner (config row; relabels in the same tx)
#   kit_life.sh onboard-sweep [--capture] [--json]   onboarding preliminary sweep (2.22.0)
#         scans the shared kits (body/place/presence/travel/meals/life_skeleton). --capture
#         fills the empty life_skeleton_work_* by deriving them from presence routines (stored values unchanged).
#   kit_life.sh onboard-next [--goal <id>] [--domain D] [--need f1,f2] [--json]
#         the next single step of the onboarding interview. Only items passing the 4-class gate (a/b=ask, c=read, d=tell)
#         become questions -- read/tell payloads have no question key at all.
#   kit_life.sh onboard-set <field> <value> [--by owner_stated|owner_approved|agent_computed]
#         records the answer + a one-line receipt. c fields (travel etc.) are rejected (values that are read).
#   kit_life.sh onboard-card [--json]     mirror-back card (reflects attribution/mode/mirror state)
#         2.22.0 follow-up: the direction (orientation) line goes first, the after_confirm line goes last --
#         just before confirming, the no-preview rule (A3) is reversed and it must state "what follows once you confirm"
#         (F9). The card lists only what exists (F10).
#   kit_life.sh brief-quote-add "<text>" [--author "<name>"]   (KLF-60) the owner's own
#         quote for the morning weather card -> <instance>/files/brief/quotes.local.json
#         (instance-owned; pack installs never touch files/). Rotated together with
#         the shipped verified pool routines/bundle/i18n/brief_quotes.json, one per day.
#   kit_life.sh brief-quote-list [--local] [--json]   the pool in rotation order.
#   kit_life.sh onboard-defer --until <YYYY-MM-DD>   "later" is rejected without a date
#   kit_life.sh onboard-defer-nudge [--dry]   one morning-brief line on/after the
#         deferred date, once per deferral (2.37.0); an answer or restart clears it.
#   kit_life.sh onboard-restart [--json]  explicit restart of the interview (F8). Answers of the
#         folded edition are not erased but moved to superseded and resurface only as prior in the ask payload
#         -- there is no path by which they are used as this edition's answers without confirmation.
#         if the goal is changed to a different one (onboard-next --goal), the same
#         restart happens automatically.
#   kit_life.sh goal-habit-note <why-id> <axis-key|probe> <number|direction|only> [--stage]
#   kit_life.sh goal-graduation [--domain D] [--owning-agent A] [--json]
#         read surface of the F13 promotion engine (weekly retrospective only). For each short-term slot and maintained
#         row, a graduate|stepdown|drift|hold|unevaluated verdict + a proposal sentence.
#         a short-term goal carries its graduation/step-down conditions in detail from birth
#         (graduate_streak_weeks=4, stepdown by default if 2 of 4 weeks fall short), and achievement
#         is not retirement but a transition to the maintained state -- tracking remains so drift is visible.
#         read-only. Does not invent numbers (step-down values and the next slot are decided with the owner).
#   kit_life.sh goal-example-coverage --domain D [--owning-agent A]
#         --examples '<JSON [{"text","axis_key"}]>' [--json]
#         F3: axis-coverage check of the example list (a declaration hook the pack fills in). If a measurable
#         axis is missing from the examples, exits with code 3 naming that axis. Axes without a metric
#         are reported only as missing_unmeasurable (not a failure).
#   kit_life.sh days-check <weekdays> [--json]
#         F15: checks whether weekday examples respect the "no two consecutive days" principle. On violation,
#         exits with code 3 naming the pair. If it is 4 or more times a week so the principle itself cannot hold,
#         principle_unsatisfiable (exit code 0) -- in that case the right fix is to drop the principle
#         sentence, not the examples.
#   kit_life.sh handover-brief             minting handover slot (Item 11, the verb that manifest
#         handover_brief_verb points to). Read-only, stdout = owner-facing
#         Korean prose. The orientation enters the sentence only as a short name (life_why.label),
#         and if there is no name yet, it speaks without the orientation phrase (does not quote the original text).
#         if there is nothing to hand over, prints nothing and exits 0 (absence is normal).
#   kit_life.sh vocab --json               voice-recognition vocabulary hints (DGN-1694; the verb
#         the manifest vocab_verb names). JSON array of person/place/food/exercise/
#         group/sub_place surface forms (name, display_name, aliases; rooms with an
#         ASCII core) + last-used time (epoch), max 100. Read-only (mode=ro),
#         no migration. Any error: no output, exit 1.
#   kit_life.sh vocab --stamp              (073) one 16-hex line: the dictionary's
#         freshness stamp; changes on any add / rename / alias / retire.
#   --- 073 proper-noun registry (noun_registry.py) ---
#   kit_life.sh noun-tag "<utterance>" [--span <text>]... [--field <field>] [--place <p>] [--json]
#         resolve-before-fill: SPAN<TAB>text<TAB>kind<TAB>ref<TAB>display<TAB>match<TAB>source;
#         an unknown --span -> TYPE_ASK + ASK + ASK_OPTIONS + NEXT lines (once per
#         name; 2 skips -> never again; ledger_guard noun_ask_daily_cap per day).
#   kit_life.sh noun-context "<text>" [--span <text>]... [--days 14] [--from YYYY-MM-DD] [--json]
#         READ ONLY context-first lookup (no ask, no noun_ask state): the registered
#         names in the text + the appointments/stays from local today to +days they
#         point at (participant, group, place, or an event-title word):
#         NAME<TAB>kind<TAB>ref<TAB>display<TAB>text<TAB>scan|agent / NEAR<TAB>text<TAB>dom:ref:name|..
#         EVENT<TAB>id<TAB>kind<TAB>local start<TAB>title<TAB>place<TAB>party a|b<TAB>via
#         (via = person:N,group:N,place:N,near:person:N,title:<word>) / CONTEXT<TAB>names=
#         events= from= to= persons= / CONTEXT_RELAY. Named persons (2026-10-09) add
#         PERSON<TAB>id<TAB>name<TAB>relation=<TAB>birthday= / PERSON_FACT<TAB>id<TAB>field<TAB>v /
#         PERSON_REL<TAB>id<TAB>role<TAB>other<TAB>name<TAB>birthday=<TAB>note= / PERSON_EVENT<TAB>id<TAB>
#         born|child_born<TAB>date<TAB>other<TAB>name<TAB>summary (birth 0..60 days) / PERSON_RELAY;
#         two persons sharing a name -> AMBIGUOUS<TAB>person<TAB>text<TAB>id:name|.. (no facts).
#         Opens the DB query_only. Run it before asking where / who-for / gift advice.
#   kit_life.sh noun-type <ask_id> <person|group|place|sub_place|project|not_a_name>
#         [--parent <place>] [--alias-of <kind>:<id>] [--said "<words>"]   TYPE_ASK answer
#   kit_life.sh noun-ask-forget <text> / noun-ask-list / noun-fields [--field <f>]
#   kit_life.sh group-add <name> [display=D] [aliases=a|b] / group-find / group-show /
#         group-set <g> name=|display_name=|status=active|gone / group-alias / group-alias-rm /
#         group-del <g> [--into <g>] (IN_USE exit 4) / group-blocks <g>
#   kit_life.sh group-member <g> <person>...  add confirmed members; preserves other groups
#   kit_life.sh appt-group <block_id> <group>... / appt-group-rm <block_id> <group>
#         (block-group / block-group-rm: any kind) -- groups as participants (event_group)
#   kit_life.sh appt-add ... room=<room> / appt-upd <id> room=<room>   the room of THIS
#         booking (block_attr sub_place_id); REPLACED / ROOM_SET / ROOM_ADDED / ROOM_CLEARED;
#         a group/person/place value -> FIELD_KIND_REFUSED exit 8; no place -> PARENT_ASK
#         exit 6 (appt-upd room only); two room= -> E_ROOM_MULTI exit 2.
#   kit_life.sh sub-place <place> rename <old> <new> / rm <room> [--into <room>]
#   kit_life.sh person-del <id|name> [--into <person>]   ref-safe (IN_USE exit 4)
#   kit_life.sh near-match-forget <domain> <ref> <query>   undo a "not the same"
#   kit_life.sh why-add --text T [--label L] [--domain D] ...   record an orientation (054)
#         --text is exactly what the owner said (the source), --label is the short phrase that goes into sentences
#         (within 20 characters, no sentence ending). A sentence-like --label is rejected with a one-line correction hint.
#   kit_life.sh why-label-set <why_id> <label>   attach a short name to an existing orientation
#         (054). Called when the owner's confirmation of the WHY-LABEL-ASK line arrives. Does not touch text.
#   kit_life.sh goal-interview --next [--domain D] [--stage] [--json]   (055)
#         the next move of goal counseling. kind + what to say to the user (readback/say, rendered by the kit)
#         + the command to run when the answer arrives. Direction -> strands -> what is done now -> order ->
#         proposal -> measurement cadence -> wrap-up.
#   kit_life.sh axis-add --why-id N --axis "<strand>[=metric,...]" [--axis ...]
#         (055) makes the strands that came out of the user's answer that person's own. The SAY line echoes it back.
#   kit_life.sh axis-order --why-id N (--first <axis_key> | --together)
#         (055) records the ordering decision for strands that pull against each other.
#   kit_life.sh metric-judged <metric> [--json]   (noise-aware)
#         judgment of fluctuation awareness for body metrics: average of the latest 4 + the measurement
#         fluctuation width derived from that person's records. A change within the width is the "no-change range", outside it is up/down.
#   kit_life.sh goal-move-note --why-id N (--activity "<words>" | --unknown <m>
#         | --cadence-declined <m>)   (055) records an answer during counseling so the same question
#         does not come up again.
#   kit_life.sh goal-move-note --why-id N --safety "none|<words>"   answer to the counseling's safety
#         question (ask_safety). If there are body sites, also calls constraint-add for each site.
#   kit_life.sh axis-list --why-id N [--json]   list of strands of one orientation
#         {axis_key, label, phase_order, metrics, balance} -- consumers read only this.
#   kit_life.sh constraint-add --class nutrition|safety|time --key <key>
#         --value "<words>" [--source S] [--inviolable] [--json]   one standing-constraint row.
#         safety keys are injury_<site>[_l|_r]. If an active row with the same (class,key) exists,
#         only the value is updated (no duplicates). Called only with the user's own answer.
#   kit_life.sh constraint-list [--class C] [--all] [--json]
#   kit_life.sh constraint-retire <id>
#   kit_life.sh body-brief [--json]   one read of the body: active safety
#         rows (injury_*: site + side, the user's words, source, date) and
#         training facts (activity, place, experience, with source and date),
#         and body measures (height, weight, body fat %, skeletal muscle:
#         value, date, source; 2.42.0).
#         Call it before answering or asking about body/health/training.
#   kit_life.sh place-hours-set <place> <json|text> [--source <url>]
#         [--fetched YYYY-MM-DD]   067: store a place's opening hours (one row
#         per place, upsert). Written by the agent after PLACE_HOURS_NEEDED
#         (it looks the hours up itself, silently); 'none' = keeps no hours.
#   kit_life.sh place-hours <place> [YYYY-MM-DD] [--now <UTC>] [--json]
#         READ: OPEN open close breaks | CLOSED why | UNKNOWN why | NO_HOURS,
#         + PLACE_HOURS_DEFAULT (a no-time visit's start inside the hours),
#         PLACE_HOURS_TEXT (reply copy), PLACE_HOURS_NEEDED when none/stale.
#   kit_life.sh errand-classify <title> [--place <name>] [--at HH:MM]
#         [--booked]   READ: errand | appointment | ask | task | other (errand.py;
#         an errand = a no-time task at a place, due by its closing time).
#         appt-add / task-add --at exit 7 (ERRAND_FILE / ERRAND_ASK, nothing
#         written) on an errand; --booked = the owner has a booked time.
#   kit_life.sh errand-plan <id> [...] [--now <UTC>]   READ: ERRAND deadline,
#         latest departure, travel, slack, ok|tight|late (no buffer).
#   kit_life.sh place-region-set <place> <CC> [--source <s>]   069: the
#         country a place is in (agent lookup on PLACE_REGION_NEEDED).
#   kit_life.sh map-region-set <CC> <provider[,provider]|none> [--label <name>]
#         [--source <s>] [--box lat_min,lat_max,lng_min,lng_max]   069: a
#         region's local map apps (looked up); only linkable ones are kept.
#   kit_life.sh map-provider-set <CC> <provider[,provider]>   069: the
#         owner's map pick for a region (MAP_PROVIDER_ASK answer).
#   kit_life.sh map-provider [--json]   READ: regions, local maps, picks.
#   kit_life.sh place-coord-missing   READ: pairs whose 066 coordinates are
#         empty (place-coord-backfill.sh walks it).
#   kit_life.sh place-route-end <place>   READ: one end of a map drive --
#         PLACE_END<TAB>id<TAB>ulid<TAB>name<TAB>base|stay|place<TAB>address<TAB>coord 0|1
#         <TAB>address asked 0|1; unknown -> PLACE_END_ABSENT, exit 3 (travel-resolve.sh
#         --coords-only reads it before driving the map).
#   kit_life.sh place-address-ask <place>   NEEDS_ADDRESS was asked (once per place):
#         place-address-ask<TAB>applied|already<TAB>id; the answer -> place-address <id> add.
#   071 module_shopping (shop.py; skill shopping-session). The find request is a
#   ledger: hunt -> rounds -> shown cards. Exit 3 EXISTS, 4 REFUSED (engine
#   gate, nothing written), 5 NEAR_MATCH.
#   kit_life.sh shop-hunt-open <category> --ask "<words>" [--for <person>]
#         [--budget N] [--by YYYY-MM-DD] [--new]   OPENED | RESUMED (one open
#         hunt per category+person) | EXPIRED (exit 3, resume question).
#   kit_life.sh shop-hunt-cursor [<id>]   state, constraints, latest round,
#         picks, dropped directions, rejected items, EXPECT
#         round|verdict|direction|budget_decision|close|reaim|none.
#   kit_life.sh shop-hunt-list [--all|--state s] | shop-hunt-upd <id> [--ask]
#         [--budget N|none] [--by D|none] [--for p|self] [--budget-hard 0|1]
#         [--reopen] | shop-hunt-close <id> --picked <shown>|--abandon|
#         --to-wish <shown> (WISH_NOT_ON until P3) | shop-hunt-del <id>
#         (HUNT_HAS_PURCHASE once owned_item exists).
#   kit_life.sh shop-round-add <hunt> --seen a,b [--blocked c,d] [--assume ..]
#         [--partial "<why>"] [--reaimed] --card '<json>' x3-4   gates:
#         NO_COVERAGE ROUND_SIZE REAIM_DUE MISSING_FIELD UNVERIFIED_CARD
#         DUP_ITEM DUP_DIRECTION DROPPED_DIRECTION REJECTED_ITEM SHOWN_BEFORE
#         OVER_BUDGET(hard); prints the round render (COVERAGE, CARD, ASK).
#   kit_life.sh shop-round-show <hunt> [<n>] | shop-round-upd <round> ...
#   kit_life.sh shop-verdict <hunt> --pick s[,s] | --reject s[,s] [--scope
#         round|item] | --reject-all | --default s | --closest s
#         [--verbatim ".."] [--round n]   BAD_SLOT lists the valid slots.
#   kit_life.sh shop-shown-list <hunt> | shop-shown-void <shown_id>
#   kit_life.sh shop-cat-list [--all] | shop-cat-add <token> [--display ..]
#         [--consumable 0|1] [--checks a,b] [--new-confirmed] | shop-cat-upd
#         | shop-cat-retire | shop-cat-del (CAT_IN_USE when referenced).
#   kit_life.sh shop-item-upsert --category c --name .. [--brand] [--variant]
#         [--url] [--image] [--new-confirmed] | shop-item-find "<w>" |
#         shop-item-upd <id> [--alias ..] | shop-item-merge <from> <into> |
#         shop-item-del <id> (ITEM_IN_USE when shown).
#   kit_life.sh shop-capture <item_id> --purpose <dish/event> --size <label>
#         [--status picked|in_cart|ordered|bought] [--on YYYY-MM-DD]
#         Photo selections / carts: shop-item-upsert then shop-capture;
#         preserves package facts and purpose without inventing payment.
#   kit_life.sh shop-stock-find "ingredient"
#   kit_life.sh shop-stock-set OWNED_ID QUANTITY --unit pack --unit-size 80 --size-unit g [--storage fridge|freezer|room]
#   kit_life.sh shop-stock-use ITEM_ID QUANTITY --unit pack --key MESSAGE_ID
#   kit_life.sh shop-stock-empty ITEM_ID --key MESSAGE_ID
#   kit_life.sh shop-payment-match SPEND_ID [--captures ID,ID] [--storage fridge|freezer|room]
#         Captures/purchases accept --quantity COUNT --unit pack --unit-size SIZE --size-unit g.
#         meal-add accepts --from-stock ITEM_ID --stock-quantity COUNT --stock-unit pack.
#   kit_life.sh shop-capture-find [item words] [--purpose dish/event]
#         | shop-capture-upd <capture_id> [--status ...] [--size ...] [--storage fridge|freezer|room]
#         Default day: LIFEKIT_CONTEXT_DATE (conversation day), else local today.
#   072 module_shopping P2 (shop.py; skill shopping-log). Price has ONE home:
#   the linked spend_entry when the ledger link is on (config shop_ledger_link,
#   default on), else owned_item.price. Exit 3 = EXISTS / LEDGER_EXISTS.
#   kit_life.sh shop-bought [--hunt H | --shown S | <item> | --name n
#         --category c] [--on D] [--store s] [--link u] [--price N] [--size L]
#         [--online 0|1] [--link-spend id | --new-spend] [--new]
#         [--storage fridge|freezer|room]   fills
#         store/link/price from the hunt's picked card, MISSING + ASK (one
#         line), LEDGER spend|off|no_price, HUNT_CLOSED, NOTICE withdrawal_kr
#         (online, region KR: config shop_region or the home place).
#   kit_life.sh shop-owned-add [--staple] [--storage fridge|freezer|room] | shop-owned-find "<w>" | shop-owned-list
#         [--category c] [--status s] | shop-owned-upd <id> [--satisfaction]
#         [--verbatim] [--fit] [--status] [--price N] [--refund] ... |
#         shop-owned-retire <id> | shop-owned-del <id> [--keep-spend |
#         --with-spend] (OWNED_HAS_SPEND while linked).
#   kit_life.sh shop-measure-add <owned> part=cm [...] [--replace] |
#         shop-measure-list [<owned>] | shop-measure-del <owned> <part>|--all
#         parts: total_length shoulder chest_half waist_half hip_half
#         thigh_half rise hem_half sleeve (garments only, NOT_GARMENT).
#         Body sizes are body facts: log-metric <date> chest_cm|waist_cm|
#         hip_cm|shoulder_width_cm|inseam_cm|arm_length_cm|foot_length_mm <v>.
#   kit_life.sh shop-taste-add <cat> --axis a --value "<w>" --polarity
#         like|avoid [--replace] | shop-taste-list [<cat>] [--all] |
#         shop-taste-upd | shop-taste-retire | shop-taste-del.
#   kit_life.sh shop-want --ask "<w>" [--need runout|broken|event|deadline]
#         [--by D]   GO_FIND | OFFER_COOLOFF (+3 CHOICE) | COOLOFF_PENDING;
#         shop-want-answer --ask "<w>" --choice now|later|reflect   later =
#         ONE reminder task (+shop_cooling_days, default 7, at
#         shop_cooloff_at), find-first.
#   kit_life.sh shop-size-draft --hunt H | --category c --chart '<json>'
#         [--brand b]   SIZE_DRAFT basis=owned|body|band, FIT_SHIFT,
#         SIZE_OUT_OF_CHART | SIZE_NEED <token> + ASK | SIZE_NONE gift.
#   kit_life.sh resource-add --kind env --name "<place>" --detail
#         '{"venue":"gym|home|other","equipment":[...]}' [--source S] [--json]
#         one resource row such as a workout location. If an active row with the same (kind,name) exists, it is updated.
#   kit_life.sh resource-list [--kind K] [--all] [--json]
#   -- 074 consult anchor (consult_anchor.py): every consult answer lands in
#      the kit; --anchor <domain>:<question> [--said W] on a write verb
#      records where (consult_answer), same transaction --
#   kit_life.sh resource-add --kind env ... [--place <id|name>] [--address A]
#         [--lat D --lng D] [--new-confirmed]   env = a kit place
#         (home -> base; found -> linked; none -> created; near -> NEAR_MATCH)
#         | resource-add --kind equipment --name <tool> --detail '{"carry":true}'
#   kit_life.sh resource-place-link <id> [--place P] [--address A] [--lat --lng]
#   kit_life.sh resource-equipment <id> --set|--add|--remove a,b
#   kit_life.sh constraint-add ... [--care '<json>']  |  constraint-care
#         (<id>|--key K) (--care '[{"drill":..,"when":before|after|anytime|
#         heavy_sets,"minutes":N,"for":..,"words":..}]' | --clear)
#   kit_life.sh preference-add --topic T --item I [--detail '<json>']
#         [--note W] [--polarity negotiable|inviolable] [--replace]
#         | preference-list [--topic T] | preference-retire <id>
#   kit_life.sh availability-add --domain D --days MON,WED (--from HH:MM
#         --to HH:MM | --anytime) [--replace] | availability-list | -retire
#   kit_life.sh diet-target-set (--deficit N|--surplus N|--from-config)
#         [--protein G]   ledger_constraint nutrition first, then config
#   kit_life.sh consult-answer-add --domain D --question Q --landed TABLE:REF
#         [--words W] [--replace]  |  consult-answers [--domain D] [--all]
#         why-add / goal-add / goal-set also take --anchor D:Q [--said W]
#   -- 075 ledger v6 (ledger_v6.py / ledger_diag.py): one export in, one landed
#      ledger out; the agent never opens the database, parses a file or sums --
#   kit_life.sh ledger-import <file> [--password-stdin] [--storage fridge|freezer|room]   parse, canonical
#         payment methods (account | card | wallet), classes (own move, top-up,
#         card bill, pass-through, saving, loan, meal points), import identity +
#         bucket reconcile with the rows already there, land, streams.
#         JSON: events new attached same first last classes methods streams
#   kit_life.sh ledger-diagnosis [--month YYYY-MM] [--today YYYY-MM-DD] [--json]   the diagnosis of
#         the last full month: income, regular vs variable money out, saved
#         money, levers (rule + amount), the one question candidate
#   kit_life.sh funding-evidence <card>   read-only product/bill funding proof
#   kit_life.sh bank-evidence <account>   read-only bank proof, guesses and own-row clues
#   kit_life.sh purpose-evidence [--today YYYY-MM-DD]   read-only 3-month purpose scope and real rows
#   kit_life.sh method-merge <source> <target>   owner-confirmed same instrument;
#         repoints entries, funding and fixed costs; retains source names as aliases
#   kit_life.sh ledger-find <text> [--month M] [--raw --file F]   a payment in
#         the ledger / streams / the last file ("where did my phone bill go")
#   kit_life.sh stream-list [--all] | stream-reconcile [--month M] |
#         stream-stop <id> [--said W] (the owner's word only) |
#         stream-keep <id> must|reducible|droppable | stream-set <id>
#         amount|name|class|state V | stream-merge <id> <into> |
#         stream-link <id> <kind> <ref>
#   kit_life.sh funding-set <wallet> <source> [--default] [--sub S] |
#         method-scope <name> personal|business | ledger-card-answer <spend>
#         company|mine | ledger-state | ledger-dedupe | ledger-reset
#         --dry-run|--yes | ledger-restart --dry-run|--yes (reset + onboarding
#         state / recording-from archived together; refuses if nothing to reset)
#   kit_life.sh spend-link <spend> <kind> <ref> | spend-unlink |
#         spend-person <spend> <person> | spend-link-rule-add --kind K --ref R
#         [--method M --weekday 1-5 --time HH:MM-HH:MM --merchant T --cat C
#         --class C --min N --max N --said W] | spend-person-rule-add --person P
#         ... | spend-link-rule-list | spend-link-rule-off <id> |
#         spend-link-sum <kind> [ref] [--month M]   kinds: person venue
#         workout meal supplement gift shop_item owned_item -- each module
#         reads the money spent on its domain
#   kit_life.sh spend-category-list [--since YYYY-MM-DD] [--sum] [--json]
#         active expense categories, most spent first; --sum = the total
#         (ledger onboarding buttons)
#   -- ledger balances (ledger_balance.py): readings on the instrument's
#      entity, hand (declared) / auto (measured) kept apart --
#   kit_life.sh balance-set <instrument> <amount> [--as-of D] [--auto
#         [--source S]]  |  cash-set <amount> [--as-of D]
#         |  card-bill-set <card> <amount> --due D [--as-of D]
#   kit_life.sh balance-show [--today D] [--stale-days N] [--say] [--json]
#         latest reading + age per instrument, MISSING when none (never 0),
#         flow since + estimated (labelled; own transfers are not in flow)
#   kit_life.sh balance-stale [--tsv]   missing / older than 7 days (weekly)
#   kit_life.sh card-bill-month [YYYY-MM] [--say]   bill reading due that
#         month, else recorded card spend (said as spend, not the bill);
#         with installments: estimate = one-off spend + charges due that month
#   -- card installments (ledger_installment.py): entity per purchase owned
#      by the card's entity, terms as measures; remainder on the first month --
#   kit_life.sh installment-add <card> <total> <months> [--first YYYY-MM]
#         [--rate PCT] [--name N] [--date D] [--spend ID]
#   kit_life.sh installment-list [--month YYYY-MM] [--all] [--say]   n/N,
#         this month's charge, remaining, ends; per-card monthly load
#   kit_life.sh installment-done|installment-cancel <ref> [--date D]
#   kit_life.sh installment-detect [--say] | installment-confirm <spend:N|
#         intake:N> [--months N] [--first] [--rate] | installment-dismiss <ref>
#         candidates from spend notes / SMS / export text, never auto-added
#   -- ledger records profile (ledger_profile.py, read only; onboarding v5) --
#   kit_life.sh ledger-records | methods-seen | fixed-detect
#         | flow-picture [--months N]   JSON: span + pending import count;
#         methods with monthly average / top merchants / kind / bill account
#         / twins (alias, normalized name, same use) / role (salary_fixed |
#         living | saving | business; owner's word else inferred); recurring candidates (monthly, variable, yearly, saving,
#         income + payday shift); monthly income / fixed / saving / regular /
#         irregular / surplus over the last full months with records
#         (+ money moved in from own securities / savings accounts, the
#         deficit split covered / unexplained)
#   kit_life.sh spend-habits [--json]   the records' year by category after
#         twins / own-account moves / card bills / pay charges are out;
#         money kept (securities / savings / exchange) summed as saving;
#         loan principal + interest summed apart; person-to-person
#         transfers (remit) apart; rent filed as a loan is housing
#   kit_life.sh recurring-summary [--json]   <= 100 lines (merchant, months
#         seen, amount range, category, method, rule verdict) the agent
#         reviews for merges / category fixes / fixed vs variable
#   kit_life.sh sub-tiers [--month YYYY-MM]   tiered / usage subscriptions
#         (subscription_tiers.json): each charge tagged tier | usage (scope
#         kept), per-month plan / usage / tier, tier changes
#   kit_life.sh fixed-add ... --find-first   same direction + normalized name
#         exists -> EXISTS<TAB>id, exit 3, nothing written  |  fixed-list --json
#         Explicit differences add CORRECTION<TAB>JSON on a separate line.
#   kit_life.sh fixed-correct <name|id> field=value [...] [--direction expense|income] [--json]
#         Fields: cycle amount next_due name. Existing rows only; relay say.
#   kit_life.sh body-segment [--json]   InBody segmental lean mass (lean_<site>_kg)
#         latest value + percent versus the standard on the same day's result sheet (lean_<site>_pct, only when present).
#   kit_life.sh log-metric <date> <metric> <value> [note]   upsert one measurement time-series point
#         A matching health baseline_pending goal adds GOAL-MOVE<TAB><JSON>:
#         the existing goal-interview --next move, for this turn's goal handler
#         and calorie-fold refresh even when cached goal.done is true.
#   kit_life.sh trend <metric> [--window <days>] [--json]   trend display primitive (shared across kits)
#         one line for a single metric: latest value + direction (up/down/flat) + delta vs previous + delta over the whole window.
#         only metrics registered in TREND_REGISTRY (kit_life.py): weight_kg
#         skeletal_muscle_kg fat_mass_kg body_fat_pct kcal_intake. If an unregistered metric is
#         given, shows the registered list and exits with code 1. --window overrides the default window (days)
#         with an integer number of days (7 or 7d) (default: 84 days = 12 weeks for weekly-point types, 7 days for daily-multi types).
#         it does not know what the values mean -- it only says up or down, never good or bad.
#         with --json, outputs a structure (for callers) containing source/point_count etc.
#   -- pain/form faults (047, measurement axis). pain.py verbs and flags as is ----------------
#   kit_life.sh pain-add --exercise <slot> --pain <0-10> [--site <site>]
#         [--side L|R|both|NA] [--load kg] [--set-no N] [--rir N]
#         [--rom setup|descent|bottom|ascent|lockout|other] [--fault <string>]
#         [--action load_drop|substitute|stop|continue|form_cue] [--session front A]
#         [--note ...] [--ts 'YYYY-MM-DD HH:MM'] [--no-link]
#         records one event. If exactly one row in that day's workout_sets matches (set number, weight),
#         it is attached as set_ref (at that moment the set row is the source of truth for load/set/rir);
#         otherwise it is attached to that day's session that has sets, and if there is none, it is not attached.
#         --site is the promotion axis. If omitted, it is flagged as NO_SITE and is not picked up by pain-candidates
#         (even if events pile up, it can never become a standing constraint).
#   kit_life.sh pain-list [--exercise X] [--site S] [--unsited] [--days N] [--open]
#   kit_life.sh pain-recent [--days N]        unresolved events (for post-session reporting)
#   kit_life.sh pain-resolve --id <N|ulid> [--guardrail ...] [--note ...]
#         [--program-change ...] [--site <site>] [--reopen]
#   kit_life.sh pain-show --id <N|ulid>
#   kit_life.sh pain-link --id <N|ulid> [--set <workout_sets.id>]
#         attaches the join later to an event whose set was recorded afterwards (auto-matches if --set is omitted).
#   kit_life.sh pain-audit [--window-days 30] [--threshold 3]
#         recurrence pattern scan. Linked rows are grouped by canonical slot name, so mixing Korean/English
#         does not split the groups (F34).
#   kit_life.sh pain-candidates [--weeks 12] [--min-events 3] [--all]
#         promotion surface: number of events per site + whether a ledger_constraint covers that site.
#         * Read-only. Never writes to ledger_constraint --
#         a standing constraint is a safety item confirmed by the owner.
#   -- ingested-records ledger (057). Shared ledger used when a module moves transporter events into kit rows ----
#   the kit does not read the transporter -- reading/interpreting/pulling is the module's job. No backfill:
#   events before consent, and kinds without consent, are rejected by both the verb and the trigger (exit 6 REFUSED).
#   kit_life.sh ingest-consent <source> <kind> [--off] [--module M] [--json]
#         called by the module onboarding at user approval (not a manual operator step). approved_at=now,
#         not retroactive. If turned on again after --off, approved_at is the new time -- nothing comes in while it was off.
#         CONSENT source= kind= state=on|off|none approved_at= verdict=NEW|SAME|RESUMED|REVOKED|NONE
#   kit_life.sh ingest-check --source S --kind K --occurred-at TS   ALLOW | REFUSED <reason>(6)
#         ask before writing a domain row (workout-add/log-metric/spend-add).
#   kit_life.sh ingest-put --source S --kind K --id X --occurred-at TS
#         [--target-table T] [--target-id N] [--hash H]
#         NEW | SAME (writes nothing) | CHANGED (updates the same line, revision+1) | REFUSED(6)
#   kit_life.sh ingest-get --source S --kind K --id X     NONE | table<TAB>target<TAB>hash
#   kit_life.sh ingest-get --source S --kind K [--mark-pulled] [--json]
#         CURSOR consent= floor=(approval time: lower bound of occurred_at) since=(last pull, floor if none)
#         last_occurred_at= refs= ; exit 6 without consent. --mark-pulled = records this pull.
#   kit_life.sh ingest-reset --source S [--kind K ...] [--apply] [--force]
#         Dry-run by default, archive before removing proven ingest effects.
#         Active source consent or ambiguous provenance refuses (6).
#   kit_life.sh ingest-reset-undo --reset-id R
#         Restore exact archived values; refuse if records changed after reset.
#   kit_life.sh ingest-provenance-import --evidence FILE [--apply]
#         Verify cited offline backup hashes and reconstruct legacy effects; audited dry-run default.
#   kit_life.sh ingest-provenance-import-undo --import-id I
#         Remove unchanged imported effects; undo an intervening reset first.
#   kit_life.sh ingest-link [--json]   live HealthKit consent + app link step 1 (read only)
#   kit_life.sh ingest-status [--source S] [--kind K] [--json]   INGEST ... refs= changed=
#   kit_life.sh metric-register --token T --scope entity|domain|block|place_link
#         --accrual accrued|observed|derived --unit U --owner-module M
#         the module registers the metric tokens it writes. OK NEW | OK SAME | CONFLICT(4, not overwritten).
#         times must be ISO-8601 with a timezone (Z or +09:00) only -- times without a timezone are rejected.
#   -- muscle fatigue (056). Not stored -- computed at query time from sets x muscle map x decay ----------
#   kit_life.sh muscle-state [--at 'YYYY-MM-DD HH:MM'] [--all] [--json]
#         [--exercises name[:sets],... | --session-type <id|code> | --nodes n,n]
#         residual fatigue per muscle node (residual/dose/%/state/recovery ETA) + evidence (when, which exercise).
#         SHOW line = display grouping (detailed site names; the parent name only when several details are tired together;
#         the back is split into trapezius/latissimus/erector spinae). If a planned session is given,
#         LEVEL line = level (none|light|moderate|heavy -> prep_bump|swap_package|
#         routine_change). There is no "rest" level. Exercises without a map get COVERAGE_HOLE
#         (it does not claim there is no fatigue), and cardio without sets gets NOT_COUNTED.
#   kit_life.sh muscle-week [--week YYYY-Www] [--json]
#         weekly TOP3 most-used sites, days used again while not fully recovered (OVERLAP), function check
#         (single-leg stance/rotator cuff-scapula/core/gluteus medius/calf-ankle) set counts --
#         if the workout list has no matching exercise at all, NO_EXERCISE.
#         FUNCTION_DIRECTION on|off = whether there is a function strand the user built themselves (the 055 user strand
#         has unilateral_share_sets / zero_load_control_share_sets).
#         if off, the pack's weekly retrospective does not emit the function-check line.
#   kit_life.sh body-signal-add --site <muscle node> --sensation stiff|tight|sore|pain
#         [--side L|R|both|NA] [--pain N] [--exercise X] [--note ..] [--ts ..]
#         a body signal such as "hamstrings stiff". If the same site x sensation exists within 24h, that row is updated (find-first).
#         stiff/tight/sore make that site read one step more conservatively as 'not fully recovered' for 72h.
#         only pain goes up to the injury promotion surface (pain-candidates).
#   kit_life.sh body-signal-list [--days N] [--site S] [--open] [--with-pain] [--json]
#   kit_life.sh body-signal-resolve --id N  /  body-signal-del --id N  (pain events are rejected)
#   kit_life.sh exercise-add --name <snake> --movement compound|isolation
#         --load-type freeweight|machine|cable|bodyweight [--machine <ulid>]
#         --pattern <pattern> (--muscle node:primary|secondary ... | --motion <motion> [--grip G])
#         [--cost high|med|low] [--stabilizes node ...] [--unilateral] [--update]
#         exercise creation gate. Without a prime-mover muscle, rejects naming the missing field. With --motion,
#         fills the muscle map as a draft and the cost by heuristic, registering with zero questions,
#         then confirms once at session end with exercise-drafts -> exercise-confirm. The same name gives
#         EXISTS(3). The DB layer is the 056 trigger (rejects ax_exercise INSERT without map + cost).
#   kit_life.sh exercise-drafts [--since 'YYYY-MM-DD HH:MM'] [--json]  /  exercise-confirm --name X
#         --since = only exercises created after that local time (to confirm drafts made during the session). created_at in the JSON.
#   kit_life.sh exercise-tag-del --name X --group G --value V
#   kit_life.sh workout-unclassify <workout_id> <category> <subtype>  remove one classification link
#   kit_life.sh targets --burn N          eff_goal bmr neat deficit protein_goal (one space-separated line)
#         omitting --burn = reads that day's (--date, default today) actual burn (064, previously 0).
#         for the baseline only, use --burn 0. burn_known= is appended at the end of agg-day / body-state:
#         0 = worked out but kcal not recorded -> the target is base (only surfaced, judgment is the owner's).
#         only when computed with code defaults because no stored body numbers exist, a second line
#         "BODY_STATS_DEFAULTS n <key list> -- ..." follows (2.20.0).
#         the first line is unchanged -- `read -r a b c d e <<< "$(... targets)"` still works as is.
#   kit_life.sh dump                      equivalent of sqlite3 .dump (for backup)
#   kit_life.sh check [--db path]         read-only integrity/version report (DGN-672; backup gate / restore verify)
#   kit_life.sh snapshot [--label L] [--out PATH] [--db PATH]
#         WAL-safe binary copy of the live DB (SQLite backup API; never cp the .db
#         alone -- commits in -wal are missed, and a .db copied back over a live
#         -wal/-shm corrupts it: 2026-09-23). Default out: <real db>.snap-<label>-<ts>.
#   kit_life.sh backup run [--force] | list | restore <YYYYMMDD-HHMMSS|YYYYMMDD>
#         Kit-owned local backup of the kit DB into <crew dir>/backups/kit_life-YYYYMMDD-HHMMSS.db
#         (local time, never overwritten; backup API, integrity_check, atomic rename; run skips
#         when unchanged; keeps newest 30 + newest of last 8 Sundays + all <24h, restore-pre
#         newest 5; restore <date> = newest copy of that day). No timer: the kit takes one itself right before
#         its data-losing verbs (and stops if it fails). Local only: no git, no remote.
#   kit_life.sh snapshot-restore <snapshot> --confirm [--db PATH] [--allow-version-change]
#         Restores CONTENT in place through the backup API (live file, -wal/-shm and
#         symlink untouched). Gates: snapshot integrity ok, same user_version as live,
#         safety snapshot of live first (.snap-pre-restore-<ts>), integrity after.
#         2.20.0: added a body_stats_defaults=<comma key list> line. This is where a machine notices
#         whether body numbers have gone missing (empty value = normal). The exit code does not move --
#         a brand-new instance that has never measured anything is legitimately in this state too.
#   kit_life.sh inspect "<SELECT ...>" [--include-cancelled] [--include-retired] [--json]
#         THE way to read raw tables (dev/inspection). Live-only by default: TEMP VIEWs shadow
#         block/timeblock/sub_event (cancelled) and place/travel_rule/routine_def/carry_item/
#         life_why/ledger_goal (retired) with the kit's own live predicates; main.<table> is
#         the raw table. Read-only, no -wal/-shm side files, one SELECT/WITH/PRAGMA table_info.
#         TSV with header (or --json); stderr names the active shadows. Never open the DB by hand.
#   kit_life.sh source-set|source-list|intake-add|intake-list|intake-resolve|
#         match-rule-set|match-rule-list|import-csv|ledger-archive-reset|
#         intake-forget|intake-count|spend-block                        (059 / 2.34.0)
#         Kit intake layer. JSON on stdout, exit 0/2. Full table: INTAKE.md.
#         intake-add --hold is always pending (held), with no auto-exclusion, linking or confirmation.
#         intake-resolve ... [--spend-id N] [--scope personal|business|unknown].
#         ledger-archive-reset --dry-run -> {"status":"dry_run","count":N} (read).
#         reads (no lock): source-list intake-list match-rule-list intake-count spend-block.
#   kit_life.sh method-add <name> <kind> [aliases] ...   4th output column = entity id (2.34.0:
#         attaches the entity + ko label by find-first in the same transaction; if it cannot attach, empty column + stderr)
#   kit_life.sh method-list [--json]   --json: id name kind aliases[] billing_day
#         linked_account_id entity_id (read)
#   kit_life.sh method-alias-add <id|name> <alias> [<alias> ...]   merge aliases (duplicates skipped,
#         aliases used by another method are rejected). Output JSON {id,name,aliases,added}
#   kit_life.sh retro-sections --lane daily|weekly [--mode line|section] [--json]  (2.28.0)
#         Retro extension point: runs the module commands registered in
#         service/*/retro-sections.tsv. Kit row: module_core axis-lapsed (weekly only).
#         Section mode caps each provider at 3 lines. Fail-open. No DB access.
#         --mode attach (2.46.0-dev.10): only rows flagged `attach` in the lanes
#         column; prints photo<TAB>path<TAB>caption + one merged buttons<TAB><json>.
#         Contract: database/retro_sections.py.
#         2.38.0: --lane morning; --mode grid (weekly flow grid rows); a row's
#         optional 3rd column names its lanes (default daily,weekly);
#         --role domain drops the kit's own rows; --skip-module <key>.
#   kit_life.sh scope-self [--json]   (2.38.0) this instance's brief/retro scope:
#         role=main|domain agent= owns= others_own= skip_modules= task_scope=
#         leader_root=. Read only. task-find/-overdue/-done-between
#         --owning-agent now also take a comma list (task_scope).
#   kit_life.sh task-add <title> [due_date] [note] [--place <name>]
#         [--at HH:MM] [--dur <minutes> | --end HH:MM] [--project <id|title>]
#         register a task. output: id<TAB>title<TAB>due<TAB>done|todo
#         with --at, a TIMED task at that date/time (shown on the calendar); without it, the existing all_day/untimed.
#         no --dur/--end: START ONLY is stored (zero-length; an unstated end is never
#         invented; the card reads "18:00 title"). --place attaches travel/prep.
#         with --project, immediately links to project_block in the same transaction as creation (2.24.0
#         project axis). Accepts a numeric id or an exact title; if not found, rejects on the spot
#         (non-zero exit) -- no silent skip, no guessing a similar title. If omitted, byte-identical
#         to before.
#   kit_life.sh task-find [date|all|keyword] [--owning-agent <name>]
#         task list TSV (same 4 columns). Default all, archived excluded.
#         if --owning-agent is omitted, reads TASK_OWNING_AGENT from config/agent.conf and
#         returns only tasks owned by that agent (domain read-scope).
#         if the knob is unset, returns all domains as before.
#   kit_life.sh task-done <id>                        mark as done. Prints the updated row as TSV
#   kit_life.sh task-undone <id>                      revert to not done. Prints the updated row as TSV
#   kit_life.sh task-reschedule <id> <YYYY-MM-DD> [--at HH:MM | --all-day] [--end HH:MM | --no-end]
#         --end HH:MM sets the end, --no-end clears it to start only (delete + recreate is
#         never the workaround). appt-upd <id> end_at="YYYY-MM-DD HH:MM" changes the end;
#         appt-upd <id> end_at= (empty / none) clears it.
#         change the due date. Prints the updated row as TSV. Only the date changes and the block kind stays --
#         a task that had a time keeps the same time on the new date, an all-day task stays all-day.
#         to change the kind, be explicit: --at HH:MM (specify a time) / --all-day (make it all-day)
#   kit_life.sh task-postpone <id> <time text> [--now ISO]
#         Resolve a clock against now, then move the existing task row.
#   kit_life.sh task-undate <id>                      remove the due date and return it to an open row with no date
#         (2.24.0). The place where "later" in the retrospective lands -- task-reschedule requires a date, so there was
#         no way to express "someday, but no date yet". The row stays open
#         and keeps showing in task-find / task-untimed-open. Recurring-event instances are rejected (non-zero).
#         prints the updated row as TSV (same 4 columns, due is empty).
#   kit_life.sh task-retitle <id> <new_title>         change the title. Prints the updated row as TSV (same 4 columns)
#   kit_life.sh task-archive <id>                     archive (soft-delete) -- hidden from find/overdue
#   kit_life.sh task-overdue [--before YYYY-MM-DD]     list of past-due incomplete tasks TSV (before the given date, default today; archived excluded)
#   kit_life.sh task-untimed-open [--suggest] [--owning-agent <name>]  list of open untimed (floating) pieces TSV (id title updated_local).
#         --owning-agent: owner read-scope; omitted -> TASK_OWNING_AGENT (same rule as task-overdue).
#         pieces without start_at -- a surface that every other task query (overdue/day-view) misses.
#         with --suggest, the 4th column is the matching active project title. If the project_id column (migration 027)
#         exists, that match is persisted into timeblock.project_id as a silent auto-link
#         -- no user confirmation, already-linked pieces are not overwritten (measure-first). On pre-027 DBs
#         the column is absent so the save is silently skipped and it runs read-only (runtime column detection, no-op).
#   kit_life.sh tasks-by-project [--open] [--since <YYYY-MM-DD>] [--project <id|title>]
#         per-project task group TSV (project_id title task_id task_title status link_source).
#         link_source: 'direct' (that block is linked directly via project_block) or
#         'routine' (no direct link, reached only through the routine_def.project_id that block came from
#         -- a DERIVE read, so stored values need no fixing when a routine is newly attached to a project or retired,
#         not stored at materialization time). With --open, only open ones.
#         without --since, it dumped the whole history (1,730 rows live) as is and nobody used it
#         -- --since <date> limits to updated_at after that (local) date, --project to a single project
#         (numeric id or title, same resolve as task-add --project). Tasks with no link at all
#         (neither direct nor routine) do not appear in this verb -- it is a JOIN surface, not
#         a task list. Without the project_id column (027), prints nothing (clean no-op).
#   kit_life.sh project-link <event_id|event_ulid> <project_id|title>
#         links a project to an existing event after the fact (when --project was missed at creation, or when the retrospective
#         ties last week's work to a project). Because of ux_project_block_1n (UNIQUE(block_id)),
#         a block has only one project -- re-linking an already linked block
#         replaces the existing link (REPLACE, not merge). Rejects if the project is not found. Output: event_id event_ulid
#         project_id project_title
#   kit_life.sh project-unlink <event_id|event_ulid>
#         removes the link. Succeeds even for an event with no link (idempotent) -- the 3rd column (0|1)
#         only distinguishes whether anything was actually removed. Output: event_id event_ulid had_link(0|1)
#   kit_life.sh task-done-between <from> <to>         tasks completed within a period TSV (to excluded; for weekly retrospective)
#   kit_life.sh event-window <from_utc> <to_utc> [kind]  timed events within a time window TSV (for remind, read-only)
#         cols: ulid kind title start_at end_at status notify_policy notify_lead_min place(DGN-579) people(052) retro_line(2.24.0)
#         retro_line is the last column. Empty string = that event has never received a retrospective line --
#         counts the "events not yet recorded" in the window with a single call (no join needed).
#   kit_life.sh day-card [--date YYYY-MM-DD] [--tz <zone>] [--tz-offset <hours>]
#         [--now <UTC ISO>] [--plain] [--exclude-prefix <p[,p]>]        (2.25.0)
#         THE day surface. Read-only -- creates nothing and stamps nothing.
#         travel blocks do not appear as rows. They become the explanation of the gap between two rows, and that line
#         carries both the time spent and the time remaining:
#             09:00-17:30 Office
#               -> travel 30 min - prep 15 min - slack 15 min
#             18:30-20:00 Gym
#         every bridge the gap swallows gets a name -- getting ready to go out (home prep, DGN-305) -
#         travel - prep (arrival buffer, LIFEKIT_APPT_BUFFER_MIN). 0-minute tokens are not printed.
#         remaining time: N min slack / exactly on time (exactly 0) / N min short.
#         if travel time is unknown, it is not turned into 0 and not estimated -- "travel time undetermined -
#         N min free" (deliberately avoids the word 'slack'). What to do goes into the place-gap
#         lane as is.
#         all minute calculations happen here (day_timeline). Only finished lines go to the model.
#         --plain morning-briefing block ('- ' bullets) / default pinned dashboard card
#         (header + markers: past [past] / now [now] / remaining [remaining]). If there are no rows, empty output + exit 0.
#   kit_life.sh day-card --pin [--date YYYY-MM-DD] [--tz-offset <h>] [--now <UTC ISO>]
#         [--exclude-prefix <p[,p]>]                                     (2026-10-02)
#         The PINNED day card (routines/bundle/day-card.sh). Tasks carry
#         '[ ]'/'[v]' markers, today's tasks then the two oldest overdue
#         and 'N more', scoped to the agent's crew. The schedule includes
#         stays and appointments in time order. Pin order:
#         date -> week grid + appointment list -> today's tasks -> today's
#         schedule -> other registered today modules. One quote per module
#         block; unnumbered rows use bullets, checkbox/number markers stay.
#         Travel stays directly above its schedule row in that block.
#         The week grid counts appointments only, with [today] in the
#         weekday row. Headings are bold outside quotes. The text is bridge
#         sanitizer input. Empty sections are omitted; an empty card clears
#         the pin. Shared SDK contract: sot/PIN-LAYOUT.md. Read only.
#   kit_life.sh day-card --today [--date YYYY-MM-DD] [--now <UTC ISO>]   (2026-10-07)
#         THE answer to a today-list ask (today's tasks / list / schedule): the --pin
#         card without the week section, byte for byte. Relay it verbatim,
#         at most one line of your own on top; never compose a timeline
#         from rows. event-day <date> ends with this same card (2026-10-07).
#   kit_life.sh week-calendar [--cells v1,..,v7] [--marks m1,..,m7]
#         [--today MON..SUN|1..7|YYYY-MM-DD] [--lang <code>] [--rule]     (2026-10-02)
#         THE week-strip renderer (base implementation for every pack). No
#         database. Mon..Sun, exactly 7 comma-separated fields:
#           --cells  count (0 = none glyph, 1..9, >9 = over glyph) or a code
#                    (first Hangul syllable / first letter or digit)
#           --marks  today | done | empty -> third row (dropped if all empty)
#           --today  one 'today' mark (merged over --marks)
#           --rule   '-' lines above and below, exactly the row width
#         Layout + glyphs are copy (day.week.*): ko full-width cells joined by
#         two spaces, en half-width joined by one space. Output: the lines.
#   kit_life.sh event-card <id> [<id> ...] [--removed <id[,id]>] [--now <UTC ISO>]
#         [--tz <zone>] [--tz-offset <hours>]                               (2.28.0)
#         write-confirmation card. Read-only. One card per item (date header + one '> ' row line),
#         the row is byte-identical to the line day-card prints for that item. --removed items
#         get ' <- cancelled' appended. The appointment write verbs (appt-add/upd/person/person-rm/
#         cancel/del, presence-add/move/cancel/revive, task-add/reschedule/
#         retitle) append the same block to the end of their own output:
#             CARD_BEGIN <n> / cards (separated by blank lines) / CARD_END / CARD_RELAY <directive>
#         the first line (the existing result line) and the machine signal lines stay in front as they were.
#   kit_life.sh event-retro-set <event_id|event_ulid> <line>
#         Stores one retro line on the event (replacement state, not a log). Output: id<TAB>ulid<TAB>line.
#   kit_life.sh retro-items <YYYY-MM-DD> [--no-rating]                  (retro batch)
#         The daily retro walk as items (JSON). Nested events fold into ONE item:
#         outing bundle legs, contained_by children, meals attached to the bundle.
#         Per item: id (outer), title, span, carried + lead, question (flow recap),
#         children, rating (one module button row or null), card (rendered turn).
#         talk (visit_talk.py, owner 2026-10-16): a visit WITH PEOPLE gets ONE
#         small-talk line {angle person|event|venue, kind, line, holder?,
#         venue?} -- person (joined / long gap / baby / life fact / birthday)
#         > event (later round / move to a home in the retro line or note) >
#         restaurant (name + food kind, else a venue trait); null = nothing
#         worth a word, talked already, or no people. Unanswered -> question
#         (and card) IS talk.line; answered -> talk.line is the follow-up.
#   kit_life.sh retro-item-set <event_id|event_ulid> <line>
#         The answer on the outer + copied to every child without its own line.
#         Output JSON {id, line, copied, kept}. RETRO_IN_PROGRESS as event-retro-set.
#         An unanswered item whose question was its talk keeps that it was
#         asked (block_attr visit_talk.asked): never asked again.
#   kit_life.sh visit-talk-reply <item id|ulid> "<owner words>" [--dry-run] --json
#         Rule capture of the answer to the talk (no embeddings), clause by
#         clause: venue verdicts per holder (dining-session/verdict_words.tsv;
#         a named party person, a group word -> auto-group, else owner),
#         venue-trait words -> kit_life:venue:<trait>[:<value>]
#         (database/i18n/visit_talk_words.tsv), a clause naming one party person
#         -> that person's note (relationship.db person_facts source retro,
#         ref). Each keeps the owner's words (quote) + ref
#         kit_life:block:<ulid>:visit_talk#<n>; stored as block_attr
#         visit_talk on the visit (no table). Nothing read (a bare "eung") -> nothing
#         written. follow_up is always null: never ask again.
#         {"v":1,"visit","item","angle","verdicts":[{holder,verdict,said_by,
#          quote,ref}],"traits":[{target,quote,ref}],"notes":[{holder,quote,
#          ref,fact_id}],"written","follow_up":null,"target"?}
#   kit_life.sh task-open-today [--owning-agent NAME] [--photo [--offer ID[,ID]]]
#         Today's open task/routine instances + registered aliases (JSON), for the
#         semantic evidence match. Captures append OPEN_TODAY with these rows.
#         --photo arms the proof gate: task-done-today accepts --record-evidence
#         VERB:ID (same-turn dated capture), --photo-evidence OBSERVED-EVIDENCE,
#         --tap TAPPED-TEXT or --said OWNER-WORDS; proof flags are exclusive.
#         Active windows return ACTIVITY_IN_PROGRESS: answer the photo.
#         A clearly finished end-state needs --photo-evidence plus --photo-end-state.
#         ALREADY_DONE has an empty reply: answer the activity, no completion line.
#         --offer posts confirm buttons only outside an active activity.
#   kit_life.sh retro-start "<action or full bridge reply context>"
#         read-only JSON: READY {retro_date, tomorrow, commands,
#         tomorrow_commands, next}; ASK_DATE never defaults to the clock.
#         Dated daily callback = opt:retro:daily:YYYY-MM-DD.
#   kit_life.sh start-tap "<tapped text>" [--message-id N]
#         A tap on a task/routine start card (start_card.py: snooze / help me
#         start / done). The tapped bubble (inbound-context message_id) picks
#         the occurrence; JSON {status DONE|ALREADY_DONE|CHOOSING|SNOOZED|HELP|
#         SPENT|NO_CARD|RETRY, next}. The card is edited in place.
#   kit_life.sh task-skip-today <routine title|alias> [--id ID]
#         Owner chat "<routine> today skip / drop it" (no card tap needed):
#         cancels today's occurrence of that routine exactly like the start
#         card's cancel tap (same CANCELLED JSON + CARD block, undo
#         task-undone <id>). ASK on two open, NOT_FOUND on none; never ask
#         the owner to press a card button.
#   kit_life.sh event-notify <event id|ulid> <default|silent|start_only|N|''>
#         DGN-273 per-event notify override (N = custom lead minutes; '' = reset to default).
#   routine add/update accept notify=default|silent|start_only|N (N = custom lead minutes);
#         task-add / appt-add accept --notify <same values> for one-off events.
#   kit_life.sh appt-add <title> <start_at> [end_at location purpose summary] [--new]
#         [--kind appointment|task|auto] (caller judgment; schedule-add preferred)
#         [--attendance-mode online|in_person|unknown] [--meeting-url <URL>]
#         Caller supplies attendance judgment; only physical places derive travel.
#         [--notify <policy>] [--project <id|title>] [--in <event id|title>]
#         register an appointment (existing signature, first documented here). --project has the same shape as task-add --
#         immediately links project_block in the same transaction as creation, accepts id/title and rejects if not found,
#         byte-identical to before if omitted.
#         --in (2026-09-30, outing = a layer of events): the row is a leg of that
#         event (bundle). Linked in the insert's own txn; travel resolves after
#         the link. Consecutive legs of one bundle get no travel/prep/buffer/
#         return home (card: day.gap.together). Timed only. presence-add too.
#   kit_life.sh routine-retro-skip <routine_id|routine_ulid|recurrence_id> <on|off>
#         Controls only retro questioning; schedule visibility/materialization is unchanged.
#         Output: id<TAB>ulid<TAB>on|off.
#   kit_life.sh routine-for-event <event_id|event_ulid>
#         Resolves an occurrence to its routine definition. Output matches `routine list`:
#         id, ulid, title, cadence, schedule[:time], status, retro_skip(2.24.0).
#         if retro_skip is 1, that routine never appears on the retrospective's question axis (it still shows
#         in the schedule) -- confirms "don't ask me about this routine in retrospectives" with a single call.
#   053 -- carry_item (resource axis): name/container/3 possession states of things carried + routine
#         default packing list + per-event packing list (reusing sub_event kind='prep_item', done=packed).
#   kit_life.sh carry-add <name> [kind=item|container] [possession=has|has_not|unknown] [source=<token>]
#         register an item. Output (7 columns): id ulid name kind possession parent_ulid status
#   kit_life.sh carry-list [has|has_not|unknown] [--all]
#         item list TSV (same 7 columns). By default only status=active; with --all, retired too.
#   kit_life.sh carry-upd <id|ulid> field=value...
#         field: name kind(=item_kind) possession acquired_on released_on possession_as_of status.
#         if possession is changed away from has, parent_id is also cleared to NULL (what you do not have cannot be inside a container).
#         parent_id itself cannot be changed with this verb -- carry-pack only (needs a cycle guard).
#   kit_life.sh carry-pack <item-id|ulid> <container-id|ulid|none>
#         set/unset a container. Self-reference and cycles (that container is already under this item) are rejected.
#         to be packed into a container, item.possession must be 'has'. Output is the same 7 columns as carry-add.
#   kit_life.sh routine-prep-add <routine_id|routine_ulid|recurrence_id> <item_id|item_ulid>
#         add to the routine's default packing list (idempotent). Output: routine_ulid item_ulid item_name
#   kit_life.sh routine-prep-rm <routine_id|routine_ulid|recurrence_id> <item_id|item_ulid>
#         remove from the routine's default packing list. Output is the same 3 columns as add.
#   kit_life.sh routine-prep-list <routine_id|routine_ulid|recurrence_id>
#         routine default packing list TSV: item_ulid item_name
#   kit_life.sh prep-add <block_id|block_ulid> <item_id|item_ulid>
#         attach one packing item to one event (sub_event kind='prep_item'). If already attached, left as is.
#         output: sub_event_id sub_event_ulid block_ulid item_ulid done
#   kit_life.sh prep-rm <block_id|block_ulid> <item_id|item_ulid>
#         detach (tombstone). Output is the same 5 columns as prep-add.
#   kit_life.sh prep-list <block_id|block_ulid>
#         shows items grouped into the shallowest satisfying unit -- if the whole bag is packed, one line for the bag,
#         and only items taken out (parent_id NULL) appear individually. Output: display_item_ulid display_name done required_count
#   kit_life.sh prep-set <block_id|block_ulid> <display-item-id|ulid> <0|1>
#         checks/unchecks one displayed line. If that line is representing a container, the done of
#         all required items inside changes together at once (one checkbox, state per sub_event).
#         output is the same 4 columns as prep-list.
#   kit_life.sh appt-find <date_from> [date_to]         appointment+presence(052) TSV, that LOCAL date window
#         cols: id start_local title location end_local(052) people(052, "Name1, Name2" or empty) retro_line(2.24.0)
#         retro_line is the last column; an empty string means an event that has not yet received a retrospective line.
#   kit_life.sh project-list [--status <S>] [--json]     project list TSV (id title status start end). With --json, a JSON array.
#   kit_life.sh travel-sweep [<YYYY-MM-DD> [<YYYY-MM-DD>]]
#         derives travel/prep blocks for upcoming appointments that have a place. Without arguments,
#         (2026-09-30) Also future hand-entered timed stays (presence) away from home.
#         the next 4 weeks from now (LIFEKIT_TRAVEL_SWEEP_DAYS), one date means that day, two dates mean
#         that range (end date inclusive). Never touches the past.
#         idempotent -- appointments that already have a rule go to exists and nothing is written.
#         appointments retired with travel-rule-retire go to retired and are left untouched.
#         retirement is the owner's expression of refusal -- no automatic path ever reverses it.
#         output: travel-sweep<TAB>id<TAB>result<TAB>location<TAB>origin<TAB>dest
#         unregistered places/durations are not invented but surface as a TRAVEL_PLACE_NEEDED signal
#         (unknown_place|near_place|link_place|no_duration|edge_missing). Once an answer arrives,
#         register with travel-place-add / travel-edge-add and rerun to derive.
#         the signal's location column is the same string as the stored place name -- passing it as is
#         as the travel-edge-add argument attaches it to the same place row.
#         link_place = the place column holds only a map link. A link is not a name, so
#           a place row cannot be created -- read the name with place-manage's map_search.py --link
#           and fix it in with appt-upd <id> location=<name>.
#         virtual_place (meet/zoom link) has nowhere to go, so it does not surface as a signal.
#   kit_life.sh place-gap [--all] [<YYYY-MM-DD> [<YYYY-MM-DD>]]
#         Read-only. Picks out upcoming appointments **with no travel time set**.
#         travel-sweep is a verb that writes, so it cannot run from a briefing/cron. This writes
#         nothing -- it does not create places, stamp place_id, or enqueue anything.
#         Output: place-gap<TAB>id<TAB>reason<TAB>local time<TAB>title<TAB>place<TAB>to-do
#               place-gap-summary<TAB>scanned=N gaps=N since=... until=...
#         Reason: link_only|no_place|no_duration (= gap) / virtual|retired|ok
#         By default only gaps. With --all, non-gaps also appear, each with its reason.
#         A retired appointment is not a gap -- it is the owner's decision, not something to fix.
#   kit_life.sh travel-link-gap [--all]
#         Read only. Registered place pairs (place_link, both places active)
#         with no usable travel_min: absent (never measured) | expired
#         (only expired rows). Minutes are printed only for ok rows (--all);
#         a gap line never carries a number. Repair = travel-edge-add with
#         a value the owner states.
#         out: travel-link-gap<TAB>link_id<TAB>reason<TAB>from_id<TAB>from<TAB>to_id<TAB>to<TAB>minutes<TAB>expired_at
#              travel-link-gap-summary<TAB>links=N absent=N expired=N ok=N
#   kit_life.sh place-dupes [--strong] [--tolerance N] [<place>]
#         Read-only. Picks out **candidates** where one place is split across two rows. It does not
#         merge -- which one survives is the owner's answer, and this verb has no field for
#         it at all.
#         Output: place-dupe<TAB>signal<TAB>id_a<TAB>name_a<TAB>id_b<TAB>name_b<TAB>evidence
#               place-dupe-summary<TAB>places=N candidates=M strong=K
#         Signals: name_contains (one name sits inside the other at a word boundary)
#                             shared_address (the two rows hold the same address string)
#                             name_is_address (one row's name is the other row's address)
#                             twin_edges (same minute counts from the same origin -- the weakest signal,
#                                 dropped with --strong. A gym 30 minutes away may well be two gyms)
#         The two id columns are row order. Neither rank nor direction.
#         travel-place-add / travel-place-upd run the same check once right after registering,
#         and append it as a DUPE-CANDIDATE line (structural signals only, exit code unchanged,
#         the first line stays as it was).
#         Merging is done not by this CLI but by database/place_merge.py:
#             --propose --pair A B --keep <surviving side> --said "<the owner's words>"
#             --dry-run  (show him)   --apply
#         It refuses without --keep/--said. Having no default is the mechanism.
#   kit_life.sh appt-origin <id> <place|home> [address=<rough address>]
#         2.37.0: the answer to ORIGIN_ASK (appt-add / appt-upd print it when
#         where the owner leaves from cannot be known): stores the
#         appointment's origin, mints/teaches the place, re-derives travel.
#   kit_life.sh appt-travel-attach <appt_id> [--force]
#         Runs the same derivation on a single appointment only. --force is used only when the owner
#         himself re-attaches a rule that had been retired.
#   kit_life.sh project-add --title <T> [--status <S>] [--start <d>] [--end <d>] [--note <N>]
#         Register a new project. notion_id=NULL, default status='in progress'. Output: id title status start end
#   kit_life.sh project-upd --id <id> [--title T] [--status S] [--start d] [--end d] [--note N]
#         Partial update of a project. Error if the id does not exist. Output: id title status start end
#         --note-add LINE appends one decided fact to the note; any project-upd counts as
#         movement of the plan record (config project_touch_<id>).
#   --- in-flight plan record (2026-10-12): one project per plan, no new table ---
#   kit_life.sh plan-recall [<text>] [--person <name>] [--json]
#         READ ONLY. Run it FIRST on a "do you remember / how did it go / what we were doing"
#         question, before any memory search. Open plan projects with note (decided facts),
#         persons (block-person on the steps) and steps (open|done; undated = waiting).
#         PLAN id title status idle=N / PLAN_NOTE / PLAN_PERSON / PLAN_STEP id task open|done date|waiting title /
#         PLAN_RELAY. No match -> PLAN_NONE + PLAN_RELAY (never guess; ask the owner), exit 0.
#   kit_life.sh plan-wait-resolve [ID] --said "<owner words>" | --reconcile
#         Close an explicit wait from an arrival/completion fact or linked pickup/receipt.
#   kit_life.sh plan-waiting [--min-idle N]   READ ONLY. One line for a waiting step with no
#         movement for 3+ days, nothing otherwise (the retro-sections row module_core
#         plan-waiting daily,morning puts the same line in the daily retro / morning brief).
#   Capture: plan with an open next step -> project-add --title T --note "decided lines" ; each open step
#         task-add "<step>" [date] --project <id> (undated = waiting) ; block-person <task> <person id> ;
#         later project-upd --id N --note-add "line" / task-done / task-add ; finished -> project-upd --status done.
#
# DGN-231 reconcile-before-write: meal-add / workout-add / person-add / appt-add /
#   travel-place-add cross-checks for duplicates itself before registering. If there is a match it does not register;
#   it prints a first line "EXISTS n" plus the matching rows (in the corresponding find format) and exits with code 3.
#   Adding --new afterwards ignores the matches and forces a new registration. With 0 matches it registers
#   as before.
#   Match keys: meal-add=(date, meal) / workout-add=(date, major category) /
#   person-add=(exact match on name or alias) / appt-add=(same local date) /
#   travel-place-add=same exact name-or-alias match as place-resolve (2.20.0).
#
# NEAR-MATCH (2026-09-28, near_match.py): every statement that creates a new row from a name/alias
#   (travel-place-add, place of task/routine/presence, person-add, method-add,
#   exercise-add, meal-log cache-add, appointment place auto-registration) does one more approximate check
#   when there is no exact match (ignoring spaces/symbols, swapped word order such as Gangbyeon-Miso Dental ==
#   Miso-Gangbyeon Dental, trailing words like clinic/branch/station, one-letter typos, containment). If it hits, it does not create and
#       NEAR_MATCH<TAB>n<TAB>domain<TAB>input
#       <ref><TAB><existing name><TAB><signal><TAB><matched string>   (n lines)
#       ASK<TAB><one-line question>                               ("Is this the same place as X?")
#   prints them and exits with code 5. The owner's answer:
#       yes -> kit_life.sh near-match-accept <domain> <ref> "<input>"  (attached as an alias)
#       no  -> --new-confirmed on the creating verb ("new_confirmed": true for cache-add)
#                        or kit_life.sh near-match-refuse <domain> <ref> "<input>" [his words]
#   A no is remembered (near_match_refusal) -- the same pair is never asked again.
#   --new only passes the exact-match gate (the near gate takes only --new-confirmed).
#   place-resolve / person-resolve print the same NEAR_MATCH bundle instead of ABSENT,
#   with exit code 0 (they are verdict verbs). Read-only check:
#   kit_life.sh near-match-check <place|person|method|food|exercise> "<input>"
#   In appointment place auto-registration it shows up as near_place of TRAVEL_PLACE_NEEDED
#   (location field = input, dest field = existing place name = passed through as ref).
#
#   -- Set axis (061..). training_axis.py. Prints machine tokens only ------------------
#   workout_sets.slot_num NULL = session-level row (no program slot). reps NULL =
#   a prep/ramp completion tap (not counted, target_reps is the prescription). drill_code = prep drill.
#   kit_life.sh drill-load-last <drill_code> [--exercise NAME] [--before-session ID]
#         The weight last 'used' on that drill (observed). DRILL_LOAD drill=.. kg=.. date=..
#         session=.. / if no observation, DRILL_LOAD drill=.. none (ask once and record it).
#   workout_sets.machine_ref (062) = the machine that set was done on. Machines are picked up in conversation
#   (no seed). The pin grid is learned from the weights recorded on that machine.
#   kit_life.sh machine-register --label <name as spoken> [--gym <place_id>]
#         [--cable-lines single|dual] [--loading-side single|per_side|stack]
#         MACHINE NEW <ulid> / MACHINE SAME <ulid> (same gym, same name, ignoring spaces)
#   kit_life.sh machine-list [--gym ID] [--for-exercise NAME] [--all]
#         Button candidates. --for-exercise = machines that used the same load_type + machines not yet used.
#   kit_life.sh machine-last <exercise> [--gym ID]
#         Remembered choice: MACHINE_LAST .. machine=<ulid> basis=logged|bound / none
#   kit_life.sh machine-grid <ulid>      PIN kg=.. source=stated|observed [n=..]
#   kit_life.sh machine-snap <ulid> <kg> [--dir near|down|up]
#         SNAP .. kg=.. basis=stated|lattice|observed|none in_range=0|1
#         (in_range=0 = outside the observations, so that pin is unknown -- do not call it a pin)
#   kit_life.sh machine-upd <ulid> [--label] [--gym] [--plates "1.25,2.5,.."]
#         [--lattice BASE STEP] [--cable-lines] [--loading-side] [--retire]
#         [--status active|retired|archived] (archived = retired in the DB).
#         --plates "" clears stated plates/lattice; observed loads remain.
#   kit_life.sh machine-cleanup   read-only archived-link/duplicate candidates
#   kit_life.sh gym-link-delete <gym> <exercise-code> [--confirm]
#   kit_life.sh machine-merge <duplicate> <keeper> [--confirm]
#   kit_life.sh exercise-machine-unlink <exercise-code> <machine> [--confirm]
#         Default: dry proposal. Only --confirm applies. Machine/cable unlink
#         is refused by the inherited CHECK (see gym-link report).
#         A grid the owner stated = provisional 0.
#   Muscle vocabulary (063): the 3 maps are bound to muscle_node (trigger). Instead of a code dictionary:
#   kit_life.sh muscle-focus <body part> [...]   body part = node key or label (e.g. back/arm, in Korean or English)
#         FOCUS area=.. node=.. muscles=a,b,.. basis=group|muscle|subregion
#         / FOCUS area=.. unknown (no guessing)
#   kit_life.sh muscle-vocab [--kind group|muscle|subregion]   NODE .. kind=.. parent=..
#
#   -- food preference reads (DGN-2120 design v2 LOCKED section 4; food_pref.py) --
#   Shared: --json REQUIRED (else exit 2); read-only, no outbound call; kit or
#   module_dining off -> {"v":1,"available":false} exit 0; exit 3 not-found
#   {"v":1,"available":true,"error":"not-found","why","candidates":[{target,
#   path}] (<=5)}; exit 2 usage; exit 1 internal. Holder ids: owner,
#   person:kit_life:<id>.
#   kit_life.sh food-kind <dish-id | venue-id | "words"> [--domain food]
#         [--facts FILE | --html FILE] --json
#         {"v":1,"available":true,"query","kind":"dish|venue|words",
#          "target":"kit_life:food:<node key>",
#          "chains":[[{"key","label","level","depth","primary"}]],
#          "contains":[{"token","certainty":"primary|possible"}]}
#         dish-id  = kind_tree node key (mala / kit_life:food:mala) or a meal
#                    record block (block:<id> / ulid)
#         venue-id = naver place id (reads ONLY --facts <venue_facts.py JSON>
#                    or --html <saved page>: the live fetch is dining-session's
#                    own facts step), place:<kit id>, or a visit block -> its place
#         chains root -> leaf; primary = the hop below is primary (degree=very
#         needs all); contains from the frozen seed body_food_token.seed.tsv
#         via dining-session/food_contains.tsv. Words that resolve to nothing
#         -> exit 3 with candidates (+ "new":"node-add": the model picks one or
#         says new -> node-add below).
#         A kit place carrying a naver id (dine-choose wrote it) is keyed
#         naver_<id>; a visit dine-choose decided reads the kinds + category
#         it stored (block_attr dine_venue), not the place name.
#   kit_life.sh node-add --parent <node | kit_life:food:<node>> --label "<words>"
#         [--key <ascii>] [--domain food] --json
#         {"v":1,"available":true,"target":"kit_life:food:<key>",
#          "created":true|false,"path":[{"key","label"}]}
#         the one write here: config row food_node.<key> (no table); a label
#         already on a node -> that node, created false; parent unknown -> 3
#         with candidates; key default n_<sha256(label)[:10]>; cuisine = the
#         parent's. food-kind / dining-history read it from the next call.
#   kit_life.sh dining-history --members <owner|person:kit_life:<id>|name>[,...]
#         [--subset] [--since ISO] [--limit 50] --json
#         {"v":1,"available":true,"members":[sorted canonical ids],
#          "visits":[{"visit":"dine_visit:<block ulid>","at","venue","target",
#          "party":[...],"match":"exact|subset","verdicts":[{"holder",
#          "verdict":"liked|neutral|disliked","said_by":"owner","ref"}],
#          "refs":[source refs read, mapped or not]}],"truncated":false}
#         members canonicalised by the kit merge fold (person-del --into keeps
#         the old name as the survivor's alias); the owner is in every visit's
#         party (the kit calendar is the owner's). default = party EXACTLY the
#         members; --subset adds parties that are a proper subset of the members
#         with >= 2 people (Q4a). verdicts: block.retro_line + the bundle's
#         event.reaction read clause by clause with
#         dining-session/verdict_words.tsv (rule-based; no rule -> no verdict,
#         the ref stays in "refs"). target = kit_life:food:naver_<id> when the
#         place carries a naver id, else place_<id>, when the visit's stored
#         kinds / the place name name a food kind; else null.
#         Verdicts captured by visit-talk-reply come back as stored, with
#         "quote" (ref kit_life:block:<ulid>:visit_talk#<n>); a retro line
#         that IS a captured reply is not read again.
#   kit_life.sh venue-traits <naver place id | place:<id> | block:<id>>
#         [--facts FILE] --json   (sibling read, DGN-2120 v2 addendum 05:55)
#         {"v":1,"available":true,"query","food":[food-kind chains],
#          "venue":["kit_life:venue:<trait>[:<value>]",...],"sources":[
#          {"target","from":"observation","quote","ref","at"} |
#          {"target","from":"facts","src"}]}
#         traits: mood quiet|lively, seating room|table|bar, drinks_friendly,
#         price low|mid|high, wait short|long, portion small|large, service
#         attentive|slow. Owner words (visit-talk-reply, every visit at the
#         place) beat the page; the later observation wins per trait. --facts
#         adds the page's price band (per_person won <12000 low, <25000 mid,
#         else high) and drinks_friendly (category word). Same shared rules.
#
#   -- dining decide (dining_decide.py) --
#   kit_life.sh dine-choose <appt id | ulid> --facts <venue_facts.py JSON> [--new-confirmed]
#         the picked restaurant becomes the appointment's place: find-first
#         kit place (naver id, exact name, near gate exit 5), teaches the
#         address / naver link (map_url) / position (place_coord), keeps a
#         differing meeting point as one note line (dining.meet_note), then
#         appt-upd location=<venue> (travel re-derives), stores block_attr
#         dine_venue. Prints appt-upd's lines + card, then
#         DINE_CHOSEN<TAB>id<TAB>place<TAB>name<TAB>naver_<id><TAB>minted|existing
#         [MEET_KEPT<TAB>id<TAB>note<TAB><meeting point>]. Exit 3 VENUE_CONFLICT
#         (the name is a place with another naver id / home).
#
# Exit code: passes the kit_life.py exit code through unchanged.
#   kit_life.sh log-body-sheet <YYYY-MM-DD> <note> <key=value> [...]
#         Atomically record every extracted InBody field. Prints the stored
#         count and names; unknown keys or any write failure exit nonzero.
#         Example: database/kit_life.sh log-body-sheet 2026-10-14 'InBody 07:10' \
#           weight_kg=83.1 body_fat_pct=23.1 skeletal_muscle_kg=36.6 fat_mass_kg=19.2
#         Always inspect the complete output and exit status of a write.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# kit_life.py uses only the standard stdlib, so it works with any python3.
# Priority: 1) LIFEKIT_PYTHON environment variable, 2) python3 on PATH, 3) /usr/bin/python3.
PY="${LIFEKIT_PYTHON:-}"
if [[ -z "$PY" ]]; then
  PY="$(command -v python3 || true)"
fi
[[ -x "$PY" ]] || PY="/usr/bin/python3"

# vocab (manifest vocab_verb, DGN-1694) skips kit_life.py: it is read-only and
# stdlib-only, and the reader's 5 s timeout must not pay for compiling 44k lines.
if [[ "${1:-}" == "vocab" && -f "$SCRIPT_DIR/vocab.py" ]]; then
  exec "$PY" "$SCRIPT_DIR/vocab.py" "${@:2}"
fi
exec "$PY" "$SCRIPT_DIR/kit_life.py" "$@"
