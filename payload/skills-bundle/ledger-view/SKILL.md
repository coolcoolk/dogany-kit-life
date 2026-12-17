---
name: ledger-view
display_name: 자원×대상 흐름
description: >-
  Read resource-by-entity flows when the owner asks how money or time crossed a target or instrument, including
  per-person spending/time, per-card/account incoming or outgoing flows, recurring flows or where an item went. Also
  read or capture stated balances, cash holdings and card bills and manage installment facts and remaining installments
  from the kit's stored instruments and obligations. Also any card/account identity, role, purpose, reimbursement or
  exclusion question ("이 카드 뭐야", "법인카드야?"): read purpose-get first. Entry depends on requested breakdown and
  available facts, not wording. A content-free request to begin ledger use while onboarding is outstanding hands to
  ledger-setup; completed setup alone does not restart it. NOT for spend capture or plain category/day/week/month spend totals (ledger-log), the
  retro review of collected items (ledger-session) or card / fixed-cost setup (ledger-setup) -- the ledger module's
  siblings, back in the kit since 2.46.0.
owner_command:
  group: kit_life
  order: 50
  name:
    ko: 돈 흐름 보기
    en: View money flow
---
Owner language: read i18n/ko.md (section "SKILL.md") before matching or speaking; ko today.

# ledger-view

Read-only surface of the resource x entity crossing: money per payment
instrument (v_entity_flow), time per target (v_entity_time_alloc),
attribution coverage. writes nothing, ever. all via
`LKIT="${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh"`; no raw SQL, no network.

## verbs

```
entity-list                                   -> id token display status n_deltas
entity-flow <YYYY-MM|YYYY> [target] [--resource <token>]   (default money)
      per-target inflow/outflow + unattributed line (always) + coverage +
      domain/state + criterion= lines
entity-time <YYYY-MM|YYYY> [target]
      allocated minutes per target (blocks x weight); zero links ->
      the zero-target-links line (speak the exact ko.md line); excluded= broken-weight blocks
criterion-list [domain]                       criteria + domain state
```
target = entity-list token | ko display | id, exact. 0 / ambiguous -> verb
refuses with candidates: relay, never pick silently. period YYYY-MM or YYYY only.

## money questions (ledger v6 reads)

- "how much did I spend on OO" -> `spend-link-sum person <PERSON> --month M`, or
  `ledger-diagnosis` for the month block.
- "how much are recurring expenses" -> `ledger-diagnosis`.
- "where did <ITEM> go" -> `ledger-find <text> [--month M]`.

## hard rules

1. BALANCES ARE READINGS, NEVER DERIVED. a balance exists only as a reading
   the owner (or an app) gave (balance-set / cash-set / card-bill-set);
   never 0, never a sum of flows, never a lifetime net; keep date + source.
2. INSTALLMENTS ARE DEBT LINES, NOT SPEND. one installment = one credit-card purchase (total,
   months, rate, first billed month); detection only PROPOSES; the "card bill" word is the bill or a labelled estimate.
   read reference/balances-installments.md when the owner asks or states a balance, cash on hand, a card bill, 'this month's card bill', or an installment
   (it holds balance-set, cash-set, card-bill-set, balance-show, card-bill-month, installment-* verbs + full rules 1-2).
3. E-5: every number carries its criterion or its absence.
   - entity-flow / entity-time already emit `criterion=` lines.
   - plain spend totals (`spend-day/week/month`) emit none -> comparison
     ask ("how am I against the goal", "did I stay under the limit?") = run the total verb AND
     `criterion-list ledger` in the same turn.
   - `criterion=none` -> say no criterion is declared, frame as raw flow:
     the no-criterion reply (speak the exact ko.md line): cafe spend this month is 132,000 won; no criterion (goal/limit) is set yet,
     so only the raw flow is shown; once a criterion is set, later answers can compare against it.
   - criterion present -> quote it next to the number (e.g. "you set a 150,000 won limit,
     but this month is 132,000 won"; ko text in ko.md). observational; no achieved/missed of
     your own.
   - never invent / estimate / suggest a criterion value. proposing that the
     owner declare one is fine.
4. unattributed (deltas with no entity) stays visible whenever non-zero (example line
   in ko.md: 10 spends totalling 359,250 won with no instrument record are separate).. never fold, drop, or rename
   it (other is a category, unattributed is not; speak the ko.md labels).
5. wording follows the verb's domain state: the ko "managing" word ONLY when
   `state=managing`; unknown / collecting -> neutral (the ko "on record" / "per the ledger" words).
6. the zero-target-links line = no time data: "no per-target time records yet" (speak the exact ko.md line), stop;
   never estimate from calendar memory, never "0 min". non-zero `excluded=` ->
   mention some blocks were excluded for broken weights.

## report

- money: period first, per-target outflow/inflow lines, unattributed when non-zero,
  criterion sentence. simple table -> fenced code block.
- time: minutes -> hours (70 min -> 1 h 10 min).
- user language only; never verbs / flags / views / exit codes / tokens
  (say the card display name, not its token).
- installments: name, card, month n of N, this month amount, remaining amount, ending month;
  per-card installment total last. interest-free said as the ko interest-free word, a rate as annual N%.

## siblings

- spend capture, screenshots / files and plain totals
  (`spend-day/spend-week/spend-month`) -> ledger-log; retro review of
  collected items, `spend-unknown` sweep, monthly close -> ledger-session;
  cards / fixed costs / module onboarding -> ledger-setup (module_ledger
  siblings, back in the kit since 2.46.0).
- who is OO -> person-manage. persons are not crossing targets yet (no person entities).

Before card/account identity, role, purpose, reimbursement or exclusion answers (`purpose-get` first;
`instrument_facts` outrank memory) or imported-history identification or plan cards, follow
`../ledger-setup/reference/purpose-order.md`. Read `ledger-merchant-kinds`,
check pending business identities and save evidence with
`ledger-merchant-kind-set --source web|owner`, then re-read the plan and
pending question. Keep unresolved businesses on the existing per-payment
ask. Imported categories and golden amounts are not evidence of kind.
