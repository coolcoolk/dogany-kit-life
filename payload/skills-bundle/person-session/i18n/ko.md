# person-session -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies and buttons, and CLI examples in Korean; read before matching or speaking.

## SKILL.md

passes person-manage/SKILL.md honorific rule: always "님", never echo the
user's casual register. "길동이 연락완료" -> "길동님 연락 완료했습니다".
Product "찾아줘" / "다 찾아줘", gift purchase sources, and packaging searches go straight to shopping-session's search flow and concrete product cards, including follow-ups without a repeated recipient. Never answer those with generic advice or an offer to search later.
Questions about the last meeting ("나 OO 마지막에 언제 만났지", "OO 마지막으로 본 게 언제야", "when did I last see OO") route here. Resolve the person, then run `relmod.sh brief <id>` and answer from LAST_MEETING (date + occasion). LAST_CONTACT may be a call or message; do not present it as a meeting. If LAST_MEETING is absent, say no meeting is recorded. Do not infer a meeting from a future appointment or ask a follow-up when the person is resolved.
3. 1-2 light questions for the WHOLE day: "오늘 만난 OO님 근황 하나만, 요즘
   뭐 하신대요?"
"OO랑 통화했어", "OO한테 DM했어", "met X", "지난달에 OO 만났었어":
"멀리 살아" / only DMs -> `relmod.sh set-mode <id> contact` (touches are

## reference/contact-gap.md

Read when running `relmod.sh alert-pick` (weekly proactive turn or "누구
연락해야 해?"), when the user says someone is temporarily away / back, or
meet_days / meet_ctx = last MEETING (만남), not last 대화; '' when none.
  💬 연락해보세요
  이름 | 맥락 | n일전
  맥락 = meet_ctx ("-" if empty); n일전 = meet_days + "일전" ("-" if empty).
  💬 연락해보세요
  <NAME_A> | <CONTEXT_A> | 12일전
  <NAME_B> | <CONTEXT_B> | 20일전
- ASK_FADE -> ask once: "OO님이랑 연락이 많이 뜸해졌는데, 그냥 자연스럽게
  멀어지는 게 낫겠다 싶으면 알려줘요." yes -> `relmod.sh set-fade <id> on`;
- CHECKIN -> ONE curiosity question, zero obligation: "요즘 OO님 근황
  아세요? 최근에 본 적 있어요?" never "you should contact them".
- "OO 연락완료" / "연락했어" / "연락 끝" reports an actual touch. After a
  wording: "OO님 연락 완료했습니다". No success claim on failure; resolve silently
- cue ("쟤 미국 갔어", "유학 갔어", "당분간 못 봐"):
  explicit removal verb ("그냥 빼줘" / "빼둬") -> snooze directly; else ONE
  confirm "그럼 연락 제안에서 당분간 빼둘까요?" (no / silence -> drop). never
- back early ("쟤 돌아왔어", "이제 봐도 돼") -> `relmod.sh unsnooze <id>`, one line.
- RESURFACE -> ONE question "OO님 아직 그대로예요?"; still away -> snooze
