---
name: person-manage
display_name: 관계 기록
description: >-
  Look up, resolve or register a person/relationship from a name, nickname or alias when the owner needs their identity
  or states a person fact, or another skill returns ABSENT / AMBIGUOUS. Capture actual birthdays, kinship, work changes
  and other stated facts independently of management activation, through person-set/person-link. Read one person's
  appointments/stays for questions about shared activities, last meetings or the next appointment, off the execution
  axis. Manage person_group membership, group identity and dissolution when the owner asks or supplies those facts.
  Entry depends on identity/fact/group intent and resolver state. A content-free request to begin relationship
  management hands to person-session's care entry rather than asking for a fabricated person record; management consent
  is separate from capture. Manages persons through the shared SQL edition kit_life.sh; kit_life.db is the source of
  truth.
---
Owner language: read i18n/ko.md (section "SKILL.md") before matching or speaking; ko today.

# person-manage

Manage persons in kit_life.db persons table via kit_life.sh CLI. SQL-based standard.

- helper: `$PROJECT_ROOT/database/kit_life.sh` (PROJECT_ROOT unset -> `LKIT="${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh"`; CWD must be workspace root)
- SoT: local `$PROJECT_ROOT/database/kit_life.db` (persons table)
- aliases: stored in persons.aliases column, comma-separated — native support (unlike Notion)

## Context before person or gift answers

First run `kit_life.sh noun-context "<current message + known recipient/occasion from this conversation>"` using `${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh` from the agent workspace. Read PERSON / PERSON_REL / PERSON_EVENT and EVENT before answering or asking who/where/when; no EVENT does not mean no person facts.
An unresolved nickname: `person-resolve`, then repeat noun-context with `--span "<resolved canonical name>"`; NEAR / AMBIGUOUS is not a resolved person. For missing details use `person-show <id>`.
Kit person facts override agent memory. A memory fact phrased as a future expectation whose date has passed must not be asserted: check the kit, or ask once if still unknown. A recorded child birth is past, never an upcoming delivery; do not infer medical/recovery facts.
Product find-it requests (phrases: i18n/ko.md "SKILL.md"), gift purchase sources, and packaging searches go straight to shopping-session's search flow and concrete product cards, including follow-ups without a repeated recipient. Never answer those with generic advice or an offer to search later.

## Quick reference (kit_life.sh)
```
person-find    <name_or_alias>              -> id<TAB>name<TAB>relation<TAB>aliases
person-resolve <name_or_alias>              -> RESOLVED|AMBIGUOUS|NEAR_MATCH|ABSENT (module function)
person-add     <name> [relation] [aliases]  -> new person id | NEAR_MATCH (exit 5) [--new-confirmed]
near-match-accept person <id> <name>        -> owner said same person: <name> becomes an alias
near-match-refuse person <id> <name>        -> owner said different: remembered, never asked again
near-match-undo   person <id> <alias>       -> undo an accepted near-match: removes the alias accept stored (same spacing rule)
person-alias   <id> <alias>                 -> add alias (dedup ignored)
person-alias-rm <id> <alias>                -> remove one alias (spacing-normalized like accept)
person-blocks  <name_or_alias> [days]       -> one person's appointments/stays
person-show    <id|name>                    -> PERSON + BIRTHDAY/GENDER/RESIDENCE/JOB/CONTACT + REL rows (+ hops line if not direct)
person-hops    <id|name>                    -> HOPS<TAB>n<TAB>path + CONFIRM (example line: i18n/ko.md "SKILL.md")
person-set     <id|name> field=value ...    -> SET rows + CONFIRM lines (birthday relation gender residence job contact)
person-link    <a> <b> <type> [--note t] [--replace]  -> "a is <type> of b"; LINKED | LINK_CONFLICT (exit 4) [+ RELATION_HINT]
person-unlink  <a> <b> [type]               -> UNLINKED n
person-del     <id|name> [--into <person>]  -> DELETED | IN_USE (exit 4, names blocks)
noun-tag "<utterance>" --span <name>...     -> SPAN rows (kind/ref) | TYPE_ASK (new name: ask once)
group-add      <name> [display=D] [aliases=a|b]  -> GROUP row | EXISTS 3 | CROSS_KIND 3
group-find / group-show <name|id>           -> GROUP + MEMBER rows (members = persons.groups)
group-set      <g> name=|display_name=|status=gone   -> retire (ko dissolve verb, i18n/ko.md "SKILL.md") = status=gone, history kept
group-alias / group-alias-rm <g> <alias>... ; group-del <g> [--into <g>] (IN_USE exit 4)
appt-group     <block_id> <group>... / appt-group-rm   -> a group attends the block
```

