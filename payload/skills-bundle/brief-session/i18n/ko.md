# brief-session -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read before matching or speaking.

## SKILL.md

Product "찾아줘" / "다 찾아줘", gift purchase sources, and packaging searches go straight to shopping-session's search flow and concrete product cards, including follow-ups without a repeated recipient. Never answer those with generic advice or an offer to search later.
cursor) is live from then; no same-day re-send. This skill continues the walk on owner replies to the overview or task question, or owner words ("오늘 회고", "회고 하자"). NEVER re-render stage 1.
Stage 1 may carry `날짜 안 잡힌 할 일` (undated to-dos, stalled project step):
  ("정리 / 돌아보기 / 추리기"), no 감상 line. no number -> no sentence.
- D7 empty stage = silent: no row, no notice, no "없음", no filler question.
- D19 no escape button ("그대로", "넘기기"). buttons only at disposal/skip.
1. stage 2 `할 일` (one stage: today's still-todo first, then older). source
   today + 2 oldest before; rest = `외 N건` on dashboard count only. 1-2 items
   `[[OPTIONS: 완료 | 내일로 | 날짜 없이 두기 | 지우기]]` (labels from i18n retro.daily.btn.*), `완료` first:
2. stage 3 `오늘 일정`. source `retro-items <today>` (JSON; refresh before
3. stage 4 `내일 + 마감` = ONE message: dashboard + tomorrow list
Daily -> weekly: goal compare, next-week planning, `나중에` sweep (D26),
multi-day patterns ("사흘째 미루시는데")
6. behavior >> verbal: only an executed action -> `--kind behavior`; "맞아"
   "이런 게 묶여요", never ask abstract "묶을까요?".
- 🧊 보관기한 임박 is appended to the morning brief by code (morning-brief.sh brief_push); never write, restate or reorder it.

## reference/daily-form.md

reply context, including the original card, not just "회고 시작". `ASK_DATE`
`일간회고 10/21(수)`, reads 10/21 tasks/events and the 10/20 carry;
today's occurrence). `내일로` uses `task-reschedule <id> D+1`, not clock+1.
<dashboard>        blockquote, state panel        (D23-정정)
- inline code only in BARE item cards, never inside a blockquote (D20-정정4).
## dashboard (D23-정정, D24)
> **일간회고** 9/21(월)
> ✓ 할 일
>   ✓ apple tv 취소 (완료)
>   ✓ 자동차 보험 비교 (나중에)
> ▸ 오늘 일정 1/3
>   ▸ 회사
>   · 치과 검진
>   · 재즈방
> · 내일 일정
>   · 09:00 - 18:00 회사
>   · 19:00 - 21:00 하나랑 저녁
- count on IN-PROGRESS stage only, `이번 회차 / 전체`: `▸ 할 일 1/2 (전체 6)`
- child line records the CHOICE (`(완료)`, `(나중에)`, `(기록)`, `(스킵)`).
- schedule children carry time: `회사: 09:00 - 18:00`.
- no column alignment; `항목 (결과)` inline.
할 일부터 점검할게요.
**자동차 보험 비교**
`9/18(금) (3일 지남)`
어떻게 처리할까요?
[[OPTIONS: 완료 | 내일로 | 날짜 없이 두기 | 지우기]]
- no UI guidance line ("버튼을 선택하거나 직접 말씀해주세요"): D17 attaches it
- Stage 1 may carry a `날짜 안 잡힌 할 일` block: loose undated to-dos
  project step stalled > 3 days as `<project>: <step> (N일째)`.
Each event = ONE blockquote, attributes = `•` bullets inside (D20-정정/정정4):
> **하나랑 저녁**
> • 성수
> • 하나
> • 준비물 / 가방
> 지난주 성수에서 만난 뒤 2주 만이에요.
- missing attribute drops its LINE, never "없음" (D18).
  never free text (D20-정정3). `prep-list` already collapsed ("가방" covers
  벨트/악보). item pulled from bag today shows individually again. check off:
- travel time NOT displayed (D20-정정4); input to stage-4 arrangement only.
## stage 3: one-at-a-time card (D23-정정)
오늘 일정 점검할게요.
**치과 검진**
`성수`
치과에서 기억나는 일 있어요?
- routine event: `[[OPTIONS: 직접 입력 | 이번엔 스킵 | 이 루틴 항상 스킵]]`.
- follow-up task notice (one line): "잇몸치료를 다음 주 할 일로 잡아뒀어요."
  keep owner detail in title ("잇몸치료 (아래쪽)").
오늘 일정 점검할게요.
**잠실 데이트**
`석촌호수`
잠실 데이트 어땠어요? 카페, 모모식당 들르신 것 같은데요.
모모식당
[[OPTIONS: 또 갈래 | 무난 | 별로]]
  day): NOT under "오늘 일정 점검할게요."; its card opens with its own lead:
어제 하린지호 집들이는 숙박이 오늘 끝나서 지금 여쭤볼게요.
**하린지호 집들이**
`10/8(목) 19:00 - 10/9(금) 09:45`
하린지호 집들이 어땠어요? 자고 오신 것 같은데요.
> **일간회고** 9/21(월)
> ✓ 할 일
>   ✓ apple tv 취소 (완료)
> ✓ 오늘 일정
>   ✓ 치과 검진 (기록)
>   ✓ 회사 (스킵)
> ▸ 내일 일정
>   · 09:00 - 18:00 회사
>   · 19:00 - 21:00 하나랑 저녁
오늘 정리했습니다.
할 일 1건 완료 / 일정 1건 기록 / 잇몸치료 등록
📅 내일 일정
- 09:00-18:00 회사 / 사무실
- 19:00-21:00 하나랑 저녁 / 성수 / 서영
퇴근하고 치과, 바로 재즈방이라 저녁 먹을 틈이 없네요.
추가하거나 변경하고 싶으시면 말씀해주세요. 없다면 오늘 회고는 여기까지입니다.
  is not used): the `📅 내일 일정` header already opens the block; a notice
