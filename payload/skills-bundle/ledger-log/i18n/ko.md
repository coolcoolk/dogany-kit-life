# ledger-log -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies and buttons, and CLI examples in Korean; read before matching or speaking.

## SKILL.md

criterion-list ledger              REQUIRED beside any "목표 대비" answer
## 목표 대비 answers
- capture never routes to generic memory; never "기억해둘게요".
cash on hand, card bills and "이번 달 카드값" -> ledger-view.

## reference/import.md

   card, and whether it is a payment / cancel (취소, 환불 on a line that
   reverses an earlier one) / transfer (이체, 카드대금) / income (입금, 급여).
   An error mentioning headers -> "이 파일은 뱅크샐러드 형식이 아니어서 못
   읽었어요. 뱅크샐러드 앱에서 내보낸 파일인지 확인해주세요." Toss has no file
"카드 문자 N건 받아뒀어요. 회고 때 한 번에 볼게요." (N = staged + unread).
`status: error` -> "카드 문자를 지금 못 읽었어요. 밤에 다시 볼게요."
A bank/card export (뱅크샐러드 file) records the account or card and the merchant.
It does not mark the payment channel at the counter: 토스 페이스페이, 삼성페이,
애플페이 and similar taps appear only as the card/account row with the shop name.
A row whose merchant IS a wallet name (e.g. "토스페이" on 토스뱅크 통장) is
- the owner names it ("페이스페이는 토스뱅크 체크카드로 결제돼") -> record it once:
