"""Monthly subscriptions whose expected charge did not arrive: ONE card, once.

The kit's `subscription_charge_states` marks a service `cancelled_likely` or
`payment_failed` with budget_change hold. This module asks about those held
services on one plain card (owner pick 2026-11-17 "ask them all together on one card"):

  card(today)        the card text + the numbered order, once per service and
                     billing cycle (state files/ledger/missed-charge.json)
  answer(said, ...)  numbers -> that service is cancelled (the existing
                     `ledger-plan-answer` subscription cancel, budget follows);
                     the keep button / any unlisted number -> kept, not asked
                     again until the next billing cycle

A later successful charge turns the state to paid: the service no longer
appears on any new card, silently.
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
import json
import os
import re
import shlex

from . import kit, paths, text

STATE = 'missed-charge.json'
HELD = ('cancelled_likely', 'payment_failed')
KEEP_WORDS = (_ct('service/kit_life/ledger/ledgerlib/missed_charge.py#01'), 'keep', 'all', _ct('service/kit_life/ledger/ledgerlib/missed_charge.py#02'), 'none', _ct('service/kit_life/ledger/ledgerlib/missed_charge.py#03'))


def _path():
    return paths.state_dir() / STATE


def _load():
    try:
        d = json.loads(_path().read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(d):
    p = _path()
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    tmp.replace(p)


def held(today):
    plan = kit.run('ledger-plan', '--today', today.isoformat())
    rows = [s for s in plan.get('subscription_charge_states', [])
            if s['state'] in HELD and s.get('budget_change') == 'hold']
    return sorted(rows, key=lambda s: (s['day'], s['key']))


def _cycle(today):
    return today.isoformat()[:7]


def _fresh_state(today):
    """The stored state for this cycle; a card already shown keeps its numbering."""
    st = _load()
    if st.get('cycle') != _cycle(today):
        st = {'cycle': _cycle(today), 'handled': [], 'order': []}
    return st


def card(today, mark=True, remember=False):
    """-> (text, order); text '' = nothing to ask. remember: keep the numbering for
    the answer without marking the services handled (a preview, a walk card)."""
    rows = held(today)
    st = _fresh_state(today)
    todo = [r for r in rows if r['key'] not in st['handled']]
    if not todo:
        if mark:
            _save(st)
        return '', []
    lines = [text.t('ledger.missed.title')]
    for n, r in enumerate(todo, 1):
        reason = text.t('ledger.missed.reason.' + ('reversal' if r['reason'] == 'reversal' else 'no_charge'), day=r['day'])
        lines.append(text.t('ledger.missed.row', n=n, name=r['display_name'],
                            amount=text.money(r['last_charge']['amount']), reason=reason))
    lines.append(text.t('ledger.missed.tail'))
    lines.append('[[OPTIONS: %s]]' % text.t('ledger.missed.keep'))
    order = [r['key'] for r in todo]
    if mark:
        st['order'] = order
        st['handled'] = sorted(set(st['handled']) | set(order))
        st['names'] = dict(st.get('names', {}), **{r['key']: r['display_name'] for r in todo})
        _save(st)
    elif remember:
        st['order'] = order
        st['names'] = dict(st.get('names', {}), **{r['key']: r['display_name'] for r in todo})
        _save(st)
    return '\n'.join(lines), order


def md(line):
    """The retro cards draw bold as **x**; a literal <b> tag is never shown there."""
    return re.sub(r'<b>(.*?)</b>', r'**\1**', line)


def walk_item(today, mark=False, rendered=None):
    """The whole card as ONE retro-walk module item (the daily retro's line mode keeps one
    line per provider row, so a multi-line card must travel as an item): the list line is
    the title, the walk card is every row + tail, the keep button is the existing label.
    None when nothing is held. rendered: the (text, order) the caller already got from card() --
    asking twice would find the services handled. mark: showing it in the walk counts as shown
    (once per cycle); the numbering stays stored, so a typed number is still answerable."""
    out, order = rendered or card(today, mark=mark, remember=True)
    if not out:
        return None
    lines = [ln for ln in out.splitlines() if not ln.startswith('[[OPTIONS:')]
    keep = text.t('ledger.missed.keep')
    return dict(kind='module', id='ledger:missed-charge:' + _cycle(today) + ':' + ','.join(order),
                text=md(lines[0]), card='\n'.join(md(ln) for ln in lines),
                ask=dict(base=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         choices=[dict(label=keep, cmd='missed-charge answer ' + shlex.quote(keep) + ' --today ' + today.isoformat())],
                         # a typed number / "1,2" while this card is open: same answer path
                         typed=dict(cmd='missed-charge answer {said} --today ' + today.isoformat())))


def parse(said, count):
    said = (said or '').strip()
    if said in KEEP_WORDS or said == text.t('ledger.missed.keep'):
        return []
    nums = [int(x) for x in re.findall(r'\d+', said)]
    if not nums or any(not 1 <= n <= count for n in nums):
        raise ValueError('answer with the card numbers or the keep button')
    return sorted(set(nums))


def answer(said, today):
    """Silent for the owner: the card was the only approved wording; the
    result dict is for the caller."""
    st = _load()
    order = st.get('order') or []
    if st.get('cycle') != _cycle(today) or not order:
        raise ValueError('no missed-charge card is open')
    picks = parse(said, len(order))
    names = []
    for n in picks:
        key = order[n - 1]
        kit.run('ledger-plan-answer', '--today', today.isoformat(), '--data', json.dumps(
            dict(kind='subscription', key=key, cancelled=True, said=said), ensure_ascii=False))
        names.append(st.get('names', {}).get(key, key))
    st['order'] = []
    st['handled'] = sorted(set(st.get('handled', [])) | set(order))
    _save(st)
    return dict(cancelled=names, kept=len(order) - len(picks))
