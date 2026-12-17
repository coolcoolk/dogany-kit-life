# Current ledger onboarding order
Owner language: read ../i18n/ko.md (section "reference/purpose-order.md") before matching or speaking; ko today.

For month questions, run `database/kit_life.sh ledger-find --month YYYY-MM [--min-amount WON]` for all recorded rows and known upcoming charges in one JSON read.

New starts and explicit restarts use the history/reduction flow. The old
v6 aim/source/review flow applies only to an already-started legacy session.
Do not start that legacy sequence for a new ledger.

A typed reply matching an issued button label is an answer to that question,
including its displayed number (for example "5. <skip-for-now label>" (../i18n/ko.md "reference/purpose-order.md")). Resolve it
against the issued question's choices and call `onboarding answer ID VALUE
--said "exact owner words"`; use the returned choice value, never invent a
callback. Full labels are also accepted by the relay. Do not send the owner
back to press the button.

1. Run `service/kit_life/ledger/onboarding next` and relay its returned
   question and keyboard unchanged, one question per message. `parts`
   selects `record`, `past`, `plan`, or `all`.
2. An empty history asks `source` before intake. Pass the actual app token
   from the returned choices (for example `banksalad` or `toss`), `other`,
   or `none`; `app` is not an app token. Use the service's region choices.
   Existing imported history skips this question. File/capture controls
   follow the source answer. `how` requests dated export instructions;
   when the tool returns `lookup`, perform that lookup and save its result
   with `onboarding lookup-set`, then call `next` again. Never invent steps.
3. Import the owner's file through `onboarding import <path>`, or stage
   screenshots through the existing capture service. Relay its returned
   acknowledgment. Preserve duplicate detection and password-stdin handling.
4. Before relaying any identification question or plan card, resolve
   merchant business kinds as described below, then call `next` again.
5. Follow the issued history/refund questions, known payment matches,
   grouped credit/debit/account/easy-pay roster, unknown wallet purpose,
   recent opaque payments, transfers, obligations, monthly history and
   conclusion. Only questions still needed are issued. Keep payment rows
   dated and numbered; never replace them with monthly average counts.
6. A reduction plan proceeds through the overview, large purchases and
   remaining installments, future cap, subscriptions, habits, income/debt
   comparison, shopping/subscription revisit, and goal confirmation. Relay
   each issued card rather than constructing figures. Only public final
   confirmation persists the plan and goals; then render the November pin
   through the kit day-card path.

## Required relay checks before rendering

The service text and its buttons are the complete visible reply. Relay them
verbatim, alone: never append a sentence, example, amount, suggestion or another
question. This includes step four (`reduce_habits`): never propose a cut or an
example amount. Read the top-level `relay` and `memory_lookup` fields; do not
filter tool output down to `question.ask` before these checks.

For every named incoming-money sender in `memory_lookup.names`, BEFORE rendering
run agent memory search for that exact sender and read existing person facts
with `database/kit_life.sh person-show "SENDER"`. These are preconditions, even
when the issued question already contains an ask. If either source contains an
owner-quoted purpose, silently call `onboarding answer ID VALUE --said "EXACT
SOURCE OWNER WORDS"`, then `next`. Use `received` for an explicit settlement
purpose; never show that answered ask or a memory lookup notice. Ask only after
both lookups lack a usable answer; keep masked senders masked.

At the import ask, an explicit typed request to start today is
`onboarding answer file continue --said "EXACT OWNER WORDS"`. `new` is accepted
as the same compatibility value. It starts recording today and completes the
record-only lane without returning to parts or asking for a file again.

For an import password error, relay only the returned password question and
stop the turn. Do not call `next` or repeat the file-intake ask. After the owner
answers, use the existing password-stdin import path; never repeat or store the
password. A settlement opening and its first ambiguous card now arrive in one
question: relay the whole ask and its buttons in the same reply. Never stop
after the opening or ask the owner for "next". Only an all-certain opening has
auto_advance: send it once and call `next` in the same turn. Certain matches are already written; never
ask an entry confirmation or re-ask them.

The complete visible turn contains only service text. No process preface,
progress notice, memory-search explanation, added confirmation or loan
commentary may appear before or after it. Keep HTML, line breaks and button
labels exactly, including parenthetical text; never shorten deposit labels.
For balance images use capture_format.as_of from the screen or owner answer;
otherwise supply captured_on from the image's capture date, never a later day.
For loan images follow principal_subtraction_format when original principal
and its repaid amount are supplied. Submit all derivable facts and call `next`
in the same turn; never ask the owner to do the arithmetic or repeat them.

