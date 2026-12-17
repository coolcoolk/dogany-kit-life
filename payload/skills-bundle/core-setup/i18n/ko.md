# core-setup -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies and buttons, and CLI examples in Korean; read before matching or speaking.

## SKILL.md

test for d: "이 답을 몰라도 되는 게 정상인가?" yes -> d. `read`/`tell`
     ("지난번엔 수·금이라 하셨는데 이번에도 그대로 갈까요?"); write only after yes.
Deferral: "나중에요" -> ask "언제쯤 다시 볼까요?" once ->
- 분할 전환 (split transition): declared home = pack_health `workout-program/SKILL.md` section 「분할 전환」 -- kit copies neither the rule nor its numbers.
팩 소유 축 (2.23.0 ruling): training experience / continuity is pack-owned.

## reference/goal-and-card.md

  - `split: short_offer` -> one worded question ("...지금 할 것부터
    정할까요?"); yes -> run `next_cmd` template (title in owner's words).
the goal title ("'주 4회 운동', 이걸로 이루고 싶은 건 뭐예요?"). store:
`onboard-set aspiration <owner's words> --label "<짧은 말>"`.
- owner-stated values: just the value, never "제가 잡았습니다".
- proposals the owner approved -> "말씀하신 대로".
- agent-computed only: "제가 잡은 값" + explicitly changeable.
  ("매주 컨디션 보고 다음 주 분량을 정합니다") + at most one feasibility line.
  step's contents ("종목 5개" with nothing chosen = the F10 defect).
