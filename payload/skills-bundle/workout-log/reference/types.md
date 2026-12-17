# workout-log -- type dictionary + kcal estimate
Owner language: read ../i18n/ko.md (section "reference/types.md") before matching or speaking; ko today.

Read when mapping an utterance to (category, subtype), or when kcal is not given.

## workout_types (category / subtype)

- strength (ko type names in i18n/ko.md "reference/types.md"): chest, back, shoulders, lower body, triceps, biceps, abs
- cardio (ko names): running, cycling, stepper, walking, rowing, swimming, elliptical
- flexibility/recovery (ko names): yoga, stretching, foam roller
- sports/activity (ko names): hiking, climbing, soccer, basketball, tennis, golf
- functional/HIIT (ko names): crossfit, F45, circuit, HIIT, bootcamp, conditioning

Mapping:
- ko "gym / chest workout" -> strength/chest, ko "back workout" -> strength/back, ko "lower body/squat" -> strength/lower body,
  ko "shoulders" -> strength/shoulders, ko "biceps" -> strength/biceps, ko "triceps" -> strength/triceps,
  ko "abs/core/plank" -> strength/abs. (match i18n/ko.md "reference/types.md"; record the ko type path)
- ko "running / ran 5km" -> cardio/running (distance in note), ko "bicycle" -> cardio/cycling,
  ko "stair climber/stepper" -> cardio/stepper, ko "walking/stroll" -> cardio/walking.
- ko "yoga" -> flexibility-recovery/yoga, ko "stretching" -> flexibility-recovery/stretching.
- ko "hiking" -> sports-activity/hiking, ko "climbing/bouldering" -> sports-activity/climbing.
- ko "crossfit/F45/HIIT/circuit/bootcamp" -> functional/HIIT/<same word>.
- ko "got PT", body part unknown -> ask once.
- ko "full body" -> no full-body subtype; record the parts done (multi-classify).
  ambiguous -> ask once.
- not in dictionary -> nearest subtype. unknown value is auto-registered by
  `workout-add` (stderr warning); prefer dictionary words.

## kcal when not given

- watch value known -> ko active (active), never ko total (total).
- unknown -> estimate from kind x minutes: ~6 kcal/min strength, ~10
  kcal/min running, ~4 kcal/min yoga. reply marks the ko estimate marker (i18n/ko.md "reference/types.md").
