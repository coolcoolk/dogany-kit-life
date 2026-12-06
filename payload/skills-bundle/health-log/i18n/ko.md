# health-log -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read before matching or speaking.

## SKILL.md

established: `weight_kg` 체중, `skeletal_muscle_kg` 골격근량, `fat_mass_kg`
체지방량, `body_fat_pct` 체지방률, `lean_mass_kg` 제지방량, `lean_arm_l_kg`
`lean_arm_r_kg` `lean_trunk_kg` `lean_leg_l_kg` `lean_leg_r_kg` 부위별 제지방,
`visceral_fat_level` 내장지방 레벨.
raw panel: `protein_kg` 단백질, `mineral_kg` 무기질, `tbw_l` 체수분, `bmr_kcal`
기초대사량, `bmi`, `smi` 골격근지수, `whr` 복부지방률, `inbody_score` 점수,
`slm_kg` 근육량(soft lean), `fat_arm_l_kg` `fat_arm_r_kg` `fat_trunk_kg`
`fat_leg_l_kg` `fat_leg_r_kg` 부위별 체지방.
HARD RULE: never skip a value as "참고용 / 추세용이라 기록 생략". illegible
- count saved from the `BODY-SHEET written N` line, plus individual extras ("인바디 22개 항목 기록 완료").
- deltas vs PREVIOUS measurement for 체중 / 골격근량 / 체지방률 / 체지방량
- movers only; no raw dump. say 체중 / 골격근량 / 체지방률, never key names
"인바디 추이", "체성분 변화", "지난 인바디랑 비교", "근육량 추이" ->

## reference/regimen.md

- `add --name 오메가3 --amount 1 --unit 알 --at 08:00` (repeat per named item)
- `add --name 크레아틴 --amount 3 --unit g --after-workout`
- `add --name 크레아틴 --amount 3 --unit g --record-only`
- `add --name 'owner-stated name' --kind medication --amount 1 --unit 정 --at 21:00 --days weekdays`
- `add --name 'owner-stated name' --amount 1 --unit 알 --meal 아침`
- `add --name 'owner-stated name' --amount 1 --unit 알 --before-workout`