## Typed replies to an open deposit review card

For an answer to the issued card: `service/kit_life/ledger/onboarding answer ISSUED_QUESTION_ID 'EXACT OWNER WORDS' --said 'EXACT OWNER WORDS'`.
The owner-turn hook supplies this exact command for the pending
`review_deposit_*` card, including grouped deposits, during onboarding or
monthly review. An explicit reply to that card or an exact issued button
label binds strongly. Other text receives only a conditional hint when
earlier routes are silent; a pending card alone never authorizes recording.
Determine whether the message answers that card before using the hinted
command; otherwise handle the turn normally. Regimen intake,
waits, course reviews and retro routes retain precedence.
Then run `service/kit_life/ledger/onboarding next` and relay
its literal card text and buttons. A refusal keeps the current card open.

Pass purpose words such as the rehearsal-room confirmation (../i18n/ko.md "reference/purpose-order.md") unchanged: the existing answer path
records `custom`, preserving the utterance. Do not infer `received` from
the ko "right" word (../i18n/ko.md "reference/purpose-order.md"), search source, or ask the owner to tap. An exact issued button label
uses the same answer verb and resolves to that button's value. Without an
open deposit card this route does nothing; keep the normal owner turn.

## Opaque-payment answers link a merchant (ko term in ../i18n/ko.md "reference/purpose-order.md") to a module

For `reduce_methods`, follow the question's `modules`, `instructions` and
`answer_format`. Each issued row or explicitly named stream takes `module`:
any current `database/ledger_roster_modules.py` `MODULES` value, `self_transfer`,
or `unknown`. Use roster display names such as the ko dining, shopping, work and life-management names (../i18n/ko.md "reference/purpose-order.md").
Never ask the owner to choose food/cafe categories or say an option is missing.
Use the merchant term (../i18n/ko.md "reference/purpose-order.md") in Korean.

Interpret the owner's product or purpose directly. the ko restaurant/cafe terms (../i18n/ko.md "reference/purpose-order.md") maps to
`module_dining`; a Mac hub cable maps to `module_shopping`, with
`area_module: "module_work"` as the likely life-area link. Mark a guessed
primary link `inferred: true` and a guessed area `area_inferred: true`.
The roster reuses its existing (estimated marker, ko, ../i18n/ko.md "reference/purpose-order.md") marker. The second area is stored as
link evidence; the spending amount belongs to the primary module once.
Do not infer that work use means employer reimbursement or exclude the
purchase from personal spending.

Money moved to the owner's own account or wallet (for example a Toss Pay top-up (../i18n/ko.md "reference/purpose-order.md"))
is `self_transfer`, excluded from spending. Use `unknown` only when the
meaning is still unknown. Keep each answer on its issued `number`; use
`scope: "stream"` only when the owner clearly identified the whole stream.
Pass the original utterance intact with `--said`, then run `onboarding next`.
Existing budget categories are derived internally from modules.

## Merchant-kind lookup before identification or plan cards

Read the pending queue before showing those cards:

```sh
database/kit_life.sh ledger-merchant-kinds --today YYYY-MM-DD
```

Use its returned `kinds` vocabulary. Look up each pending business, check
its exact identity and branch, and record the business kind with evidence:

```sh
database/kit_life.sh ledger-merchant-kind-set "MERCHANT" restaurant --source web --evidence "https://business-source.example/branch"
database/kit_life.sh ledger-merchant-kind-set "MERCHANT" restaurant --source owner --evidence "original owner words"
```

Use `web` only for an actual lookup and retain its source URL. Use `owner`
only for an explicit owner identification or correction. Never infer a kind
from imported categories, amount, time, a similar business name, or golden
numbers. Never ship a user's merchant names as generic rules.

If a lookup cannot distinguish the business, save `unresolved` with
`--source web --evidence "query and reason it could not decide"`. Then use
its existing per-payment identification ask and unknown control. A payment
processor identifies the payment rail, not what the purchase bought.
A per-payment answer must not become a merchant-wide fact.

