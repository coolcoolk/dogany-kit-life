# weekly retro -- cadence, staleness, reflection steps
Owner language: read ../i18n/ko.md (section "reference/reflection.md") before matching or speaking; ko today.

Read at weekly session start (cadence + staleness) and when running a
reflection-mode goal (steps 1-5).

## horizon cadence (owner 2026-08-22 Q3; time axis 2026-08-18)

No single "missed N weeks -> retire" threshold. Interval = property of goal `layer`.

```
cell   = week (execute/commit)          -> the week itself
short = week (plan adjustment)          -> JUDGE every weekly retro
mid   = month (measurement confirm + adjust)     -> weekly SHOWS, monthly JUDGES
long  = quarter (renegotiation)           -> weekly does not touch
```

| layer | Step 2 compare | Step 3 judge | lifecycle guard |
|---|---|---|---|
| `short` | yes | YES, adjust plan or goal on a miss, this week | active |
| `mid` | progress line only | NO (monthly) | monthly only |
| `long` | not touched | NO (quarterly) | quarterly only |
| `event_overlay` | yes | YES (treat as short while active) | active |

- `horizon_date` = deadline, independent of cadence. never derive interval from it.
- monthly gate (last weekly retro of month) and quarterly gate (last of
  Mar/Jun/Sep/Dec): read from pending marker `workspace.mid_judge_due`,
  `workspace.quarter_renegotiate_due`, `workspace.goals.{judge, show,
  background}` (written by `weekly-review.sh`). never recompute.
- short miss: adjust this session, no streak wait.
- retire/downgrade = first-class guard. `goal-retire` = soft archive;
  achievements kept; re-ignition path always exists.

## staleness line (owner 2026-09-07)

`freshness-report` once at session start (with `goal-list`).

- only `stale` rows raisable. collapse rows sharing `owner_module` into ONE
  line; any metric of that module fresh (absent from default report) ->
  skip module entirely.
- observation + confirmed cadence in the sentence:
  (example, ko line in ../i18n/ko.md "reference/reflection.md": the last body-fat measurement was 3 weeks ago, you agreed to check weekly)
- `noarrival` -> silent (usually unported lane). absent metric -> silent.
- cap ONE line per retro; spends session question budget.
- cadence confirmation = touchpoint skill's job, not here.

## Step 1 -- anchor (react-not-recall)

ONE concrete fragment + ONE question. no omnibus opener, no blank "how was your week?" (ko line in ../i18n/ko.md "reference/reflection.md").
- life agent: done task titles, appointments, episode fragments.
  (example, ko line in ../i18n/ko.md "reference/reflection.md": saw you had the scallion cream pasta last week; did you make it yourself?)
- health agent: session/volume actuals.
  (example, ko line in ../i18n/ko.md "reference/reflection.md": filled 4/4 sessions this week; how was your condition?)

Step 1-1 episode slot (inside anchor): show silently-clustered episodes for
confirm/correct. (example, ko line in ../i18n/ko.md "reference/reflection.md": recorded as band practice last Thursday, is that right?)
corrections = delta only (reconcile-before-write). merge/split/enrich -> episode-session.

Loop closure (silent, before anchor question):
```
task-find "#rp<last_week_marker>"     # -> id title due state place
```
- executed + attribution unambiguous -> `hypothesis-evidence-add --kind behavior`.
  (example, ko line in ../i18n/ko.md "reference/reflection.md": did all the back sessions put in last week; good)
