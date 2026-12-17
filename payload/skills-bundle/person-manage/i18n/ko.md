# person-manage -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies and buttons, and CLI examples in Korean; read before matching or speaking.

## SKILL.md

Product "찾아줘" / "다 찾아줘", gift purchase sources, and packaging searches go straight to shopping-session's search flow and concrete product cards, including follow-ups without a repeated recipient. Never answer those with generic advice or an offer to search later.
person-hops    <id|name>                    -> HOPS<TAB>n<TAB>path + CONFIRM ("관계없음 · 2다리 (박하린 딸)")
group-set      <g> name=|display_name=|status=gone   -> retire ("해체") = status=gone, history kept
owner-term wording (지인, 자녀, 생일), never the stored tokens.
- window is [now - days, +inf): "최근에 뭐 했지" and "다음에 언제 봐" are one
- an empty list is an answer ("최근 1년 기록은 없어요"), not a reason to guess.
Relationship facts = 관계 기록. Same-turn `person-set` / `person-link`,
- NEAR_MATCH -> ask the ASK line only ("혹시 김하린이랑 같은 분인가요?"). The number after NEAR_MATCH is the candidate COUNT, never an id; the id is the first column of each candidate row below it.
- ABSENT -> ask: "OO는 이미 아는 분 별명인가요, 처음 뵙는 분인가요?"
  date, so a wrong century is visible. partial ok: year only ('97년생', '1997') or month-day only ('3월 5일') is stored as is (YYYY / --MM-DD), never ask for the missing half; a later half merges into the full date.
  acquaintance business unrelated (or 가족 연인 친한친구 친구 지인 비즈니스 관계없음;
  관계없음 / 관계 없음 / 건너 아는 사이 all accepted as input).
  unrelated (shown 관계없음) = no direct tie to the user, known only through
- gender: M / F / X (X shown 기타); empty = unknown. 딸/아들 only for M/F,
  otherwise 자녀.
- hop distance ("몇 다리") is COMPUTED from links, never stored, never asked:
  family only for other kin (친척); never store a lumped 가족 link;
  딸/아들/엄마/아빠/배우자 accepted). a pair already linked as
- "C는 A, B의 딸이야" = TWO links: `person-link C A child --note 딸` and
  `person-link C B child --note 딸`, plus `person-set C gender=F` (아들 -> M).
  `friend`: a friend's child is 관계없음 (unrelated), not friend, not 지인;
  person's side: on a parent's list the daughter is 자녀).
A request no verb covers is answered "아직 그건 저장할 수 없어요" and reported
upstream. NEVER offer a direct DB edit ("직접 수정", raw SQL, editing the db
parked (a birthday, "C는 A, B의 딸") are written now with the verbs above.
- honorific (ko-locale): a THIRD-PARTY person's name is ALWAYS rendered with the locale honorific suffix "님" in user-facing output (길동이 -> 길동님). The user's own casual register for that person -- 반말, 애칭, bare given name -- is accepted as INPUT but is never echoed back in output. How the agent addresses THE USER is persona configuration (AGENT_ADDRESS, line above); this rule is about third parties and is not configurable. Applies to lookups, register confirmations, and every person mention.
