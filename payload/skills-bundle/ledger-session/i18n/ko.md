# ledger-session -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read before matching or speaking.

## SKILL.md

checked in the daily retro. Business suspects are sorted "추가되는 즉시 혹은
일일회고 주간회고 통해서".
   read date / amount / merchant (/ 취소 = `"operation":"reversal"`), then
   Not a payment (ad, 결제예정 안내) -> `sms-stage drop <ref>`.
1b. A line in the block ending in "이 번호를 등록할까요?" is the one sender
   question. "등록" / "응" -> `service/kit_life/ledger/sms-guide sender-confirm
   the table); "등록 안 함" / "아니" -> `... no`. Unclear -> nothing.
   with a new DIGEST). "이번 주는 없어" / "나중에" -> go on with the table as is.
   - "좋아/응/다 맞아" -> apply as proposed.
   - "3번 빼" / "3번 아니야" -> `--exclude 3`. "3번 나중에" -> `--defer 3`.
   - "5번 사업" -> `--business 5`; "5번 개인" -> `--personal 5`.
   - "2번은 따로야" (a "N번과 같은 결제" row that is really a second payment) -> `--new 2`.
   - rows that said "어느 기록/결제" -> owner names it; look it up with
     lists only truly unresolved rows. A row that says "어느 카드인지" ->
   - the grouped block "결제대행이라 뭘 샀는지 안 보이는 결제" (쿠페이,
     네이버페이, PG names) -> the owner's one line "2 휴지, 3 점심" ->
     `--what 2=휴지:생활용품 --what 3=점심:식생활` (one per row; name = the
     owner's words, category = one of 식생활 / 카페/간식 / 생활용품 / 이동 /
     건강 / 학습 / 콘텐츠/취미 / 주거/인프라 / 여행 / 관계 / 기타; unsure ->
     service writes 기타. Rows showing "지난달처럼 X" are filled from memory.
5. One summary line: "가계부에 N건 적고, M건은 뺐어요." (+ "K건은 다음에 봐요.")
   Named intermediary rows: + "쿠페이 12,900원은 휴지로 적어뒀어요." Daily
   rows left unnamed: + "쿠페이 건은 주간회고 때 한 번 더 여쭐게요."
Rows marked "(문자를 제가 읽었어요)" and captures introduced by the single top
line "캡처에서 읽은 N건이에요." are model readings; the owner's answer is
1. `spend-week <monday>` -> "이번 주 이렇게 잡혔어요, 빠진 거 있어요?"
4. Reclassify 기타 / (미분류) -> `spend-upd <id> category=<name>`.
- weekly: 총지출 / 카테고리별 / 전주 대비 / 건수.
- copy lint: no internal words in labels or buttons ('업스트림', '제보',
