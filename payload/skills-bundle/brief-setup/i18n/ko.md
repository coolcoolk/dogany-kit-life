# brief-setup -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read before matching or speaking.

## SKILL.md

   - a time per slot -> `--morning HH:MM` / `--retro HH:MM` (24h; "7시 반" =
     07:30, "밤 10시" = 22:00; ambiguous am/pm -> ask once).
   - "그대로" / skip -> no time flag (the setter keeps the live times).

## first-install.md

   with 캘린더 관리 (a brief that arrives before any schedule is set up reads as wrong).
## B. 캘린더 관리
    message, last) `life_setup.calendar.connect_later`. Later, "캘린더
    연결" starts the same framework procedure.
  예) lines: the format to type, not buttons). No time information here.
  appears: `life_setup.result.schedule` (📅 일정), `life_setup.result.task`
  (✅ 할 일), `life_setup.result.routine` (🔁 루틴). A place-less
  appointment prints PLACE_ASK (existing): ask it; "미정" ->
  `$LKIT appt-upd <id> location=미정`, never asked again.
  (`life_setup.tell.both`, spoken times: "아침 6시, 밤 10시에 보내
  드릴게요...") with ONE button, the `BUTTON` row
  (`life_setup.keep_button`, [이 시간 그대로]).
  - button / "그대로" -> `$BT` (no time flag) -> `life_setup.done.both`
    ("아침 6시 브리핑, 밤 10시 일간회고로 맞춰 뒀어요.").
    [`retro.weekly.catchup.on` | `retro.weekly.catchup.off`] ("주간회고를
    일요일에 못 하면 다음 날 아침에 이어서 할까요?" [다음 날 아침에 하기]
    [그냥 넘기기]) -> `$BT --catchup on|off` -> its `SAY` line. Stored as
  then ask it verbatim (`travel.origin.ask`: "<요일> <제목>, 출발하는 곳과
  주소를 대략 알려 주세요..."). Answer ->
  also prints `PRESENCE_OFFER` (`travel.presence.offer`, 예) 월-금 9시-6시)
  with one button `PRESENCE_BUTTON` (`travel.presence.later`, [나중에
  할게요]). Days + hours -> `$LKIT routine add "<place>" "<days>"
  of 식단과 운동).
## C. 식단과 운동
- **C1 prompt** -- say `life_setup.health.prompt` (ends "오늘 먹은 것부터
  하나 보내 보시겠어요?"). No routine is switched on.
  (`meal.target.offer.set` | `meal.target.offer.skip`). 목표 정하기 ->
  `$LKIT meal-target-ask` (`meal.target.ask`: 키/몸무게/나이/성별/방향,
  card with bars. 기록만 할게요 -> C4. Never offered again (config
## D. 가계부
  if that cron runs with `--repair`. B1 promises "나중에 연결하면 그동안
  넣은 것도 같이 올라가요". (Verified: reconcile --repair enqueues every
- bridge (DGN-1813): single-button messages ([이 시간 그대로], [나중에
  할게요]) without "1." numbering, buttons on the body message.
