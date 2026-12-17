"""The goal section on the spend overview; drafts live only in the flow."""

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

import copy
import html
import json
import re

from . import kit, text
from .markup import quote_items

PREFIX = 'ledger.onboarding.goal_spend.'


def t(key, **kw):
    return text.t(PREFIX + key, **kw)


def groups(flow):
    if 'goal_spend_draft' not in flow:
        flow['goal_spend_draft'] = copy.deepcopy(flow['plan'].get('goal_spend', []))
    return flow['goal_spend_draft']


def refresh_window(flow):
    """Rebuild stale candidates while retaining the owner's in-window removals."""
    removed = {r['id'] for g in flow.get('goal_spend_draft', []) for r in g['rows']
               if r.get('removed') and r.get('id') is not None}
    fresh = copy.deepcopy(flow['plan'].get('goal_spend', []))
    for group in fresh:
        for row in group['rows']:
            if row['id'] in removed:
                row['removed'] = True
    flow['goal_spend_draft'] = fresh


def render(flow):
    from .history_flow import _won
    draft = groups(flow)
    lines = [t('title'), t('explanation')]
    if not any(not r.get('removed') for g in draft for r in g['rows']):
        return '\n'.join(lines + [t('empty')])
    blocks = []
    for group in draft:
        rows = [r for r in group['rows'] if not r.get('removed')]
        if group.get('domain') == 'health':
            block = ['<b>' + html.escape(t('fitness_heading')) + '</b>',
                     html.escape(' · '.join(group['goal_names']))]
        else:
            block = ['<b>' + html.escape(group['title']) + '</b>']
        for row in rows:
            block.append(t('row', date='%d/%d' % (int(row['date'][5:7]), int(row['date'][8:])),
                           name=html.escape(row['name']), amount=_won(row['amount'])) +
                         (' · ' + t('tag.' + row['tag']) if row.get('tag') else ''))
        if rows:
            total = sum(r['amount'] for r in rows)
            n = max(1, flow['plan']['n'])
            period = t('three_months') if n == 3 else t('months', n=n)
            block.append(t('total', period=period, total=_won(total), average=_won(round(total/n))))
        else:
            block.append(t('empty'))
        blocks.append('\n'.join(block))
    lines.append(quote_items(blocks))
    lines.append(t('fitness_closing' if len(draft) == 1 and draft[0].get('domain') == 'health' else 'closing'))
    if flow.get('goal_spend_editing'):
        lines.append(t('which_row'))
    return '\n'.join(lines)


def choices(flow):
    if any(g['rows'] for g in groups(flow)):
        return [dict(label=t('yes'), value='goal_spend:yes'),
                dict(label=t('change'), value='goal_spend:change')]
    return []


def answer(flow, value, said):
    """Handle goal actions; confirmation completes the overview."""
    value = {t('yes'): 'goal_spend:yes', t('change'): 'goal_spend:change',
             '1. '+t('yes'): 'goal_spend:yes', '2. '+t('change'): 'goal_spend:change'}.get(value.strip(), value)
    if value == 'goal_spend:change':
        flow.pop('goal_spend_confirmed', None)
        flow['goal_spend_editing'] = True
    elif value == 'goal_spend:yes':
        kit.run('ledger-plan-answer', '--today', flow['today'], '--data', json.dumps(dict(
            kind='goal_spend_confirm', months=flow['plan']['months'], groups=groups(flow),
            said=said or t('yes')), ensure_ascii=False))
        flow.pop('goal_spend_editing', None)
        flow['goal_spend_confirmed'] = True
    elif (flow.get('goal_spend_editing') or value.lstrip().startswith('{')) and value != 'next':
        issued = [r for g in groups(flow) for r in g['rows']]
        rows = [r for r in issued if not r.get('removed')]
        if value.lstrip().startswith('{'):
            data = json.loads(value)
            ids = data.get('ids', [data['id']] if 'id' in data else [])
            if (not isinstance(ids, list) or not ids or any(type(i) is not int for i in ids)
                    or len(set(ids)) != len(ids) or set(ids) - {r['id'] for r in issued}):
                raise ValueError(t('which_row'))
            selected = [r for r in issued if r['id'] in ids]
        else:
            key = re.sub(r'\s+', '', value).casefold()
            selected = rows
            constrained = False
            # Every supplied constraint must hold together, even when all
            # receipts from the same merchant have the same amount.
            names = [r for r in rows if re.sub(r'\s+', '', r['name']).casefold() in key]
            if names:
                selected = names
                constrained = True
            dates = re.findall(r'(?<!\d)(?:(\d{4})-)?(\d{1,2})[/-](\d{1,2})(?!\d)', value)
            if dates:
                selected = [r for r in selected if any(
                    (not y or int(y) == int(r['date'][:4])) and
                    (int(m), int(d)) == (int(r['date'][5:7]), int(r['date'][8:])) for y,m,d in dates)]
                constrained = True
            amount_text = re.sub(r'(?<!\d)(?:\d{4}-)?\d{1,2}[/-]\d{1,2}(?!\d)', '', value)
            amounts = re.findall(_ct('service/kit_life/ledger/ledgerlib/goal_spend.py#01'), amount_text, re.I)
            if amounts:
                selected = [r for r in selected if r['amount'] in {int(a.replace(',', '')) for a in amounts}]
                constrained = True
            if not names:
                # A supplied but unrecognized merchant must not silently
                # degrade into a date-only or amount-only selection.
                remainder = re.sub(_ct('service/kit_life/ledger/ledgerlib/goal_spend.py#02'), '', amount_text, flags=re.I)
                remainder = re.sub(_ct('service/kit_life/ledger/ledgerlib/goal_spend.py#03'), '', remainder, flags=re.I)
                if re.search(_ct('service/kit_life/ledger/ledgerlib/goal_spend.py#04'), remainder, re.I):
                    raise ValueError(t('which_row'))
            if not constrained or len(selected) != 1:
                raise ValueError(t('which_row'))
        for row in selected:
            row['removed'] = True
        flow.pop('goal_spend_confirmed', None)
        flow.pop('goal_spend_editing', None)
    else:
        return False
    flow['questions'].pop('reduce_overview', None)
    return True