Write verbs take an id or an EXACT name/alias; anything else answers
ABSENT / CANDIDATES / AMBIGUOUS (exit 1, nothing written) -- resolve first
(`person-resolve`), then pass the id. Relay the CONFIRM lines: they are the
owner-term wording (ko terms for acquaintance, child, birthday: i18n/ko.md "SKILL.md"), never the stored tokens.

`person-resolve` is the function OTHER skills call before they load this one.
It answers with a verdict in the first tab field and exits 0 on all three
verdicts, so a person who is simply not registered yet never looks like a
broken CLI. This skill is what gets loaded when the verdict is ABSENT or
AMBIGUOUS -- because those are the two cases where a human has to be asked.

## "what have I done with OO recently"

Until 2.19.0 this question had no answer here. The appointment<->person link
only read one way (an appointment listed its people), so the record of what
the user actually did with someone lived inside the schedule skill's own
handling and the relationship side could not see it.

```
kit_life.sh person-blocks <name_or_alias> [days]     (days default 365)
  PERSON<TAB>id<TAB>name<TAB>n
  id<TAB>kind<TAB>when_local<TAB>title<TAB>place<TAB>settled_outcome   (n rows, newest first)
  ABSENT<TAB><query>        -> nobody by that name is recorded; say so
  AMBIGUOUS<TAB>n + rows    -> ask the user which one, then re-run
```

- window is [now - days, +inf): the recent-activity and next-meeting utterances (i18n/ko.md "SKILL.md") are one
  question about one person. Rows after now are upcoming, rows before now are
  history -- say which is which, do not present a future plan as something done.
- cancelled (abandoned) rows are excluded, same rule appt-find applies.
- `kind` is task | appointment | presence. A `presence` row means the user was
  somewhere for a span, not that they met this person there -- read it as
  context, not as a meeting.
- an empty list is an answer (speak the exact empty-list line from i18n/ko.md "SKILL.md"), not a reason to guess.
- registering or editing any of those rows is NOT this skill's job -- hand
  back to the schedule skill.

## lookup procedure
1. `kit_life.sh person-find <name_or_alias>` (searches name + aliases together)
2. 1 match -> report that person's info
3. 0 matches -> ask the user: "new person, or alias for existing?" (no guess-register)
4. multiple matches -> show candidates, ask the user to confirm

## register procedure

Relationship facts = relationship records (ko label in i18n/ko.md "SKILL.md"). Same-turn `person-set` / `person-link`,
management on or off; relay CONFIRM. Care / onboarding need management on.
Never memory-only, never ask to start care just to record a stated fact.
Capturing a person or a fact about one (management on or off) follows the
core-log person adapter: `.claude/skills-bundle/core-log/reference/person.md`.
The steps below are the same identity rules, in full.

1. search first: `kit_life.sh person-resolve <name_or_alias>` (exact name/alias,
   then substring, then near-match)
2. RESOLVED / AMBIGUOUS / NEAR_MATCH -> show candidates, confirm the intended
   person with the user. The number after NEAR_MATCH is the candidate COUNT, never an id; the id is the first column of each candidate row below it. existing person -> add alias, not a new person
3. ABSENT -> confirm "new person, or alias of existing?"; only then
   `kit_life.sh person-add <name> [relation] [aliases]`
4. alias to add -> `kit_life.sh person-alias <id> <alias>`
5. done -> report to the user

## handoff from the schedule skill

When schedule-log's `person-resolve` came back ABSENT or AMBIGUOUS while it
was linking someone to an appointment, this skill is what answers the
question -- and then hands an id back so the link can be made.

- NEAR_MATCH -> ask the ASK line only (example: i18n/ko.md "SKILL.md"). The number after NEAR_MATCH is the candidate COUNT, never an id; the id is the first column of each candidate row below it.
  yes -> `near-match-accept person <ref> "<name>"`, report <ref>.
  no -> `person-add <name> [relation] [aliases] --new-confirmed`.
- ABSENT -> ask (speak the exact line from i18n/ko.md "SKILL.md"): is OO an alias of someone already known, or a new person?
  ([[OPTIONS]] format, numbered, marker on the last line)
  - alias of someone existing -> `person-alias <id> <alias>`
  - new person -> `person-add <name> [relation] [aliases]`
  - `person-add` answering NEAR_MATCH (exit 5) -> the NEAR_MATCH bullet above.