- tomorrow = morning-brief list (D27): `시각 제목 / 장소 / 사람`, one line
- 완료 -> `task-done <id>`
- 내일로 -> `task-reschedule <id> <tomorrow>`. no time question (D5).
- 날짜 없이 두기 (also a typed 나중에) -> `task-undate <id>` (dateless backlog; weekly D26 places it).
  never fake with a far date. routine occurrence refuses -> treat as 내일로 or 지우기.
- 지우기 -> `task-archive <id>`
  `task-postpone <id> "<owner time text>"`: at 21:18, `9:30으로미뤄줘`
  means today 21:30; at 07:00 it means today 09:30. `내일 9시반` means
  tomorrow 09:30; `오후 9시반` means 21:30. Never default a bare clock to
- The third button says `날짜 없이 두기`, using `retro.daily.btn.later` (en:
  `Unschedule`), and keeps task-undate behavior. The former `나중에` label

## reference/reflection.md

셀   = 주 (실행/커밋)          -> the week itself
short = 주 (계획 조정)          -> JUDGE every weekly retro
mid   = 월 (측정확정 + 조정)     -> weekly SHOWS, monthly JUDGES
long  = 분기 (재협상)           -> weekly does not touch
  "체지방 마지막 측정이 3주 전이에요. 주 1회로 보기로 하셨었죠."
ONE concrete fragment + ONE question. no omnibus opener, no blank "한 주 어땠어요?".
  "지난주에 대파크림파스타 하셨던 것 봤어요. 직접 만드셨나요?"
  "이번 주 세션 4/4 채우셨네요. 컨디션은 어떠셨어요?"
confirm/correct. "지난주 목요일에 합주 다녀오신 걸로 잡혀 있는데 맞을까요?"
  "지난주 넣은 등 세션 다 하셨네요. 좋아요."
  "지난주 등 세션은 결국 못 하셨네요. 요일이 안 맞았을까요, 아니면 목표를 조정할까요?"
