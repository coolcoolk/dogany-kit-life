# schedule-log -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read the section for a file before matching or speaking.

## SKILL.md

Product "찾아줘" / "다 찾아줘", gift purchase sources, and packaging searches go straight to shopping-session's search flow and concrete product cards, including follow-ups without a repeated recipient. Never answer those with generic advice or an offer to search later.
Owner says task/routine done, or sends any evidence of an activity done today (a photo, a sheet, a record just captured) -> read reference/completion-chat.md; `task-done-today` with that evidence (`--record-evidence` / `--photo-evidence` / `--said`) BEFORE any "recorded" reply. Message is exactly a start-card button (미루기 / 도움받기 / 완료 / 취소 / a snooze choice) -> read reference/start-card.md; `start-tap` FIRST.
"오늘 할 일" / "오늘 일정" / any day's list -> `day-card --today [--date <d>]` (`event-day`
  if given; "저녁" stays a word, never a time. no travel math / "빠듯해요 / 옮길까요" unless asked.
- stated plan = add request: first-person day + action at a place ("퇴근길에
  <place> 들러서 <X> 사야겠다", "~해야지") IS "add it". Register in the SAME
  turn; never "올리지 않았습니다 / 필요하시면 / 올릴까요". Place -> `place-resolve`
  Reply = the kit card only (+ at most one own line); no route-length / 동선 remark.
- 퇴근길/출근길 + place = a stop in the commute (owner 2026-11-11):
Mirror routing is code's: 시각 있음 -> 구글 캘린더, 시각 없음 -> 구글 태스크.
  whether to register a place ("등록해도 될까요?" has no source). write
  ask its ASK line ("혹시 김하린이랑 같은 분인가요?"); The number after NEAR_MATCH is the candidate COUNT, never an id; the id is the first column of each candidate row below it. yes ->
  registers), come back with an id. never `person-add` here. "하린님이랑
  최근에 뭐 했지" -> `person-blocks`, person-manage skill's question.
- companions named in the request ("엄마아빠랑") are linked in the SAME turn,
- calendar events get people auto-attached from title words, never asked. user says an attached person is wrong ("서준은 박서준이야" / "도윤은 빼"): `appt-person-rm <event_id> <wrong person_id>` (removal remembered per event, re-import never re-attaches); swap -> then `appt-person <event_id> <right person_id>`. no ask-back: fix, say so in one line.
   output has `PLACE_UNSET` -> follow PLACE_RELAY: never in a reply carrying an [[OPTIONS]] menu for another question, not repeated on consecutive replies; 미정 = `appt-upd <id> location=미정` (unchanged).
   (A2룸 on a booking screen) = `room=<ROOM>` (appt-add too), never in
1. span: daytime stay (office / WFH) REQUIRES hours -> ask "몇시부터 몇시?"
- live departure ("퇴근 지금", "방금 퇴근", "지금 나왔어", "지금 출발"): today's presence ends now -> `presence-move <id|ulid> <start> <now>` in the SAME turn, even when the message also asks for something else ("퇴근 지금! 장도 봐야 해" = move + the other ask). No live stay / now <= start -> no write, one line.
- cancel ("안 가게 됐어"): confirm first -> `presence-cancel <id|ulid>`.
- done ("X 했어", planned/recurring task): `task-done-today "<title-or-alias>" --or-overdue`;
- skip today ("<routine> 오늘 스킵" / "<routine> 오늘 빼줘" / "오늘 헬스 안 해"): `task-skip-today <routine|alias> [--id]`; cancels only today's open occurrence. ASK (two open) -> ask which, re-run with `--id`; NOT_FOUND -> say nothing is open today.
  -> reference/verbs.md "defer". confirm WITH time: "내일(8/25) 19시로 옮겼습니다".
- relative defer ("N시간/분 미뤄"): new start = the item's ORIGINAL start + N, never now + N;
- planned workout day (오늘 헬스 / split "미룰래" "내일로"): NOT task-reschedule ->
- a day's list ("오늘 할 일", "what do I have today") -> §0.
- travel rows (이동/약속 버퍼; `event-day --with-derived` ids) are the
- no verb for it -> "아직 저장 못 해요, 업스트림에 보고" -- never offer "직접 수정".

## reference/completion-chat.md

