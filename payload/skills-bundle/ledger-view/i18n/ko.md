# ledger-view -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read before matching or speaking.

## SKILL.md

      per-target inflow/outflow + 무귀속 line (always) + coverage +
      "대상 연결 0건: 시간 귀속 데이터 없음"; excluded= broken-weight blocks
- "OO한테 얼마 썼어" -> `spend-link-sum person <PERSON> --month M`, or
- "정기 지출 얼마야" -> `ledger-diagnosis`.
- "<ITEM> 어디 갔어" -> `ledger-find <text> [--month M]`.
   months, rate, first billed month); detection only PROPOSES; "카드값" is the bill or a labelled 추정.
   read reference/balances-installments.md when the owner asks or states a balance, cash on hand, a card bill, '이번 달 카드값', or an installment (할부)
     ask ("목표 대비 어때", "기준 안 넘었어?") = run the total verb AND
     "이번 달 카페 지출은 132,000원이에요. 아직 기준(목표/한도)을 정해둔 게
     없어서 원자료 흐름만 보여드려요. 기준을 정하시면 다음부터 대비로 말씀드릴 수 있어요."
   - criterion present -> quote it next to the number ("한도 15만원으로
     잡으셨는데 이번 달 132,000원이에요"). observational; no 달성/미달 of
4. 무귀속 (deltas with no entity) stays visible whenever non-zero ("수단
   기록이 없는 지출 10건 359,250원은 따로예요"). never fold, drop, or rename
   it (기타 is a category, 무귀속 is not).
5. wording follows the verb's domain state: "관리 중" ONLY when
   `state=managing`; unknown / collecting -> neutral ("기록상", "장부 기준").
6. `대상 연결 0건` = no time data: "아직 대상별 시간 기록이 없어요", stop;
   never estimate from calendar memory, never "0분". non-zero `excluded=` ->
- money: period first, per-target 유출/유입 lines, 무귀속 when non-zero,
- time: minutes -> hours (70분 -> 1시간 10분).
  (say 현대카드M, not its token).
- installments: name, card, n/N개월째, 이번 달 금액, 남은 금액, 끝나는 달;
  per-card 할부 합계 last. 무이자 said as 무이자, a rate as 연 N%.

## reference/balances-installments.md

card-bill-month [YYYY-MM] --say                "이번 달 카드값", verbatim
      무이자. EXISTS-style refusal "already recorded" -> confirm it is a
      per item n/N개월째, 이번 달, 남은 금액, 끝나는 달 + per-card 할부 합계,
  says 잔액 기록 없음 -> say there is no balance on record for it and
- every amount keeps its date (기준 date) and its provenance (직접 입력
  vs 자동); never merge the two, never drop the date of an old value.
- "지금 추정" is reading + recorded flow since: say 추정, never as the
- "이번 달 카드값" -> `card-bill-month --say`, verbatim: a card with a bill
  and says it is not the bill. never call recorded spend 카드값/청구액.
(무이자 = 0%), first billed month.
- the owner says they bought on 할부 ("24개월 할부로 샀어") -> the
  '할부 N개월'); card and months known -> `installment-add` in the same
- "할부 얼마 남았어 / 뭐 있어 / 몇 개월째" -> `installment-list --say`,
  남은 금액 is after this month's charge; say so if asked.
  owner with their buttons ([할부로 적기] [아니야]); confirm ->
- "다 갚았어 / 끝났어" -> `installment-done`; "취소했어 / 환불" ->
- "이번 달 / 다음 달 카드값" -> `card-bill-month [YYYY-MM] --say`,
  one-off spend + the installment charges due that month: say 추정, never
  청구액. the installment purchase itself is not counted at full amount.