A `reduce_big` question that carries `merchant_lookup` is not relayed yet.
Solve before asking: the owner is asked only what only the owner can know.
For each `merchant_lookup.names[].name`, use your own knowledge of widely
known brands and services first, then search the web for the brand or
business name and check what it sells. `recurring: true` means repeated
charges on a regular cadence; when the lookup shows a subscription service,
record `subscription`, and for an AI tool also record its category through
the subscription fact in `reference/corrections.md`. Save each result with
`ledger-merchant-kind-set NAME KIND --source web --evidence URL`, or
`unresolved` with the query and reason. Then run `onboarding next` and
relay the card it returns: it re-reads the plan, so only payments nobody can
identify are listed. Rows that were looked up have left the card. If the
owner corrects one, save it with `--source owner`. The hand-off happens once
per flow.

Re-read `ledger-plan --today YYYY-MM-DD` and `onboarding next` after cache
writes and before showing the card. An already displayed plan round keeps
its frozen basis. Preserve the issued question ID and the owner's answers.

Use `reference/corrections.md` for in-conversation recurring corrections.
The service README's "Merchant business lookup before identification asks"
section is the detailed cache contract.

## Merchant display names before relaying a card

Ledger payloads carry `display_name_missing` and `display_name_resolution`.
Before sending the returned card, resolve each missing merchant from your own
understanding and batch-save its spoken name through this single kit verb:

```
database/kit_life.sh ledger-merchant-names-set --data '{"items":[{"name":"RAW RECEIPT TEXT","display_name":"spoken name","source":"agent_inferred"}]}'
```

Use the exact raw `name` from the payload as the identity. Do not edit receipt
text or build word lists in code. Read `ledger-plan` and `onboarding next`
again after saving, then relay their literal card. Named merchants reuse the
same source in subscription lists, excluded charges and later cards. Naming
does not answer the pending question or change the plan's payment basis.

When the owner corrects a name, use the same batch verb with
`source: "owner_said"` and `said: "the owner's exact words"`. Resolve the
correction to the original raw merchant identity using the issued payload or
`ledger-merchant-names`; never save the old display label as a new merchant.
Owner names override inference, including future agent writes. Ask only when
the merchant or the intended correction is ambiguous.

## Instrument purpose answers, including later chat

Before answering any card/account identity, purpose or reimbursement question,
read `LEDGER_ROOT="${PROJECT_ROOT:-$(pwd)}" database/kit_life.sh purpose-get ID`
(omit ID for the whole roster). The root identifies the calling agent's
memory directory even when its database belongs to a shared crew.
`methods-seen` and `ledger-plan` instruments carry the same `instrument_facts`;
the reduction roster question also carries them outside its display text.
Use the canonical ID, recorded kind, owner roles/purpose, linked account and
scope in those facts as the authority. Owner-set purpose/roles outrank a
profile guess; a linked account guess is not an owner confirmation.

`instrument_facts.memory_evidence` is evidence only. A brand-only name such
as Samsung card is `ambiguous_instrument`, even if the current roster has just
one Samsung card: the company card may not have a record yet. Never apply
that note to every card of the issuer, change a card's role/scope, delete its
payments or exclude spending from it. A missing record stays missing; resolve
the exact instrument before saving any correction the owner actually gives.
An exact old note also cannot override a stored owner fact.

Business use (the ko business label (../i18n/ko.md "reference/purpose-order.md")) does not mean employer reimbursement. A registered
`corporate_card` expresses an employer-reimbursed company card, separately
from `credit_card` with business purpose. `scope_default` remains the recorded
accounting scope; receipts/allocations determine actual reimbursement math.
Do not manufacture payment-level settlements from a card kind or memory.
For an explicit owner correction use the existing `purpose-set`,
`method-upd ID kind=corporate_card` or `method-scope` verbs as appropriate,
then re-read the facts. Never silently migrate memory into those fields.

Purpose labels come from one fixed kit vocabulary (`purpose-get` returns
`normalized.vocabulary`): the ko purpose vocabulary list (exact words: ../i18n/ko.md "reference/purpose-order.md"),
used as given there
Never put an owner's sentence or a new category name in `--tags`. Raw words
are internal evidence in `pay_method.purpose_memo`, never display copy.