A bare button text from a start reminder (미루기 / 도움받기 / 완료 with no token) is a start-card tap: reference/start-card.md (`start-tap` first), not this file.
When the owner says a task/routine is done (for example "말해보카 했어"),
or the owner's typed time (for example `11시쯤`) verbatim to `start-tap`.
task completion: NEVER `task-add` + `task-done-today`, no "완료" wording. Hand
state line `✅ 완료`, then the date header and the row). Your whole reply is
- a tap arrives as the button's text (e.g. `완료`; the confirm code rides
- the owner types it (`응 했어`, `완료`) -> `--said "<their words, verbatim>"`.
  of the owner's own caption of that photo naming the task (`헬스 끝냈어`);
occurrence ("오늘 헬스 스킵"): `task-skip-today`, never `task-archive`. Relay the CARD block exactly

## reference/errand.md

it). ERRAND line: reply names the deadline only ("18:30 마감 전에
다녀오시면 돼요"); the latest departure and the time to spare
## commute stop (퇴근길 / 출근길 + place)
"퇴근길에 <place> 들러서 <X>" = 회사 -> place -> 집; owner: shopping stop ~15 min.
2. office end = that day's 회사 presence end (`event-day <day>`). No presence -> ask nothing
3. travel 회사->place minutes = the saved edge (travel-leg.md lookup if missing).
   The kit derives the legs 회사->place and place->집 (replaces the direct leg).
   Live 2026-11-11: 18:00 end, 30 min -> 18:30-18:45, direct 회사->집 leg dropped.
5. 출근길 = mirror: 집 -> place -> 회사, stop ends so arrival = office start

## reference/start-card.md

# Start-card taps (미루기 / 도움받기 / 완료 / 취소)
Read when the owner's message is exactly one start-card button text: 미루기,
도움받기, 완료, 취소, clock-labeled snooze choices, 말로 하기, completion-time
The kit posts every task/routine start reminder itself ("🚨 태스크 시작" /
"<title> <dur>") with four buttons: [미루기] [도움받기] [완료] [취소]. A tap arrives
as the button's text. The plain task/routine lead alert ("⏰ 태스크 30분 전")
has [미루기] [완료] [취소]; a lead 취소 cancels that occurrence exactly like the
start card's 취소 and suppresses the later start alert.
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
Plain chat "<routine> 오늘 스킵 / 빼줘 / 취소" (no card reply) ->
exactly like the 취소 button (same `CANCELLED` JSON and CARD block; relay the

## reference/travel-leg.md

signal alone never authorizes an owner question. never say "이동 시간 잡아놨어요" off a
stopgap; if mentioned: "장소를 몰라서 일단 1시간으로 잡아뒀어요". real answer
| `near_place` | nothing minted; location LOOKS LIKE a place on file (col 5 = that place's name) | complete map/hinted map/WebSearch first; then ask "혹시 <col 5>랑 같은 곳인가요?" (only this). yes -> `near-match-accept place "<col 5>" "<col 3>"`; no -> `near-match-refuse place "<col 5>" "<col 3>"`. then `appt-travel-attach <eid>`. never `travel-place-add` here. |
("아까 4시 반에 새봄브루어리 갔었어"): write it with
card shows "이동 시간 미정" in that gap. if asked: "그 구간은 이동 시간을 몰라서
비워 뒀어요". never invent a duration.
- venue names a ROOM ("<PLACE> D룸", "12층"): since 050 resolves to the
     "대중교통 55분(간선버스 > 3호선 > 4호선) 기준으로 이동 블록 넣었어요.
     차로 가시면 말씀해 주세요." / NEGLIGIBLE: "가까운 곳이라 이동 블록 없이
     등록했어요." field 5 empty -> minutes only. never paste the raw line.
     one-trip override ("이번엔 차로 갈 거야") -> rerun with `car|walk`, attach
     again, report. NOT a config change. standing change ("요즘은 차로 다녀")
   - `MODE_UNKNOWN` (exit 4) -> ask once: "보통 뭐 타고 다니세요? 대중교통 /
     자가용 / 도보 / 자전거" -> transit|car|walk|bike -> `config-set
     one-way minutes ("<dest>까지 자전거로 편도 몇 분?") -> `travel-edge-add
   registered; ask "혹시 <existing>랑 같은 곳인가요?", accept/refuse as in
- `<route>` = "<mode> <total>분: <leg> > <leg> ..." (may be empty; always present on RESOLVED/NEGLIGIBLE).
use `place-resolve` first. ABSENT = pass the venue TEXT as location, area kept when said ("해솔에서 새봄 브루어리" -> "새봄 브루어리
(해솔)"); say nothing about it: no place-manage, no address, no

## reference/verbs.md

name or end. Never hand checking back with "다르면 알려 주세요" or "if it differs,
or a menu answer is not a reset. `location=미정` handling is unchanged.
- "이동은 캘린더에 올리지 마", "이동 캘린더 보기 싫어", "이동 그룹캘린더 안 쓸래"
- "이동 캘린더 다시 켜줘", "이동을 다시 캘린더에 올려줘"
OFF: "이제 이동은 캘린더에 안 올려요. 출발 알림과 고정핀의 이동 줄은 그대로 와요."
ON: "이동을 다시 캘린더에 올릴게요."
- "버퍼 10분으로" -> `buffer-set --scope default --minutes 10`.
- "퇴근하고 바로 가는 약속은 버퍼 없이" ->
- "이 사람 약속은 항상 15분" -> resolve the person first, then
- "이번 약속만 5분" ->
- "아까 그거 취소" after a buffer change -> `buffer-undo`.
- "버퍼 설정 어떻게 돼 있어?" -> `buffer-show`.
"앞 일정 때문에 여유가 N분뿐이에요"; other squeezed margins need no warning.
Relay the day card's `HH:MM 출발 · 여유 N분 · HH:MM 도착` unchanged. The
        query was a ROUTINE anchor ('헬스'); field 3 = real place name
    (B2룸 beside A2룸) registered silently; TYPE_ASK = kit-unknown name,
    location 미정 (also "장소 미정") = the owner said the place is undecided:
    recorded as-is, card shows 장소 미정, never asked again, no travel.
    "11/27(금) 10:00 ~ 11/29(일) 12:00". --in / place '-' / --then: see
    (same date twice for one day). For "오늘 휴가야", title is the
day-card --today [--date <date>]      THE reply to "오늘 할 일" / "할일 목록" /
                                       "오늘 일정": the workbench card's header,
    upsert; text form '평일 09:30-18:30 (점심 13:00-14:00), 토 09:30-14:30,
    일/공휴일 휴무'; JSON {"mon".."sun"|"weekdays"|"weekend"|"holiday":
A row starting outside the hours carries a card suffix (`← 영업시간 밖
(09:30~18:30)` / `← 휴무일` / `← 휴게시간 (13:00~14:00)`): say so and offer
Reply: the deadline only ("오늘 18:30 마감 전에 다녀오시면 돼요"); the latest
(the card row then ends in `← 늦어도 17:35 출발 (여유 15분)` /
`(25분 모자라요)`). The card row reads `마감 18:30 <title> / <place>`. The
departure alert comes by itself (`📍 볼일 알림`: `늦어도 17:35 출발` /
`<title> 마감 18:30` / route), from the task's own notify policy.
## a stay after an appointment ("거기서 자고 간다", "외박", "바로 거기서 간다")
(`이동: ...`, `약속 버퍼: ...`; `event-day --with-derived` lists their ids on
- `--then <id>`: "아침에 바로 이 약속으로" -- that appointment leaves from the
  starts during the stay; the card says `← 겹침: ...`. One line to the
  stay are linked now (next section); a birthday or "C는 A, B의 딸" in the
Mirror routing is code's: 시각 있음 -> 구글 캘린더, 시각 없음 -> 구글 태스크
appointment, so never file a stay as a task to reach the calendar. 집쉼
(home non-work presence) is hidden, not mirrored, by design; 재택/회사 mirror.
UNLESS times were stated ("27 10시쯤 출발, 29 낮쯤 복귀" -> timed
`2026-11-27T10:00` `2026-11-29T12:00`; 낮 = 12:00, say so). keep them.
right after an appointment ("거기서 자고", "외박", "바로 거기서 간다")
and PM for 1..12: at 21:18, `9:30으로미뤄줘` -> today 21:30; at 07:00 ->
today 09:30. At 22:00 it rolls to tomorrow 09:30. `내일 9시반` -> tomorrow
09:30; `오후 9시반` -> next 21:30. An explicit day wins (an unqualified
오전/오후 fixes AM/PM. Supports H:MM, N시,
N시반, N시M분, native Korean hours, today/tomorrow/모레 or an ISO date.
planned workout day plus companions (e.g. 인바디) move together. No --apply ->
screen (optional reason line, `> ` quote block, `일정을 변경할까요?`) ending at the first
`\tsplit=` field: relay it exactly as printed, then the buttons [변경] [그대로 두기]
