---
name: ledger-session
display_name: 가계부 정리
description: >-
  Review collected ledger evidence when the owner requests reconciliation or monthly closing, continues an active
  review, or the daily/weekly retro registry supplies its ledger section. Choose the lane from kit intake and review
  state. Daily retro reviews only automation-collected per-card items briefly; weekly retro runs the screenshot/export
  sweep and presents all pending items as one table with one answer. Group payment-intermediary identities into one
  same-line-answer block. The monthly session reviews the month, sweeps business-suspect rows and reclassifies. A bare
  start/use request while ledger onboarding is outstanding belongs to ledger-setup; completed onboarding alone never
  starts another onboarding. NOT single spend capture or reading screenshots/files (ledger-log) or setup (ledger-setup).
owner_command:
  group: kit_life
  order: 40
  name:
    ko: 가계부 정산
    en: Settle the ledger
---
Owner language: read i18n/ko.md (section "SKILL.md") before matching or speaking; ko today.

# ledger-session

All data via `$PROJECT_ROOT/service/kit_life/ledger/` and kit verbs
(`$PROJECT_ROOT/database/kit_life.sh`). No raw SQL.

## retro lane

Owner design (2026-09-24): every week one sweep (a screenshot or a Banksalad
file); the optional per-card SMS automation fills the days in between and is
checked in the daily retro. Business suspects are sorted "as soon as added, or
via the daily or weekly retro" (owner wording, ko.md).

Placement: after the retro's task/event stages, before its close. One block,
never interleaved with event questions.

0. Unread forwarded SMS first (model lane), so they land in the same table:
   `service/kit_life/ledger/sms-stage list` -> for each ref: `sms-stage show <ref>`,
   read date / amount / merchant (/ cancellation = `"operation":"reversal"`), then
   `sms-stage stage <ref> --data '{"date":..,"amount":..,"merchant":..}'`.
   Not a payment (ad, payment-due notice) -> `sms-stage drop <ref>`.
   `rejected` = your reading is not in the text: read again once; still
   rejected -> leave it and say one line to the owner.
1. The kit invokes `retro-section` from the registered provider. It supplies
   the owner-facing Korean block (automation news, weekly sweep ask, and
   numbered table); if it supplies nothing, say NOTHING about the ledger.
1b. A line in the block ending in the ko "register this number?" question (recognized text: ko.md) is the one sender
   question. "register" / "yes" -> `service/kit_life/ledger/sms-guide sender-confirm
   <sender as shown> yes` (its held SMS go in; run `retro-section` again for
   the table); "do not register" / "no" -> `... no`. Unclear -> nothing.
2. Weekly: if the block opened with the sweep ask, wait for the owner's
   screenshot / file -> ledger-log import lane (it stages and shows the table again
   with a new DIGEST). "none this week" / "later" -> go on with the table as is.
3. ONE answer to the table. Map it:
   - "fine/yes/all correct" -> apply as proposed.
   - "drop #3" / "#3 is not right" -> `--exclude 3`. "#3 later" -> `--defer 3`.
   - "#5 business" -> `--business 5`; "#5 personal" -> `--personal 5`.
   - "#2 is separate" (a "same payment as #N" row that is really a second payment) -> `--new 2`.
   - rows that said "which record/payment" -> owner names it; look it up with
     `spend-day <date>` and pass `--attach N=s<id>` / `--reversal N=s<id>`;
     unresolved -> `--defer N`.
   - methods the kit already resolved are never asked about; the review
     lists only truly unresolved rows. A row that says "which card" ->
     owner names the card -> `method-upd` that card's aliases (ledger-setup
     rule), `--defer N` this time.
   - the grouped block "payments via a payment agent where the purchase is not visible" (Coupay,
     Naver Pay, PG names) -> the owner's one line "2 tissue, 3 lunch" ->
     `--what 2=<name>:<category> --what 3=<name>:<category>` (one per row; name = the
     owner's words, category = one of the ko list (ko.md): meals / cafe+snacks / household / transit /
     health / learning / content+hobby / housing+infra / travel / relationships / other; unsure ->
     name only). Rows the owner skips: pass nothing. Never ask about them
     again yourself: daily -> the weekly retro asks once more; weekly -> the
     service writes other. Rows showing "like last month, X" are filled from memory.
4. `service/kit_life/ledger/review apply --lane <lane> --expect <hex> [--today <date>] [flags]`
   (`--today` = the date retro-section was given, if any.)
   Error "pending list changed" -> show again, never guess.
5. One summary line: the summary line (speak the exact ko.md line: "recorded N in the ledger, left out M"; + "K are left for next time")
   Named intermediary rows: + the named-row line (exact in ko.md: "Coupay 12,900 won noted as tissue") Daily
   rows left unnamed: + the unnamed-row line (exact in ko.md: "will ask once more about the Coupay item at the weekly retro")
6. Weekly only: `spend-unknown`; rows -> one list, one answer ->
   `spend-upd <id> scope=business|personal`. Goal: unknown remainder 0.
7. The weekly retro's month block is `ledger-diagnosis` (first weekly retro
   of a month), already inside the retro section and `month-close`. Send it
   as it comes; corrections in the owner's words -> ledger-setup lane C.
8. A block line offering the after-a-month proposal -> ledger-setup
   "after the onboarding".

Rows marked the "(I read the text message)" marker and captures introduced by the single top
line "N items read from the capture" (exact in ko.md) are model readings; the owner's answer is
their confirmation.

## session lane (on request)

1. `spend-week <monday>` -> the weekly-check question (speak the exact ko.md line: "this is how this week came out; anything missing?")
2. Missing entries -> `spend-add ... --source batch` (duplicate gate applies).
3. Run the retro lane (weekly) for anything pending.
4. Reclassify other / (unclassified) (ko category names in ko.md) -> `spend-upd <id> category=<name>`.
5. First session of a month: `spend-month <prev YYYY-MM>`; compare
   `fixed-list` against the month's rows and name missed fixed costs.
   (fixed-due / fixed-paid / perf-status are not in kit 2.28 -- G8.)
   Then `service/kit_life/ledger/month-close <prev YYYY-MM>` and add its
   lines as they are (the month's diagnosis card, a subscription tier
   change said once, usage charges counted as living costs). Exit 3 =
   nothing to add.

## report format

- weekly: total spend / by category / vs last week / count (ko labels in ko.md).
- monthly: the diagnosis card (`ledger-diagnosis`) as the service renders it.
- commentary = observations on recorded data only; no finance advice.

## discipline

- the collector never pushes; this skill never opens the topic outside a
  retro, the owner's own request, or the sweep message the owner scheduled.
- intermediary payments are never asked at payment time (ledger-log and
  its import lane included): only the retro's grouped block asks.
- owner-facing text = Korean everyday words; never verbs, flags, source keys,
  "intake", "digest", item ids, SMS texts.
- copy lint: no internal words in labels or buttons (the ko words for 'upstream', 'report',
  'intake', verb names).
- no outbound network in this skill; `--poll` and `sms-stage` read the
  host's receiver store read-only.

Before imported-history identification or plan cards, follow
`../ledger-setup/reference/purpose-order.md`. Read `ledger-merchant-kinds`,
check pending business identities and save evidence with
`ledger-merchant-kind-set --source web|owner`, then re-read the plan and
pending question. Keep unresolved businesses on the existing per-payment
ask. Imported categories and golden amounts are not evidence of kind.
