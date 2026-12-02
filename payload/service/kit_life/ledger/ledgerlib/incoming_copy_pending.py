"""UI-PENDING: render review candidates only; no production caller.

Owner 2026-11-09: no new visible wording approved. Keep these functions out
of the delivered cards until the owner picks each screen. Replay imports
them to show exact real-data renders, including masks and actual amounts.
"""

def _ct(_key, _c={}):
    """Shipped owner text / recognition vocab: database/code_text.json
    (code stays ASCII; a missing file or key raises, never blank copy)."""
    if not _c:
        import json as _j, os as _o
        _d = _o.path.dirname(_o.path.abspath(__file__))
        while True:
            _p = next((_x for _x in (_o.path.join(_d, 'code_text.json'),
                                     _o.path.join(_d, 'database', 'code_text.json'))
                       if _o.path.isfile(_x)), None)
            if _p:
                break
            _n = _o.path.dirname(_d)
            if _n == _d:
                raise FileNotFoundError('code_text.json')
            _d = _n
        with open(_p, encoding='utf-8') as _f:
            _c.update(_j.load(_f))
    return _c[_key]

import datetime
import html

from . import dashboard, reduction_flow as R
from .markup import quote_lists


def matched_line(row, today):
    name = html.escape(row.get('display_name', row['name']))
    senders = ', '.join('%s %s' % (html.escape(r['name']), R._money(r['amount']))
                        for r in row['receipts'])
    people = _ct('service/kit_life/ledger/ledgerlib/incoming_copy_pending.py#01') % row['people'] if row['people'] else ''
    return _ct('service/kit_life/ledger/ledgerlib/incoming_copy_pending.py#02') % (
        dashboard.question_date(row['date'], today), name, R._money(row['amount']),
        people, senders, R._money(row['received']), R._money(row['amount'] - row['received']))


def matched_card(plan, today):
    first, last = R.text.month_bounds(plan['months'][0], plan['months'][-1])
    lines = [R.t('import_read', first=first, last=last), '', R.t('matched_title', owner=R.t('owner_slot'))]
    month = None
    for row in plan['matched_payments']:
        if row['date'][:7] != month:
            month = row['date'][:7]
            lines += ['', '<b>' + R.t('matched_month', month=int(month[5:])) + '</b>']
        lines.append(matched_line(row, today))
    return quote_lists('\n'.join(lines))


def undo_reply(snapshot):
    r = snapshot['receipt']
    return _ct('service/kit_life/ledger/ledgerlib/incoming_copy_pending.py#03') % (
        html.escape(r['name']), R._money(r['amount']))


def own_group(group, today):
    from . import deposit_groups as G, diagtext
    lines = [G.text.t('ledger.unmatched_deposit.group.own_transfer', n=len(group['items']))]
    for row in group['items']:
        lines.append('• %s %s %s → %s' % (dashboard.question_date(row['date'], today),
            html.escape(row['counterparty']), diagtext.money(row['amount']),
            html.escape(dashboard.roster_display(row.get('method') or ''))))
    return quote_lists('\n'.join(lines))


def allocation_card(snapshot):
    from . import allocation
    body = allocation.candidate_text(snapshot).replace(
        allocation.t('received', amount=allocation.won(snapshot['receipt']['amount'])),
        _ct('service/kit_life/ledger/ledgerlib/incoming_copy_pending.py#04') % allocation.won(snapshot['receipt']['amount']))
    return _ct('service/kit_life/ledger/ledgerlib/incoming_copy_pending.py#05') % (html.escape(snapshot['receipt']['name']), body)


def legacy_ending(diag, plan, today):
    rows = [r for r in plan['matched_payments'] if r['date'][:7] == diag['month']]
    return dashboard.review_screen(diag, 'ending', today=today) + ('\n\n' + quote_lists(
        R.t('matched_title', owner=R.t('owner_slot')) + '\n' +
        '\n'.join(matched_line(r, today) for r in rows)) if rows else '')


def allocation_result(snapshot):
    from . import allocation, diagtext
    date = datetime.date.fromisoformat(snapshot['allocations'][0]['date'])
    line = allocation.t('applied_single' if len(snapshot['allocations']) == 1 else 'applied',
        m=date.month, d=date.day, names=html.escape('·'.join(a['name'] for a in snapshot['allocations'])),
        amount=diagtext.money(snapshot['allocated']))
    return _ct('service/kit_life/ledger/ledgerlib/incoming_copy_pending.py#06') % (html.escape(snapshot['receipt']['name']), line)


def remembered_note(rows, today):
    payment = rows[0]['split_payment']
    received = sum(r['amount'] for r in rows)
    return quote_lists(_ct('service/kit_life/ledger/ledgerlib/incoming_copy_pending.py#07') % (
        dashboard.question_date(payment['date'], today), html.escape(payment['name']), R._money(payment['amount']),
        '\n'.join('• %s %s' % (html.escape(r['name']), R._money(r['amount'])) for r in rows),
        R._money(payment['amount'] - received)))
