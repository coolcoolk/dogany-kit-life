"""Stage 2 (card titled "tidy up past records") card frame: progress header + 3-month dashboard.

The frame is presentation only. It is composed onto the issued card text on
every read, from the current plan, so each owner answer moves the numbers and
the remaining count. The saved question body, choices and callback token retain their issued
identity. The displayed text is also kept for matching replies to that bubble. Words live in the i18n bundle (ledger.stage2.*).
"""
import copy

from . import text

SUBS = ('accounts', 'balances', 'settlement', 'deposits')


def sub_step(flow, qid):
    """The history_flow sub-step a card belongs to, or None outside stage 2."""
    qid = qid or ''
    if qid in flow.get('history_settlement_uncertain_ids', []) and qid.startswith('review_deposit_'):
        return 'settlement'
    if qid.startswith('review_deposit_'):
        return 'deposits'
    if qid.startswith('review_balance_'):
        return 'balances'
    if qid == 'review_roster' or qid.startswith(('review_bank_', 'review_funding_')):
        return 'accounts'
    return None


def progress(current):
    lines = [text.t('ledger.stage2.big.1'),
             text.t('ledger.stage2.big.current', name=text.t('ledger.stage2.big.2'))]
    here = SUBS.index(current)
    for n, key in enumerate(SUBS):
        mark = 'done' if n < here else 'now' if n == here else 'todo'
        lines.append(text.t('ledger.stage2.sub.' + mark, name=text.t('ledger.stage2.sub.' + key)))
    lines.append(text.t('ledger.stage2.big.3'))
    return text.t('ledger.stage2.title', n=2) + '\n<blockquote>' + '\n'.join(lines) + '</blockquote>'


def _man(amount):
    from .history_flow import _whole_man, _won
    return _won(0) if amount == 0 else _whole_man(amount, part=True)


def _measured_view(flow):
    """A read-only flow whose money basis is current with the owner's answers.

    Settlement and deposit answers change the completed-month actuals, but
    flow['history'] is only re-read at stage boundaries. Read the summary
    afresh so the dashboard moves with each answer; never write it back.
    """
    view = dict(flow)
    view.pop('budget_actuals', None)
    view['plan'] = dict(flow['plan'])
    view['plan'].pop('budget_actuals', None)
    if flow.get('history'):
        from . import history_flow
        try:
            money = history_flow._history(flow).get('money_flow')
        except Exception:
            money = None
        if money:
            view['history'] = dict(flow['history'], money_flow=money)
    return view


def averages(flow):
    """Monthly averages for the dashboard: budget_flow.measured, same definitions.

    The budget screens put loan repayment and saving on the fixed side; the
    dashboard shows saving (and investment) on its own line instead, so
    spending + saving/transfers is exactly the measured monthly outflow.
    """
    from . import budget_flow as B
    plan = flow['plan']
    view = _measured_view(flow)
    before, income = B.measured(view)
    basis = B.actuals(view)
    saving = basis['saving'] if basis and basis.get('fixed_components') else plan.get('saving', 0)
    # With a measured basis, investment is inside the total and so inside the
    # living remainder; without one the plan total never contained it.
    investment = (basis.get('investment') or 0) if basis else (plan.get('investment') or 0)
    living = before['living'] - (investment if basis else 0)
    months = max(1, len(plan.get('months') or [None]))
    pending = plan.get('deposits', [])
    fixed = before['fixed'] - saving
    sub, big = before['subscriptions'], before['big']
    return dict(income=income, fixed=fixed, subscription=sub, living=living, big=big,
                spend=fixed + sub + living + big, saving=saving + investment,
                unknown=sum(r['amount'] for r in pending) / months, count=len(pending))


def dashboard(flow):
    plan = flow.get('plan')
    if not plan or not plan.get('months'):
        return ''
    a = averages(flow)
    first, last = plan['months'][0], plan['months'][-1]
    period = text.t('ledger.stage2.dash.period', first=int(first[5:]), last=int(last[5:]))
    lines = [text.t('ledger.stage2.dash.income', amount=_man(a['income'])),
             text.t('ledger.stage2.dash.spend', amount=_man(a['spend']))]
    lines += [text.t('ledger.stage2.dash.' + key, amount=_man(a[key]))
              for key in ('fixed', 'subscription', 'living', 'big')]
    lines += [text.t('ledger.stage2.dash.saving', amount=_man(a['saving'])),
              text.t('ledger.stage2.dash.unknown', amount=_man(a['unknown']), count=a['count'])]
    return (text.t('ledger.stage2.dash.title', n=len(plan['months']), period=period)
            + '\n<blockquote>' + '\n'.join(lines) + '</blockquote>')


def decorate(flow, out, st=None):
    """Compose the visible frame while retaining the issued body and callback."""
    from . import onboarding as O
    q = (out or {}).get('question')
    if not q or not q.get('card') or not q.get('id'):
        return out
    current = sub_step(flow, q['id'])
    if current is None or flow.get('controller') != 'history_v1':
        return out
    if not flow.get('plan'):
        from . import reduction_flow
        reduction_flow._read(flow)
    card = copy.deepcopy(O.review_card(copy.deepcopy(q)))
    body = card['text']
    opening = q.get('settlement_opening')
    head = ''
    if opening and body.startswith(opening + '\n\n'):
        head, body = opening + '\n\n', body[len(opening) + 2:]
    now = ''
    if current == 'settlement':
        # Use the approved plain sentence once, between progress and dashboard.
        title, sep, rest = body.partition('\n')
        intro = text.t('ledger.settle.intro')
        if sep and rest.startswith(intro + '\n\n'):
            now = intro + '\n\n'
            body = title + '\n\n' + rest[len(intro) + 2:]
    dash = dashboard(flow)
    card['text'] = head + progress(current) + '\n\n' + now + (dash + '\n\n' if dash else '') + body
    out = dict(out)
    # Relays also read `ask`. Hand off one complete visible text through both
    # supported fields, keeping the saved body/callback identity untouched.
    out['question'] = dict(q, ask=card['text'], card=card)
    if st is not None:
        # Remember the literal displayed bubble for free-text reply matching.
        # The saved ask still identifies the original callback and body.
        flow['questions'][q['id']]['card'] = card
        st['flow'] = flow
        O.save_state(st)
    return out
