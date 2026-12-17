# routine-manage -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read before matching or speaking.

## SKILL.md

parsing a cadence or a notify answer. Owner reports a task/routine done in chat, or sends any evidence of an activity done today (a photo, a sheet, a record just captured): read reference/completion-chat.md (`task-done-today` with that evidence first). A start-card button tap (미루기 / 도움받기 / 완료 / 취소 / a snooze choice): read reference/start-card.md (`start-tap` first).
     (registered place, or plainly location-shaped: 회사, 집, 사무실, 본가, a
     trip destination) -> presence, NO question ("회사 루틴" = this).
     routine like 회사 / 재택 / 여행, or thing-to-do routine like 운동 / 약 /
     공부?"), never "being at a place vs doing something".
     (verb errors "영역 없음" otherwise); unsure -> omit.
- daytime stay (회사 / 재택, the common case): ASK hours ("몇시부터 몇시?")
  overnight (여행 / 본가 across nights) -> all_day dates. recurring

## reference/cadence-notify.md

"every month on the 12th"      -> M:12            ("매달 12일")
"2nd Monday of every month"    -> MW:2:MON        ("매달 둘째 주 월요일")
"every year, lunar Aug 15"     -> YL:08-15        ("음력")
- 공휴일 제외 / 공휴일 쉬고 / 공휴일 빼고 / 명절 빼고 -> `!hol`
  (configured country's public holidays incl. 설날/추석 + substitute days)
- 매달/매월 마지막 금요일 / 마지막 주 금요일 쉬고/빼고 -> `!lastfri`
  form ("매달 마지막 영업일은 없어서 말일(M:L)로 할까요?"), register that.
For an action that can be done anywhere (말해보카, 듀오링고, 팟캐스트,
단어장). The routine sits inside the day's first move leg long enough for
"출퇴근길에" / "이동할 때" / "가는 길에"      -> ride=travel
"이동 없으면 9시에" / "없는 날은 21시"        -> fallback=21:00
"주말엔 아침 10시"                          -> fallback=MON,TUE,WED,THU,FRI=21:00;SAT,SUN=10:00
"아침 출근길만" / "퇴근길에"                  -> prefer=morning | prefer=evening
"7시 전엔 말고"                              -> not_before=07:00
length ("15분")                              -> duration=15 (the leg must be at least this long)
"'<title>' <N>분, 이동이 있는 날은 이동 중에 넣고 출발 알림에 같이 붙여요.
이동이 없는 날은 몇 시에 할까요? (평일/주말 따로도 돼요)"
fallback stated -> "... 없는 날은 <fallback>에 넣을게요. 이대로 할까요?"
"평일은 출근길 07:45, 주말은 21:00" -- never invent a time the lines do not show.
Example: "말해보카는 매일 15분, 8시 이후나 30분 이상 이동할 때 넣어 줘."
  "이렇게 넣을게요: 말해보카는 매일 15분, 8시 이후나 30분 이상 이동할 때.
  2026-10-21부터 적용해요." State the start date and the actual times from
  For a 30-minute item and a 15-minute trip: "이동은 15분이라 30분을 다
  하기엔 짧아요. 가장 가까운 빈 시간은 06:30부터 30분이에요."
- When the owner says "그냥 넣어줘", honor the chosen date/time immediately:
  Reply "알겠어요. <날짜> <시각>부터 <제목> <분>분 넣었어요."

## reference/completion-chat.md

A bare button text from a start reminder (미루기 / 도움받기 / 완료 with no token) is a start-card tap: reference/start-card.md (`start-tap` first), not this file.
When the owner says a task/routine is done (for example "말해보카 했어"),
or the owner's typed time (for example `11시쯤`) verbatim to `start-tap`.
task completion: NEVER `task-add` + `task-done-today`, no "완료" wording. Hand
state line `✅ 완료`, then the date header and the row). Your whole reply is
- a tap arrives as the button's text (e.g. `완료`; the confirm code rides
- the owner types it (`응 했어`, `완료`) -> `--said "<their words, verbatim>"`.
  of the owner's own caption of that photo naming the task (`헬스 끝냈어`);

## reference/ends-and-clashes.md

  - names an event ("공연 전까지", "시험까지", "대회 전까지") ->
  - names a date or length ("연말까지", "한 달만", "3주") ->
    last. A related upcoming event is proposed ("11/14 공연 전날(11/13)까지로
    할까요?" [11/13까지] [계속]); with none the question is "끝나는 날이
    있어요?" [계속] [날짜 정하기]. On the tap re-run the same add:
    [11/13까지] -> `until=<END_ASK 4th field>`, [계속] -> `open=1`,
    [날짜 정하기] -> ask the date, then `end=YYYY-MM-DD`.
  buttons; [끝내기] -> `routine retire <def>`.

## reference/start-card.md

# Lead/start-card taps (미루기 / 도움받기 / 완료 / 취소)
No acknowledgement, examples, or paraphrase. For Korean: "언제로 미룰까요?".
Read when the owner's message is exactly one lead/start-card button text: 미루기,
도움받기, 완료, 취소, clock-labeled snooze choices, 말로 하기, completion-time
The kit posts every task/routine start reminder itself ("🚨 태스크 시작" /
"<title> <dur>") with four buttons: [미루기] [도움받기] [완료] [취소]. A tap arrives
"⏰ 태스크 30분 전" plus the existing title/time/place body) has
[미루기] [완료] [취소]. Both cards use the same tap verb.
to exactly that occurrence once and edits the card itself. A lead 완료 settles
the task early; a lead 미루기 opens the same snooze choices; a lead 취소 cancels this
occurrence exactly like the start card's 취소. Any of these taps suppresses
  already shows the result (✅ 완료, the snooze choices, ⏰ 미룸 · <when>).
  no confirmation line, no placeholder such as "(출력 없음)" / "(응답 없음)",
    "말해보카는 앱 열고 오늘 레슨 하나만, 5분".
  미루기 / 완료 / 취소 buttons.
  "완료" is the chat completion path, reference/completion-chat.md).
30m / 1h / 2h, only within today, plus [말로 하기]. Other routines offer
[내일 HH:MM] only if their next occurrence is after tomorrow. One-off tasks:
30m / 1h / tomorrow plus [말로 하기]. Every gap shows `gap · HH:MM`.
The separate 취소 button skips only the tapped occurrence.
`ASK_TIME`: ask `question` verbatim ("언제로 미룰까요?"). Parse the next
"⏰ 미룸 · HH:MM" with no buttons, regardless of how many times the item was postponed. Old 줄일까요 / 옮길까요 /
뺄까요 (Shorten it? / Move it? / Drop it?) taps return `SPENT`: reply exactly
말해보카 방금 하셨어요?
[방금 했어요] [9시에 했어요]
Pass either label or a typed time such as `11시쯤` verbatim to `start-tap`.
`취소` / `Cancel` calls `start-tap` on the bound bubble. `CANCELLED`
