# core-log -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read before matching or speaking.

## SKILL.md

| how home food is kept (냉동했어 / 냉장 / 뜯었어 / 해동했어 / a package date), 보관기한 | reference/shopping.md "보관기한" |
| a lived experience and how it felt; an unplanned "I did X" with no open task/routine match ("독감주사 맞았어", "영화 보고 왔어", "서영이랑 저녁 먹었어") | reference/episode.md |
   curious follow-up; no `task-add` + done, no "완료" or "기록했어요".

## reference/episode.md

"독감예방주사 맞았어", "영화 보고 왔어", "서영이랑 저녁 먹었어": capture
An activity verb, "오늘", "저녁", receipt time, message time or the current
   in the owner's register past tense ("어떤 거 드셨어요?"; future/unsure ->
   "뭐 드실 거예요?"). Lookup empty or unsure -> same two sentences without the

## reference/health.md

- Supplement/medication schedules, intake corrections, restoration, or “먹었어” about an open intake reminder:

## reference/ledger.md

Purpose words such as “합주실 맞다” stay `custom`; an issued button label
and keep the guessed purpose marked 추정. This describes the instrument,
per reason (for example `--account IBK "야근비" "추석상여금"`). Use the salary
- P7: Resolve a linked line's “이거 아니야” to its receipt and run
Interpret settlement intent (including “정산”) as the issued `received` answer

## reference/meal.md

`meal-track-del sodium`, `meal-track-add "크레아틴" --regimen`, and
`meal-track-del "크레아틴" --regimen`. `meal-track-list [YYYY-MM-DD]` returns
first `experience-capture "<owner words verbatim>" --title "<meal> 식사"
“방금”/“지금” in those owner words supplies the time; never infer a clock from
Unknown time: relay the printed confirmation sentence (“<items>으로 <meal>을/를
기록했어요.”) and `MEAL_TIME_ASK` question in the SAME reply:
“지금 드시나요, 아니면 언제쯤 드셨나요?” with `[[OPTIONS: 지금 | 30분 전 | 1시간 전 | 2시간 전 | 직접 입력]]`.
Run the printed `ASK_OPTIONS` answer command. 지금 maps to `now`; 직접 입력
30분 전/1시간 전/2시간 전 map to `ago30`/`ago60`/`ago120`. A typed answer ("1시간전", "아까"): work out the clock
yourself, `meal-time <id> <HH:MM|now> --said "<message verbatim>"`; never ask to retype. A directly
지금/방금 stores basis=current and immediately asks
“<meal> 다 드시고 포만감은 어땠는지 천천히 알려 주세요”. There is no new 30-minute
“<meal> 다 드셨을 때 포만감은 어땠어요?”. Answer using the printed SATIETY_ASK

## reference/person.md

- "<모임> 이모지 X로 해줘" / a group's emoji: resolve the group with
- "OO 연락완료" / "연락했어" / "연락 끝" is a touch, even with management off.
  keeping "OO님 연락 완료했습니다". Intermediate routing errors stay silent.

## reference/schedule.md

"이동은 캘린더에 올리지 마" / "이동 캘린더 다시 켜줘" -> read
  X" ("독감주사 맞았어", "영화 보고 왔어", "서영이랑 저녁 먹었어"): NEVER
  "9:30으로미뤄줘" means today 21:30, at 07:00 today 09:30. An explicit
  day wins: "내일 9시반" is tomorrow 09:30; "오후 9시반" fixes 21:30.

## reference/shopping.md

A stated count is not invented: "한 팩 300g" is `--quantity 1 --unit pack
## 보관기한 (storage deadline of home food)
The kit computes each counted food's 보관기한 (package date, else storage day + typical days by food
("집에 있는 재료") and, the day before, at the end of the morning brief. Past-deadline items are no
냉동했어 -> `--storage freezer`; 냉장 -> `--storage fridge`; 뜯었어 -> `--opened`; 해동했어 -> `--thawed`;
mentions storage ambiguously (for example "넣어뒀어" for something that could be fridge or freezer).
