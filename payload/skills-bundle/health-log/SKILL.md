---
name: health-log
display_name: 인바디 기록
description: >-
  Capture body-composition evidence when the owner supplies an InBody sheet/photo or actual typed measurements, and answer requests to read or compare existing body-composition
  history. Entry depends on measurement/report intent and available current or historical evidence, independently of module management. Extract EVERY present field, including
  weight, muscle, fat, lean/segmental/visceral values, BMR, BMI, SMI, WHR, score, protein, minerals and water; persist the full panel with kit_life.sh log-body-sheet, never skip saving
  as reference/trend only. The sheet verb updates the profile config. A bare request to begin health management with no measurements and health management off hands to
  brief-setup first-install.md ## later group C (C1), never asks generic measurement fields. Output is the existing concise saved-values summary and delta against the prior
  measurement. NOT a live workout, program prescription or invented measurement.
---
Owner language: read i18n/ko.md (section "SKILL.md") before matching or speaking; ko today.

Before record fields, only for start/use intent without actual record content: `database/kit_life.sh manage-state health` (MANAGE<TAB>health<TAB>on|off<TAB>reason). Off -> brief-setup first-install.md `## later` C1; on -> normal use. Actual records capture either way.

# health-log

InBody result arrives -> extract EVERY field -> write ALL via `kit_life.sh
log-body-sheet` into `metric_log` (shared with meal-log / workout-log).
no raw SQL. cwd = workspace root; never cd into the skill dir. exists
because ad-hoc capture saved 11 / 4 / 0 fields on different days: every
value is longitudinal data.

## key vocabulary (FIXED; exact snake_case, never a synonym)

established: `weight_kg` (ko: weight), `skeletal_muscle_kg` (ko: skeletal muscle mass), `fat_mass_kg`
(ko: body fat mass), `body_fat_pct` (ko: body fat percentage), `lean_mass_kg` (ko: lean mass), `lean_arm_l_kg`
`lean_arm_r_kg` `lean_trunk_kg` `lean_leg_l_kg` `lean_leg_r_kg` (ko: segmental lean mass),
`visceral_fat_level` (ko: visceral fat level); ko terms in i18n/ko.md "SKILL.md".

raw panel: `protein_kg` (ko: protein), `mineral_kg` (ko: minerals), `tbw_l` (ko: total body water), `bmr_kcal`
(ko: basal metabolic rate), `bmi`, `smi` (ko: skeletal muscle index), `whr` (ko: abdominal fat ratio), `inbody_score` (ko: score),
`slm_kg` (ko: muscle mass, soft lean), `fat_arm_l_kg` `fat_arm_r_kg` `fat_trunk_kg`
`fat_leg_l_kg` `fat_leg_r_kg` (ko: segmental body fat); ko terms in i18n/ko.md "SKILL.md".

segment % of standard (printed under each segment kg, e.g. `9.8kg / 88.5%`):
`lean_arm_l_pct` `lean_arm_r_pct` `lean_trunk_pct` `lean_leg_l_pct`
`lean_leg_r_pct`. save BOTH kg and pct, same date, pct as number only
(`88.5`). `body-segment --json` shows `standard_pct` only when captured the
same day as the kg; the kit never derives a standard.

field not listed -> still capture: consistent snake_case + unit suffix
(`_kg` / `_l` / `_pct` / `_kcal`, bare for level/score/ratio). same name
every time. do not edit this shipped file to add it.

## steps

1. measurement date + time from the sheet header. use THAT date for every
   call (backfill old sheets under their own date). note =
   `InBody<model> <HH:MM>` (e.g. `InBody370S 05:36`); unreadable ->
   `InBody <HH:MM>` or `InBody`. never block the save on it.
2. extract every present field -> key. missing field -> skip that key (no
   null / 0).
3. ONE atomic call, every extracted field the verb accepts (upsert on
   (date, metric), one transaction):
   `$PROJECT_ROOT/database/kit_life.sh log-body-sheet "<YYYY-MM-DD>" "InBody<model> <HH:MM>" weight_kg=83.4 body_fat_pct=21.3 ...`
   each arg `key=value`, value = number only (`83.4`, not `83.4kg`). verb also
   sets profile config (weight / SMM / fat mass / lean mass) for the newest
   sheet. any unknown / duplicate / malformed key -> whole sheet rejected,
   nothing written, nonzero exit.
4. fields the sheet verb does not accept (unlisted fields, any vocabulary key
   outside its set): after the sheet succeeds, one plain call each:
   `$PROJECT_ROOT/database/kit_life.sh log-metric "<YYYY-MM-DD>" <metric_key> <value> "InBody<model> <HH:MM>"`

HARD RULE: run write commands as plain single calls. never wrap them in shell
variables / loops, never pipe or filter their output (no grep / head / tail).
read the full output and exit status. success = `BODY-SHEET written N` with N
= fields sent. nonzero exit or mismatch -> fix and resend; never report saved
or go to the goal consult until the readback matches.

HARD RULE: never skip a value as "for reference only / trend only so not recorded" (ko wording: i18n/ko.md "SKILL.md"). illegible
value -> ASK for that one; save the rest first.

## goal-basis update

`log-body-sheet` / `log-metric` output may carry a line `GOAL-BASIS-UPDATE\t<why_id>\t<command>\t<Korean line>`:
a goal was set on a stale InBody and this record is newer. speak the last
field verbatim, once. user says yes -> run the command in field 3. The kit
prints it only while health management is on; no line -> no goal talk.

## report (Korean)

task settled this turn (SETTLE ON EVIDENCE) -> its completion line only, no report.
- count saved from the `BODY-SHEET written N` line, plus individual extras (the agent speaks the exact ko line from i18n/ko.md "SKILL.md": body-composition 22 items recorded).
- deltas vs PREVIOUS measurement for weight / skeletal muscle mass / body fat percentage / body fat mass (ko terms: i18n/ko.md "SKILL.md")
  with arrows: `kit_life.sh trend <weight_kg|skeletal_muscle_kg|body_fat_pct|fat_mass_kg> --json`.
- movers only; no raw dump. say weight / skeletal muscle mass / body fat percentage in ko terms (i18n/ko.md "SKILL.md"), never key names
  or verb names.

## trend query

ko trend utterances (body-composition trend, body composition change, compare with last scan, muscle mass trend; match i18n/ko.md "SKILL.md") ->
`kit_life.sh trend <metric> [--window N] [--json]` for the relevant keys,
Korean summary, no write. metric not in the trend registry -> verb lists
the registered ones; say that one has no trend view yet.

## test

`test.sh` (this dir): full fixture panel under throwaway date `2099-01-01`,
verifies count, cleans up.