- not executed -> Step 3 input (downgrade/retire). observation, not interrogation:
  (example, ko line in ../i18n/ko.md "reference/reflection.md": ended up not doing last week's back session; wrong day, or adjust the goal?)
- KNOWN GAP: marker encodes WEEK only; goal back-ref sits in `note`, which
  `task-find` does not print. several goals placed same week -> attribution
  not machine-readable -> report result, SKIP evidence write. never guess.
  marker is visible to user on calendar (accepted cost).

Project collector: RETIRED (2026-10-05: the weekly never makes the owner fill fields).
The weekly never asks which project a finished task belonged to and never
proposes a project to work on. A link is made only when the owner names the
project unprompted (`project-link <task> <project>`); `link_source=routine`
rows are left alone (the routine derives them live).

## Step 2 -- compare (reflection-mode goals only)

`goal-fitgap <goal_id>`. FIT + GAP as observation. self-report vs measured
diverge -> MEASURED is evidence, still observation. mid = progress line, no verdict.
- health agent (example, ko line in ../i18n/ko.md "reference/reflection.md"): chest hit the weekly target volume, back about 60% of target; one back session was missing this week.
- life agent (example, ko line in ../i18n/ko.md "reference/reflection.md"): this month's goal was working out 3x/week but last week was 1x; was it a busy week?
max 1 question.

## Step 3 -- judge / revise

`goal-readiness <goal_id>`. cadence gate first (table above):
short/active event_overlay -> judge now; mid -> the ko "we will settle this together at month end" line (../i18n/ko.md "reference/reflection.md"), skip;
long -> skip.

- met / under / over vs current rung.
- level-up ONLY when `rung_met=1 AND levelup_eligible=1 AND levelup_blocked=0`.
- lifecycle guard (`retire_candidate=1` / `downgrade_candidate=1`) -> raise one:
  - retire: `goal-retire <goal_id>`.
    (retire line: speak the exact ko line in ../i18n/ko.md "reference/reflection.md")
  - downgrade: `goal-set <goal_id> --target <lower>` or `goal-focus <goal_id> backlog`.
    (downgrade line: speak the exact ko line in ../i18n/ko.md "reference/reflection.md")
- declined/deferred -> `goal-focus <goal_id> dormant`, say once the ko "setting this aside for a while" line (../i18n/ko.md "reference/reflection.md")
  never re-raise weekly (dormant excluded; resurfaces at its
  layer cadence).
- graduation verdicts: speak tool `proposal`. graduate -> `goal-set <id>
  --rung-state maintained` (never retire for success). next rung shape /
  lowered number = owner's, in conversation.
- misses = behavior evidence, never character verdict. goals are mutable.
- domain-priority conflict -> life-agent-led priority consult; no domain auto-wins.

## Step 4 -- placement (owner 2026-08-22 Q1; scope 2026-10-05)

STRAIGHT into task/timeblock store; visible on next week's calendar right
after retro. no buffer, no retro table.
Place only what is grounded in the owner's own week: a carried-over task
(overdue, set aside as "later" (ko word, ../i18n/ko.md "reference/reflection.md"), last retro's undone placement), a goal
adjustment the owner just agreed to, or something the owner asks for. never
propose a slot for a goal or a project on its own (owner 2026-10-05: that
fills the calendar for the data's sake).

- life agent: `task-add "<action> #rp<YYYYWww>" <due_date> "retro-placement: goal=<goal_ulid> week=<YYYY-Www>" --at HH:MM [--dur <min>] [--project <id|title>]`
- health agent: workout scheduling path; `task-add --at` timeblock as fallback.
- `--project` only when the owner named the project (same txn). exact
  id/title from `project-list`; unresolvable refuses loudly. not named ->
  omit; never ask which project it is.
- `--at` is load-bearing: timed task -> mirror `route_surface=calendar` ->
  CAL_TASK. no `--at` -> not mirrored, NOT on calendar. always propose day AND
  time. owner refuses time -> place untimed and SAY it sits in the to-do
  list. mirror push-only, appears next cycle.
- 1 confirm per placement (example, ko line in ../i18n/ko.md "reference/reflection.md": shall I put one back session next Thursday 8 pm, is that ok?)

## Step 5 -- loop closure

Not a UI step. = next retro's Step 1 silent pull (above).

## Life agent / health agent branch

Skeleton identical. Branch only in: anchor source (life agent life fragments / health agent
session+volume), compare measure (life agent life-weaving + project goals / health agent
per-muscle volume vs target/ceiling), placement entity (life agent task/timeblock /
health agent session slot). health agent goal == life agent project (same rung mechanism).
