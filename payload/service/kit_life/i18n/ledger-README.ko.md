# ledger-README -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies and buttons, and CLI examples in Korean; read before matching or speaking.

## README.md

| `sms-poll` | read-only poll of the transporter receiver store for `card_sms` rows the Dogany app sent (iOS Shortcut -> 도가니로 보내기); registered senders only, first-seen senders held and asked once | kit intake, `files/ledger/sms-unread.jsonl`, `files/ledger/sms-cursor.json`, `files/ledger/automation.json`, `files/ledger/sms-poll.log` |
| `sms-guide` | per-card automation how-to (from issuer data), verification lines, the owner's 등록 / 등록 안 함 answer for a sender (`sender-confirm`), issuer data table | `files/ledger/automation.json`; kit intake (a 등록 replays that sender's held SMS) |
| `missed-charge` | monthly subscriptions whose expected charge did not arrive (states `cancelled_likely` / `payment_failed`, budget held): `show` = ONE plain card, once per service and billing cycle (also appended by `retro-section`); `answer 1[,2]` cancels those through `ledger-plan-answer` (budget follows), `answer "모두 계속 써요"` keeps all until the next cycle; a later charge drops the service silently | `files/ledger/missed-charge.json`, kit subscription fact |
  automation -> the app's 도가니로 보내기 action with 문자 본문 + 보낸 사람)
- `intermediaries.json` -- payment intermediaries (쿠페이, 네이버페이, PG
  landing as an unexplained 기타. Schema: `ledgerlib/opaque.py`.
Do not add a choice list or a `선택:` line to the message body.
Route “2차도 있었어” to `onboarding say "2차도 있었어" [RECEIPT_ID]`.
`지출 다시 선택` toggles the displayed expenses, then previews the selected
pair. `금액 수정` holds a free reply. Resolve the owner's named expenses,
Guesses appear first; `unknown` retains the `(은행 미확인)` display. Relay these
by “다 골랐어요”. Relay `ask` as HTML with its blockquotes intact. Selected
A correction such as `onboarding answer review_roster '1 토스뱅크 통장'
--said '1 토스뱅크 통장'` changes that numbered card’s paying account and
its recent transactions, then “맞아요” / “다르게 써요”. Confirming stores the
guess with `origin=user`. “다르게 써요” opens five toggle buttons (월급·고정비,
생활비, 저축, 사업, 안 따짐) and “다 골랐어요”; done stores all selections with
`origin=user`. 안 따짐 is exclusive. Selection changes do not write until done.
sentence and 이어서/처음부터. Continue retains the issued question and callback;
`review_deposit_<id>`, exact amount formatting, receiver account, 기타 수입,
name such as 쿠팡이츠 still applies to all of that business's charges. When