For an issued instrument question, pass the exact utterance with `--said`.
The kit's `database/i18n/ledger_purpose_lexicon.json` maps spacing variants and
common typos to these labels. When that lexicon cannot map the answer but
its meaning is clear, choose labels only from this vocabulary and pass
`onboarding answer instrument_ID note --said "OWNER WORDS" --tags "LABEL,LABEL"`.
Keep the original utterance intact; do not replace it with your summary.
For later chat, use
`database/kit_life.sh purpose-set ID --tags "LABEL,LABEL" --memo "OWNER WORDS" --origin owner-stated`.
`--tags "" --memo "OWNER WORDS"` also runs the same deterministic mapper.

If the meaning still cannot be assigned to a label, do not invent tags or
repeat the raw sentence. Preserve the tool's guessed purpose (estimated marker, ../i18n/ko.md "reference/purpose-order.md") and relay
its one clarification question with the returned label buttons. The
`purpose_action: ask_once_with_label_buttons` response keeps the same
instrument pending. A second unmapped answer leaves the guess and advances;
do not ask again. Later chat's `normalized.needs_clarification` requests the
same single clarification using `normalized.vocabulary` and existing copy
keys. Re-read the roster after saving; relay the kit's purpose labels.

## Incoming money principles (owner confirmed 2026-11-09)

- P1: Date or amount similarity permits a question, never a link. Link only
  after an owner answer or unambiguous evidence such as an identified open share.
- P2: Lead with the recorded sender, preserving any mask. Own transfers require
  the owner's explicit name or own-account evidence; another person's receipt
  stays a settlement, gift or borrowing candidate. Storage class is not identity.
- P3: Keep unexplained money unknown and ask; never hide it in an unrelated class.
- P4: Ask one grouped question for the same people settling the same merchant
  pattern. Reuse the existing monthly answered-once memory, including its source
  allocation revisions; the next matching month needs no repeated question.
- P5: Subtract actual receipts from that payment and leave only the owner's cost.
  Show participants and each sender's amount; if shares do not divide, show the
  actual received amounts without inventing a headcount.
- P6: Read the entire stated calendar range: August–October means August 1
  through October 31, including both ends.
- P7: Resolve a linked line's "this is not it" utterance (../i18n/ko.md "reference/purpose-order.md") to its receipt and run
  `service/kit_life/ledger/onboarding allocation-undo RECEIPT_ID` in the same turn.
  This uses the allocation undo writer and rejects the same pair thereafter.
  Preserve unrelated answers; run `onboarding next` to refresh existing copy.

Visible wording remains subject to the owner's UI picks. Relay approved service
copy only; do not improvise sender summaries, undo replies or memory notices.
Interpret settlement intent (including the ko settlement word (../i18n/ko.md "reference/purpose-order.md")) as the issued `received` answer
with the owner's words in `--said`; arbitrary prose alone is not link authority.


Purchase and installment names are charge scoped. On `reduce_installments`,
put the owner's item name in `installment.name` (or `billed_terms.name`); for
later edits use `ledger-plan-answer` with `kind:"billed_terms", id:CHARGE_ID,
name:"item name", said:"exact owner words"`. Never save a purchase name as a
merchant name. For other purchases use:

```
database/kit_life.sh ledger-charge-names-set --data '{"items":[{"name":"RAW RECEIPT TEXT","ids":[123,124],"display_name":"item name","source":"owner_said","said":"exact owner words"}]}'
```

`ledger-merchant-names-set` shares names only for a resolved single business.
After the existing web lookup, record PGs as `payment_processor`, marketplace
pay as `marketplace`, and easy-pay/transfer intermediaries as `intermediary`
through `ledger-merchant-kind-set`. Unknown keys default to charge scope: a
lone observed charge can be named without affecting future charges; multiple
charges require explicit IDs through `ledger-charge-names-set`. A shop/service
name such as a delivery-app name (../i18n/ko.md "reference/purpose-order.md") still applies to all of that business's charges. When
a resolved business has a mixed purchase/installment history, a deliberate
whole-business owner correction includes `scope:"merchant"`; item names
always use charge IDs or the installment answer.

To correct an existing purchase label that leaked to a whole merchant, use
`ledger-charge-names-set` with the actual purchase's observed `ids`, the old
leaked `display_name`, `source:"owner_said"`, `said`, and
`restore_merchant_name:"plain merchant name"`. This atomically keeps the item
label on those charges and restores the merchant label everywhere else. The
repair validates the existing leaked label before writing. Re-read the plan
and pending card. CLI validation errors and these instructions are for the
agent; relay only the returned owner card, without new explanatory copy.