- AMBIGUOUS -> show the candidate rows the verb printed, ask which one.
- either way, finish by reporting the person id. The schedule skill runs
  `block-person <block_id> <person_id>` with it (appointment, stay or task;
  `appt-person` is its old name); do not run that verb here --
  linking a person to a block is the execution axis's write, not this one's.
- never guess-create. 0 matches may still be an alias or a duplicate.

## edit a person (birthday, relation, family links)

Every fact about a person goes through a verb. There is no other path.

- birthday: `person-set <id> birthday=<what the user typed>`. YYMMDD is fine
  ("961002"): a 2-digit year becomes the most recent past date (96 -> 1996,
  26 -> 2026 = born this year). Relay the CONFIRM line, which shows the full
  date, so a wrong century is visible. partial ok: year only (a ko born-in-97 form, '1997') or month-day only (a ko March-5 form) is stored as is (YYYY / --MM-DD), never ask for the missing half; a later half merges into the full date.
- relation / gender / residence / job / contact: `person-set <id> f=v ...`
  in one call. `f=` clears. relation: family partner close_friend friend
  acquaintance business unrelated (or the ko words for family partner close-friend friend acquaintance business unrelated, i18n/ko.md "SKILL.md";
  the ko unrelated spellings and the "knows through someone" phrase (i18n/ko.md "SKILL.md") all accepted as input).
  unrelated (shown with the ko unrelated label, i18n/ko.md "SKILL.md") = no direct tie to the user, known only through
  someone else; empty = not asked yet.
- gender: M / F / X (X shown as the ko "other" label (i18n/ko.md "SKILL.md")); empty = unknown. ko daughter/son terms only for M/F,
  otherwise the ko child term.
- hop distance (ko "how many hops" phrase, i18n/ko.md "SKILL.md") is COMPUTED from links, never stored, never asked:
  read it with `person-hops <id|name>`; `person-show` prints the same line
  for non-direct people.
- family links: `person-link <a> <b> <type>` reads "a is <type> of b"
  (parent child spouse sibling partner friend colleague acquaintance;
  family only for other kin (ko relative term, i18n/ko.md "SKILL.md"); never store a lumped ko "family" link;
  ko daughter/son/mom/dad/spouse terms (i18n/ko.md "SKILL.md") accepted). a pair already linked as
  something else -> LINK_CONFLICT: show it, ask, `--replace` only on yes.
- ko utterance "C is daughter of A and B" (i18n/ko.md "SKILL.md") = TWO links: `person-link C A child --note <daughter term>` and
  `person-link C B child --note <daughter term>`, plus `person-set C gender=F` (son term -> M; terms in i18n/ko.md "SKILL.md").
  never only one parent.
- the child's OWN relation to the user follows the parents, never a default
  `friend`: a friend's child is unrelated, not friend, not acquaintance;
  a family member's child is family. person-link prints `RELATION_HINT ... <suggested>` when the
  stored relation disagrees -> `person-set <child> relation=<suggested>`.
  registering such a child: `person-add <name> unrelated` (not friend).
- `person-show <id>` to read it back (birthday + every link, from that
  person's side: on a parent's list the daughter is the ko child term).

A request no verb covers is answered with the exact cannot-store-yet line from i18n/ko.md "SKILL.md" and reported
upstream. NEVER offer a direct DB edit ("edit directly" in ko, i18n/ko.md "SKILL.md", raw SQL, editing the db
file) as an option, not even with the owner's approval -- that path writes
around every check the verbs make.

A note older than kit 2.38.0 is wrong here. A memory line or worklog note
saying a birthday, a family link or people on a stay "has no verb", "needs a
DB edit" or "waits for upstream" predates person-set / person-link /
block-person: never repeat it, never park the ask on it. Values such a note
parked (a birthday, a "C is daughter of A and B" utterance) are written now with the verbs above.
Before saying something cannot be stored, check the list above; an unknown
verb answers `DID_YOU_MEAN<TAB><verb>` on stderr -- use that verb.

## boundaries
- delete person -> confirm with the user first.
- no bold (asterisk). address = per persona (AGENT_ADDRESS in config/agent.conf, else the locale default).
- SoT = kit_life.db only. do not mix with other stores.
- honorific (ko-locale): a THIRD-PARTY person's name is ALWAYS rendered with the locale honorific suffix (see i18n/ko.md "SKILL.md") in user-facing output (example: i18n/ko.md "SKILL.md"). The user's own casual register for that person -- ko casual speech, pet names, bare given name -- is accepted as INPUT but is never echoed back in output. How the agent addresses THE USER is persona configuration (AGENT_ADDRESS, line above); this rule is about third parties and is not configurable. Applies to lookups, register confirmations, and every person mention.
