---
name: episode-setup
display_name: 경험 모듈 설정
description: >-
  Configure the experience module when the owner wants to start using or managing experiences while its setup is
  outstanding, even if module management is off, or wants to reconfigure its default query lens, auto-cluster proposals
  or clustering proximity/weights. A bare start/use request with no experience content enters this setup directly rather
  than asking for a title or occurrence. First activation uses manage-set episode on and capture-readback episode, then
  existing setup defaults and its bounded question flow. Existing config means resume or report the applicable settings;
  completed setup alone is not a restart request. Rare, config-only. No runtime capture or review here -- those are
  episode-log / episode-session.
owner_command:
  group: kit_life-setup
  order: 40
  name:
    ko: 경험 기록 시작
    en: Start experience log
---
Owner language: read i18n/ko.md (section "SKILL.md") before matching or speaking; ko today.

# episode-setup

One-time / config handler for the event/experience overlay.
Config written to `config/kit_life.conf` (or module config store). No runtime
capture or review here -- those are episode-log / episode-session.

## paths

- config target: `$PROJECT_ROOT/config/kit_life.conf`
- helper (when needed): `$PROJECT_ROOT/database/kit_life.sh`

## config keys (English tokens, ASCII)

```
episode.auto_cluster        = on | off          # default: on
episode.cluster_threshold   = <int_minutes>     # default: 180 (3h window)
episode.default_lens        = objective | subjective   # default: objective

# rich-clustering weights (owner directive: time-only is too thin).
# A cluster is proposed on a weighted score, NOT time proximity alone.
# Each signal contributes its weight; the sum is compared to cluster_min_score.
episode.cluster_w_time      = <int>   # default: 2  (records within cluster_threshold)
episode.cluster_w_place     = <int>   # default: 2  (shared place in attached context)
episode.cluster_w_person    = <int>   # default: 2  (shared person in attached context)
episode.cluster_w_lens      = <int>   # default: 1  (shared domain/category lens)
episode.cluster_min_score   = <int>   # default: 4  (>= this -> propose)
```

All keys stored as English tokens. Display-layer maps to Korean for user-facing
output. Weights are the tunable knobs (measure-first): the SHIPPED default weighs
time + place + person + lens together, so a bare time window alone (score 2) never
triggers a proposal -- it needs at least one shared place OR person on top of it
(2+2 >= 4). Owner tunes weights later on taste signal; no first-activation ask.

## procedure

### onboarding (first activation)

Cognitive budget: 0 questions (typical) / 1 question max (auto-cluster on/off).
No measure-first; no numeric goal. 2-lens default derived from system default
(objective), no re-ask.

0. Read `database/kit_life.sh manage-state episode` (MANAGE<TAB>episode<TAB>on|off<TAB>reason). Off = setup outstanding; on = resume/read existing state, never restart without intent. The owner started it: `database/kit_life.sh manage-set episode on`, then
   `database/kit_life.sh capture-readback episode` -> say in one line how
   many experiences are already recorded (and the latest one); never ask
   for them again.
1. Check if config keys exist. If already set -> skip, confirm current values.
2. Single question if first time:
   the agent speaks the exact ko question line in i18n/ko.md "SKILL.md" (meaning: "Shall I ask first whether to bundle several records that look like one experience? Default is on; say the ko off word to turn it off")
   - the ko off word / "off" / "no" (i18n/ko.md "SKILL.md") -> `episode.auto_cluster = off`
   - any affirmative or no answer -> `episode.auto_cluster = on` (default)
3. Write config. Confirm: the agent speaks the exact ko line in i18n/ko.md "SKILL.md" (meaning: "The experience module is ready. Records now get bundled into one experience.")

Do NOT ask about cluster threshold or lens at first activation --
use system defaults. User adjusts later on demand.

### toggle auto-cluster

owner utterances (ko, i18n/ko.md "SKILL.md"): turn auto-bundling off / turn auto-bundling on

```
# write to config/kit_life.conf
episode.auto_cluster = off   # or on
```

Confirm: the agent speaks the exact ko line in i18n/ko.md "SKILL.md" ("auto-bundling is on" / "auto-bundling is off; I will no longer bundle on my own").

### set default lens

owner utterances (ko, i18n/ko.md "SKILL.md"): change the default view to subjective / change the lens

```
episode.default_lens = subjective   # or objective
```

Confirm: the agent speaks the exact ko line in i18n/ko.md "SKILL.md" (meaning: "From now on I will show experiences mainly by the subjective side (feelings, meaning).") /
the exact ko line in i18n/ko.md "SKILL.md" (meaning: "... mainly by the objective side (resources, records).")

### set cluster proximity threshold

owner utterances (ko, i18n/ko.md "SKILL.md"): change the bundling threshold to 2 hours / "cluster threshold 120 min"

Threshold unit = minutes (integer).

```
episode.cluster_threshold = <minutes>
```

Algorithm note (shipped default = rich, weighted -- NOT time alone):
each candidate cluster scores the signals that co-occur --
time proximity (records within <threshold> minutes) + shared place +
shared person + shared domain/category lens -- each contributing its
`episode.cluster_w_*` weight. Propose only when the total reaches
`episode.cluster_min_score` (default 4). With the shipped weights a bare
time window scores 2 and never proposes on its own; it needs a shared
place or person on top. Weights are the taste-signal knobs (measure-first);
threshold just sets the time window.

Confirm: the agent speaks the exact ko line in i18n/ko.md "SKILL.md" (meaning: "Changed the bundling threshold to [N] minutes.")

### set cluster weights (rich clustering tuning)

owner utterances (ko, i18n/ko.md "SKILL.md"): raise the place weight / do not bundle by time alone / change the bundling weights

Adjust any `episode.cluster_w_time / _place / _person / _lens` or
`episode.cluster_min_score`. Measure-first: change one knob at a time on a
stated preference, never guess a full re-weighting.

```
episode.cluster_w_place = <int>   # example
```

Confirm: the agent speaks the exact ko line in i18n/ko.md "SKILL.md" (meaning: "Adjusted the bundling weights. Time, place, people and topic are weighed together.")

## cognitive budget

- onboarding: 0 questions typical / 1 max (auto-cluster toggle only).
- each config change: 0 questions (user states the value directly).
- no numeric goals -> measure-first not applicable.

## output

- brief confirm only. no markdown tables.
- show current config values after any change.

## cross-skill pointers

- runtime capture -> episode-log.
- review / enrich / distill -> episode-session.