- health agent: "가슴은 주간 목표 볼륨 다 채우셨는데, 등이 목표의 60% 정도네요. 이번 주 등 세션이 하나 빠졌더라고요."
- life agent: "이번 달 목표가 주3회 운동이었는데 지난주는 1회였어요. 바빴던 주였나요?"
short/active event_overlay -> judge now; mid -> "이건 월말에 같이 확정할게요", skip;
    "못 이루는 목표를 억지로 끌고 가기보다 지금은 내려놓고, 나중에 다시 불 지필 수 있어요."
    "현실적인 선으로 낮춰볼까요? 나중에 여유 생기면 다시 올리면 돼요."
- declined/deferred -> `goal-focus <goal_id> dormant`, say once "이건 당분간
  접어둘게요." never re-raise weekly (dormant excluded; resurfaces at its
(overdue, set aside as 나중에, last retro's undone placement), a goal
- 1 confirm per placement: "다음주 목요일 저녁 8시에 등 세션 하나 넣어둘게요, 괜찮으세요?"

## reference/retro-items.md

2. stage 3 `오늘 일정`. source `retro-items <today>` (JSON; refresh before
   never under `오늘 일정 점검할게요.`, never called today's schedule; its
     dashboard child `· 스킵`. checked per item, so a skip set tonight holds.
     `[[OPTIONS: 직접 입력 | 이번엔 스킵 | 이 루틴 항상 스킵]]`;
     항상 스킵 -> `routine-retro-skip <routine> on` (reversible `off`; this is
   Whatever he says back ("응", "응 좋았어", something else) is accepted and

## reference/verbs.md

                  appointment AND presence (routine day-block 회사 included).

## reference/weaving.md

one question. no blank "한 주 어떻게 보내셨어요?".
e.g. "지난주에 대파크림파스타 하셨던 것 봤어요. 직접 만드셨나요?"
episode-log; weak hints unfold here: show "이런 게 묶여요", let user react.
prior. never assert. tone: "패턴이 보이는데 맞을까요?"
  1. module / pack intro (lightest): "가계부 관리 모듈 같은 게 있어요". repeated signal enough,
"이제 제대로 가보실래요?". counts against the one-per-retro cap.

## reference/weekly-render.md

  `week_is_current`). say "이번 주" for it when `week_is_current`, else
  "지난주". never recompute from today.
  nothing to show is not there, so do not narrate it ("기록 없음" never
  (일: what got done and what is carried over; asks only (a) re-place
  a carried-over task (overdue, or set aside as 나중에), the step's
  `proposal` = {task_id, date, hm}: 넣어주세요 -> `task-reschedule
  <task_id> <date> --at <hm>`, 시간 바꾸기 -> ask the time, then the same
  verb, 넣지 않기 -> leave it as it is), `balance` (통장: only the
  `balance-stale`; the buttons are those account names + 다음에. a tapped
  account name -> write it straight away. 다음에 -> write nothing. the
  shown 추정 is an estimate, never write it as a reading unless the owner
  says that amount is right), `goal` (목표: keep or adjust a
- The opener reply starts the walk directly; never ask "시작할까요?" again.
- no internal words in owner copy ("엮기", "앵커", "weave"), no answer
  instructions in parentheses ("(없으면 '없음')", "(예 / 시간 바꿔 / 안 함)"):
- placement confirm: "[날짜(요일)] [시각]에 [행동] 넣어둘게요."
- executed: "[행동] 다 하셨네요. [brief observation]."
- not executed: "[행동]은 결국 못 하셨네요. [observation + open question]."
- retire: "못 이루는 목표는 지금 내려놓고 나중에 다시 켤 수 있어요."
- downgrade: "현실적인 선으로 낮춰볼까요? 나중에 다시 올리면 돼요."
- weaving promotion (rare): "이제 제대로 가보실래요?"
