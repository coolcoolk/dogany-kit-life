"""Owner-approved monthly budget interview, with explicit owner amounts only."""
import calendar
import copy
import datetime
import html
import json
import re

from . import text
from . import history_flow as F

STEPS = ('reduce_fixed', 'reduce_subscriptions', 'reduce_habits',
         'reduce_cap', 'reduce_goal', 'reduce_apply')
# Retain the old question ID solely for already posted cards.
SCREENS = set(STEPS) - {'reduce_habits'} | {'reduce_revisit', 'reduce_big_review'}
GROUPS = ('ai', 'shopping', 'media', 'other')


def t(key, **kw):
    return text.t('ledger.onboarding.budget.' + key, **kw)


def money(amount):
    from . import reduction_flow as R
    return R._budget_money(amount)


def row_money(amount):
    """Row amounts: plain won under 10,000, otherwise the man format (one rule for every subscription row)."""
    return F._won(0 if amount == 0 else amount) if amount < 10000 else money(amount)


def lower_ack(subs, lower, plan_name, total):
    """Owner-confirmed acknowledgment of lowered plans, then the new total."""
    lines = []
    for n in sorted(lower):
        sub = subs[n-1]
        name = html.escape(sub.get('display_name') or sub['name'])
        plan = html.escape(plan_name.get(n) or t('lower_plan_default'))
        lines.append(t('lower_ack', name=text.josa(name, 'eun'), plan=text.josa(plan, 'ro'),
                       before=money(sub['monthly']), after=money(lower[n])))
    lines.append(text.t('ledger.onboarding.reduce.subscriptions_set', amount=money(total)))
    return '\n'.join(lines)


def compact_money(amount, unit=True):
    from money_format import dining_man
    if amount == 0 or text.lang() != 'ko':
        return F._won(0 if amount == 0 else amount)
    number = dining_man(amount)
    return t('short_money', amount=number) if unit else number


def quote(rows):
    return '<blockquote>' + '\n'.join(rows) + '</blockquote>'


def card(qid, lines, choices=(), **kw):
    from . import onboarding as O
    return O._interactive(O._q(qid, '\n'.join(lines),
        [dict(label=t(label), value=value) for label, value in choices],
        budget_flow_version=3,
        relay='Send the service text and buttons verbatim, alone. Do not add any sentence, example, amount, advice or question.', **kw))


def monthly(flow, targets=None):
    """Monthly decision arithmetic excludes current-month floors (step seven)."""
    from . import reduction_flow as R
    snapshot = copy.deepcopy(flow)
    snapshot['plan'].pop('month_progress', None)
    snapshot['plan'].pop('current_estimate', None)
    snapshot['plan'].pop('current_subscriptions', None)
    return R._projection(snapshot, targets)


def installments(plan):
    from ledger_plan import installment_load
    return installment_load(plan)


def ending_installments(plan):
    """Only confirmed last payments this month change the side-by-side copy."""
    ending = dict(plan, **{key: [it for it in plan.get(key, [])
                               if it.get('end') == plan['today'][:7]]
                          for key in ('installments', 'installment_tracking')})
    return installments(ending)


def after_installments(flow, amount, shortage=False):
    released = ending_installments(flow['plan'])
    if not released:
        return None
    from ledger_obligation import _next
    return t('shortage_ending' if shortage else 'fixed_total_ending',
             current=money(amount), month=int(_next(flow['plan']['today'][:7])[5:]),
             later=money(max(0, amount - released)))


def normalize_plan(flow):
    """Carry step one's actual total into the saved category budgets too.

    Keep the six measured habit amounts, shopping and subscriptions intact.
    Reconcile fixed obligations first, then the unclassified living remainder.
    Otherwise step seven would revive a larger living budget than step six.
    Sparse histories may have a smaller cash total than known obligations.
    Retain classified amounts in that case and use their conservative total.
    """
    basis = flow.get('budget_actuals')
    if not basis:
        return
    p = flow['plan']; groups = p['groups']
    p['income'] = round(basis['income'])
    p['loan'], p['saving'] = basis['loan'], basis['saving']
    components = basis.get('fixed_components', [])
    if components:
        groups['fixed'] = sum(r['monthly'] for r in components if r['kind'] != 'subscription')
    total = p['income'] + round(basis['out'] - basis['income']) - p['loan'] - p['saving']
    delta = total - sum(groups.values())
    from ledger_plan import LEVERS
    remainder = [key for key in ('unknown', 'other', *groups)
                 if key in groups and key not in (*LEVERS, 'fixed', 'subscriptions', 'big')]
    remainder = list(dict.fromkeys(remainder))
    if delta >= 0:
        if remainder:
            groups[remainder[0]] += delta
    else:
        for key in remainder:
            taken = min(max(0, groups[key]), -delta)
            groups[key] -= taken
            delta += taken
            if not delta:
                break
        # Classified owner facts are a lower bound, even when a sparse cash
        # history cannot account for them. Do not invent negative living costs
        # or discard an obligation just to force the two sources to agree.
    p['spend'] = sum(groups.values())
    p['gap'] = p['income'] - p['spend'] - p['loan']
    classified_out = p['spend'] + p['loan'] + p['saving']
    if classified_out > p['income'] + round(basis['out'] - basis['income']):
        basis['classified_out'] = classified_out
    else:
        basis.pop('classified_out', None)
    p['budget_actuals'] = actuals(flow)


def actuals(flow):
    """Render the retained classified floor without rewriting measured history."""
    basis = copy.deepcopy(flow.get('budget_actuals') or flow.get('history', {}).get('money_flow', {}))
    total = basis.get('classified_out', basis.get('out', 0))
    if total > round(basis.get('income', 0)) + round(basis.get('out', 0) - basis.get('income', 0)):
        basis['variable'] = basis.get('variable', 0) + total - basis['out']
        basis['out'] = total
    return basis


def measured(flow):
    """The completed-month partition every budget screen starts from.

    Installments are obligations, not discretionary big shopping.  Keep them
    in the fixed side exactly once and remove the same load from the measured
    big-shopping bucket.  Returns (before, income); before['fixed'] carries
    loan repayment and saving, as on the budget screens.
    """
    p = flow['plan']; g = p['groups']
    debt = p['loan']; saving = p.get('saving', 0); installment = installments(p)
    before = dict(fixed=g.get('fixed', 0) + installment + debt + saving,
                  subscriptions=g['subscriptions'], big=max(0, g['big'] - installment),
                  living=p['spend'] - g.get('fixed', 0) - g['big'] - g['subscriptions'])
    basis = actuals(flow)
    income = p['income']
    if basis:
        # Step one explains completed-month actuals, not a second forecast.
        # Keep that total (or its classified floor); categories partition it.
        # Only owner
        # edits change it, measured against an untouched plan projection.
        income = round(basis['income'])
        components = basis.get('fixed_components', [])
        if components:
            before['fixed'] = (sum(r['monthly'] for r in components if r['kind'] != 'subscription') +
                               installment +
                               basis['loan'] + basis['saving'])
        total = income + round(basis['out'] - basis['income'])
        before['living'] = total - sum(before[k] for k in ('fixed', 'subscriptions', 'big'))
    return before, income


def amounts(flow):
    """Return the one arithmetic basis used by every budget screen and goal."""
    projected = monthly(flow)
    before, income = measured(flow)
    baseline = monthly(flow, {})
    after = dict(fixed=before['fixed'],
                 subscriptions=before['subscriptions'] + projected['subscriptions'] - baseline['subscriptions'],
                 big=before['big'] + projected['big'] - baseline['big'],
                 living=before['living'] + projected['living'] - baseline['living'])
    return dict(before=before, after=after, income=income,
                shortage_before=max(0, sum(before.values()) - income),
                shortage_after=max(0, sum(after.values()) - income))


def services(flow):
    # The baseline is the measured plan, never archived owner budgets or the
    # open-month roster's extrapolated amounts.
    # A charge whose cycle is unknown (no recurrence evidence, no yearly fact)
    # is not a monthly service: spreading it over the window invents a
    # monthly amount. Yearly services keep their monthly share.
    answered = flow.get('subscription_drop_amounts', {})
    return [dict(s, monthly=answered[s['key']], orig_monthly=s['monthly']) if s['key'] in answered else s
            for s in flow['plan'].get('subscriptions', [])
            if s.get('recurrence_confirmed', True) or s.get('cycle') == 'yearly']


def _stream_ids(sub):
    ids = list(sub.get('fixed_ids') or [])
    if not ids and sub.get('last', {}).get('stream_id'):
        ids = [sub['last']['stream_id']]
    if not ids and str(sub.get('key', '')).startswith('stream:'):
        ids = [int(sub['key'][7:])]
    return ids


def drop_items(flow):
    """Services on the subscription card whose charge this month fell below the previous amount.
    Asked one at a time, before the card; a lower plan the owner already stated is not asked."""
    if flow.get('subscription_drop_done'):
        return []
    if 'subscription_drops' not in flow:
        from . import reduction_flow as R
        month = flow['today'][:7]
        owner = {}
        for sub in services(flow):
            for sid in _stream_ids(sub):
                owner[sid] = sub
        found = R.kit.run('ledger-split', 'sub-drop-pending', '--data', json.dumps(
            dict(month=month, stream_ids=sorted(owner)), ensure_ascii=False)) if owner else []
        changes = flow.get('targets', {}).get('subscription_plan_changes', {})
        rows = []
        for d in found or []:
            sub = owner[d['stream_id']]
            change = changes.get(sub['key'])
            if change and change.get('kind') == 'lower_plan' and change.get('amount') == d['now']:
                continue
            rows.append(dict(d, key=sub['key'], name=sub.get('display_name') or sub['name']))
        flow['subscription_drops'] = rows
    return list(flow['subscription_drops'])


def purpose(sub, flow):
    from ledger_plan import is_ai_subscription
    override = flow.get('subscription_purposes', {}).get(sub['key'])
    if override:
        return override
    if is_ai_subscription(sub):
        return 'ai'
    name = sub['name'].casefold()
    for group in ('ai', 'shopping', 'media'):
        if re.search(t('merchant_' + group), name, re.I):
            return group
    return 'other'


def find_items(flow):
    """Single charges the price lookup could not settle; asked once, before the groups."""
    if flow.get('subscription_find_done'):
        return []
    return list(flow['plan'].get('cycle_find', []))


def subscription_groups(flow):
    grouped = {}
    for sub in services(flow):
        grouped.setdefault(purpose(sub, flow), []).append(sub)
    return [(key, grouped[key]) for key in GROUPS if key in grouped]


def shopping_months(flow):
    from . import reduction_flow as R
    p = flow['plan']
    excluded = {r['id'] for r in R._installment_items(p)} if 'shopping' not in p else set()
    excluded.update(sid for it in p.get('installments', [])
                    for sid in it.get('observed_ids', [it.get('spend_id')]))
    excluded.update(sid for it in p.get('installment_tracking', []) for sid in it['ids'])
    # Older saved plans have no shopping list. Include their small clothes
    # classifications too; necessity answers never determine the budget basis.
    source = p.get('shopping')
    if source is None:
        source = list(p.get('big', []))
        source += [r for r in p.get('classifications', []) if r['bucket'] == 'clothes']
    classified = {r['id']: r['bucket'] for r in p.get('classifications', [])}
    rows = {r['id']: r for r in source if r['id'] not in excluded
            and r['date'][:7] in p['months']
            and classified.get(r['id']) != 'coupang'
            and not r.get('recorded_installment')}
    rows = list(rows.values())
    return [(month, sorted([r for r in rows if r['date'][:7] == month], key=lambda r:(r['date'], r['id'])))
            for month in p['months']]


def shopping_average(flow):
    months = shopping_months(flow)
    return round(sum(r['amount'] for _, rows in months for r in rows) / len(months)) if months else 0


def shopping_installments(flow):
    """Only charges in this month, with dates derived from the retained terms."""
    from ledger_installment import at
    from . import reduction_flow as R
    p = flow['plan']; month = flow['today'][:7]
    rows = [at(it, month) for it in p.get('installments', [])]
    rows = [dict(it, amount=it['this_month']) for it in rows if it['this_month'] > 0]
    linked = {sid for it in rows for sid in it.get('observed_ids', [it.get('spend_id')])}
    rows += [it for it in p.get('installment_tracking', [])
             if it['active'] and (not it.get('end') or month <= it['end'])
             and not linked.intersection(it['ids'])]
    rendered = []
    for it in sorted(rows, key=lambda r: (r.get('end') or '9999-12', r['name'])):
        day = it.get('charge_day') or (int(it['last'][8:10]) if it.get('last') else None)
        date = t('cap_charge_date', month=int(month[5:]),
                 day=min(day, calendar.monthrange(int(month[:4]), int(month[5:]))[1])) if day else None
        end = it.get('end')
        if end == month:
            term = t('cap_installment_last')
        elif end:
            count = (int(end[:4])-int(month[:4]))*12 + int(end[5:])-int(month[5:]) + 1
            term = t('cap_installment_remaining', n=count)
        else:
            term = None
        # Owner 2026-11-20 14:15 pick 1: a known date and term read "11/18 last";
        # an unknown part is said short and split off with the dot separator.
        if date and term:
            when = t('cap_installment_when', date=date, term=term)
        else:
            when = t('cap_installment_unknown_join').join(
                [date or t('cap_charge_date_unknown'), term or t('cap_installment_unknown')])
        rendered.append(t('cap_installment_row', name=html.escape(R._cap_installment_name(it)),
                          amount=money(it['amount']), when=when))
    return rendered


def advance(flow, qid):
    flow['questions'].pop(qid, None)
    if qid == 'reduce_big_review' and flow.get('budget_return') == 'reduce_cap':
        flow['revisit'] = 'reduce_cap'
    elif flow.get('budget_return') == qid:
        flow.pop('budget_return')
        flow['revisit'] = 'reduce_goal'
        flow['questions'].pop('reduce_goal', None)
    elif flow.get('revisit') == qid:
        flow.pop('revisit')


def next_step(flow):
    answers = flow['answers']
    if flow.get('revisit'):
        return flow['revisit']
    for qid in STEPS:
        if qid in answers:
            continue
        if qid == 'reduce_subscriptions' and not subscription_groups(flow) and not find_items(flow):
            flow.setdefault('targets', {})['subscriptions'] = flow['plan']['groups']['subscriptions']
            answers[qid] = dict(value='keep')
            continue
        return qid
    return None


def fixed_rows(flow):
    p = flow['plan']; g = p['groups']
    components = (flow.get('history', {}).get('money_flow') or {}).get('fixed_components', [])
    fixed = [dict(name=r.get('display_name') or r['name'], amount=r['monthly'])
             for r in components if r['kind'] != 'subscription' and r['monthly'] > 0]
    if not components:
        # Itemize the same measured fixed bucket as the summary. Periodic
        # contracts contribute their monthly share, other rows their average.
        fixed = []
        periodic_ids = set()
        for cost in p.get('periodic_costs', []):
            if cost['bucket'] == 'fixed':
                row = cost['rows'][-1]
                fixed.append(dict(name=row.get('display_name') or row['name'], amount=cost['monthly']))
                periodic_ids.update(r['id'] for r in cost['rows'])
        from ledger_profile import merchant_key
        grouped = {}
        for row in p.get('classifications', []):
            if row['bucket'] == 'fixed' and row['id'] not in periodic_ids:
                name = row.get('display_name') or row['name']
                grouped.setdefault(merchant_key(name), []).append(row)
        for rows in grouped.values():
            latest = max(rows, key=lambda r: (r.get('date', ''), r['id']))
            name = latest.get('display_name') or latest['name']
            amount = round(sum(r['amount'] for r in rows)/3)
            if amount:
                fixed.append(dict(name=name, amount=amount))
    its = [dict(name=it.get('display_name') or it['name'], amount=it['this_month'], end=it['end'], day=it.get('charge_day'))
           for it in p.get('installments', []) if it['this_month']]
    its += [dict(name=it.get('display_name') or it['name'], amount=it['amount'], end=it.get('end'),
                 day=int(it['last'][8:]) if it.get('last') else None)
            for it in p.get('installment_tracking', []) if it['active']]
    debts = [dict(name=r.get('display_name') or r['name'], amount=r.get('monthly', r.get('monthly_payment', 0)))
             for r in p.get('loans', [])]
    loan = (flow.get('budget_actuals') or flow.get('history', {}).get('money_flow') or {}).get('loan', p['loan'])
    if sum(r['amount'] for r in debts) != loan:
        debts = [dict(name=t('loan_count', n=len(p.get('loans', []))) if p.get('loans') else t('loan'), amount=loan)]
    fixed = [r for r in fixed if r['amount'] > 0 and F._man(r['amount']) != F._man(0)]
    return [('fixed', fixed), ('installment', its), ('loan', debts),
            ('saving', [dict(name=t('saving'), amount=p['saving'])] if p.get('saving') else [])]


def installment_end(row):
    if not row.get('end'):
        return ''
    year, month = map(int, row['end'][:7].split('-'))
    last = calendar.monthrange(year, month)[1]
    return t('installment_end', month=month, day=min(row.get('day') or last, last))


def yearly_rows(flow):
    """Active yearly payments, ordered by their next anniversary."""
    from ledger_plan import _yearly_renewal
    p = flow['plan']
    targets = flow.get('targets', {}).get('subscription_targets', {})
    items = []
    for sub in p.get('subscriptions', []):
        if sub.get('cycle') != 'yearly' or sub.get('cancelled') or targets.get(sub['key']) == 0:
            continue
        anchor = sub.get('anchor_date') or sub.get('last', {}).get('date')
        if anchor:
            items.append((anchor, sub, sub['yearly_amount']))
    for cost in p.get('periodic_costs', []):
        if cost['bucket'] == 'fixed' and cost['cycle'] == 'yearly':
            row = max(cost['rows'], key=lambda r: (r['date'], r['id']))
            items.append((row['date'], row, cost['amount']))
    dated = [(_yearly_renewal(anchor, flow['today']), row, amount) for anchor, row, amount in items]
    return [t('yearly_row', name=html.escape(row.get('display_name') or row['name']),
              amount=money(amount), year=int(due[:4]), month=int(due[5:7]))
            for due, row, amount in sorted(dated, key=lambda item: item[0])]


def screen(flow, qid):
    p = flow['plan']; g = p['groups']
    if qid == 'reduce_fixed':
        lines = [t('fixed_title')]
        from . import reduction_flow as R
        for key, rows in fixed_rows(flow):
            if not rows:
                continue
            if key == 'installment':
                rendered = [t('installment_last', name=html.escape(R._cap_installment_name(r)),
                    amount=money(r['amount']), month=int(r['end'][5:7]),
                    day=min(r['day'], calendar.monthrange(*map(int, r['end'].split('-')))[1]))
                    if r.get('end') == p['today'][:7] and r.get('day') else
                    R.t('cap_active_row' if r.get('day') else 'cap_active_row_no_day',
                    name=html.escape(R._cap_installment_name(r)), amount=money(r['amount']), day=r.get('day'),
                    end=R.t('cap_last_month', month=R._cap_month(flow, r['end']))
                        if r.get('end') else R.t('cap_end_unknown')) for r in rows]
            else:
                rendered = [t('fixed_row', name=html.escape(r['name']), amount=money(r['amount']),
                              end=installment_end(r)) for r in rows]
            if key == 'fixed':
                for cost in p.get('periodic_costs', []):
                    if cost['bucket'] == 'fixed':
                        row = max(cost['rows'], key=lambda r: (r['date'], r['id']))
                        rendered.append(R.t('bill_next', name=html.escape(row.get('display_name') or row['name']),
                                            dates=cost['next_date']))
            lines += [t('group_heading', name=t(key)), quote(rendered)]
        fixed = amounts(flow)['before']['fixed']
        lines.append(after_installments(flow, fixed) or t('fixed_total', amount=money(fixed)))
        return card(qid, lines, [('correct', 'keep'), ('correction', 'custom')], free=True,
                    answer_format={'facts': [{'kind': 'item', 'id': 1, 'bucket': 'fixed'}]})
    if qid == 'reduce_subscriptions' and drop_items(flow):
        from . import settlement as S
        d = drop_items(flow)[0]
        c = S.sub_drop_card(d)
        from . import onboarding as O
        return O._interactive(O._q(qid, c['text'], [dict(label=b[0]['text'], value=b[0]['data']['answer']) for b in c['buttons']],
            budget_flow_version=3, drop=copy.deepcopy(d),
            relay='Send the service text and buttons verbatim, alone. Do not add any sentence, example, amount, advice or question.'))
    if qid == 'reduce_subscriptions' and find_items(flow):
        rows = find_items(flow)
        return card(qid, [t('find_title'), t('find_intro'), quote([
                t('find_row', n=n, name=html.escape(r.get('display_name') or r['name']),
                  amount=row_money(r['amount']), month=int(r['date'][5:7])) for n, r in enumerate(rows, 1)]),
                t('find_ask')], [('find_none', 'none')], free=True, items=copy.deepcopy(rows), find=True)
    if qid == 'reduce_subscriptions':
        groups = subscription_groups(flow)
        index = min(flow.get('subscription_group_index', 0), len(groups)-1)
        group, subs = groups[index]
        rows = []
        for n, s in enumerate(subs, 1):
            annual = t('annual', amount=row_money(s['yearly_amount'])) if s.get('yearly_amount') else ''
            rows.append(t('subscription_row', n=n, name=html.escape(s.get('display_name') or s['name']),
                          amount=row_money(s['monthly']), annual=annual))
        return card(qid, [t('subscription_title', n=index+1, total=len(groups), group=t('purpose_'+group),
                            amount=money(sum(s['monthly'] for s in subs))), quote(rows), t('cancel_ask')],
                    [('keep_all', 'keep')], free=True, items=copy.deepcopy(subs), purpose=group,
                    answer_format={'cancel': [1], 'move': {'number': 2, 'group': 'other'},
                                   'lower': [{'number': 2, 'amount': 29000}]})
    if qid == 'reduce_big_review':
        return screen(flow, 'reduce_cap')
    if qid == 'reduce_cap':
        average = shopping_average(flow)
        cap = flow.get('targets', {}).get('big', average)
        rows = []
        for month, purchases in shopping_months(flow):
            big = sorted((r for r in purchases if r['amount'] >= 100000),
                         key=lambda r: (-r['amount'], r['date'], r['id']))
            examples = t('cap_example_join').join(t('cap_example',
                name=html.escape(r.get('display_name') or r['name']), amount=compact_money(r['amount'], unit=False))
                for r in big[:2])
            detail = t('cap_examples', rows=examples, more=t('cap_more') if len(big) > 2 else '') if big else ''
            rows.append(t('needed_month', month=int(month[5:]),
                          amount=money(sum(r['amount'] for r in purchases)), detail=detail))
        progress = p.get('month_progress', {})
        actual = progress.get('actual', {})
        spent = actual.get('big', 0) + actual.get('clothes', 0) - sum(progress.get('installment_spent', {}).values())
        rows.append(t('cap_current', amount=money(spent)))
        rows += shopping_installments(flow)
        lines = [t('cap_title'), t('cap_average', n=len(p['months']), amount=money(average)),
                 quote(rows), t('cap_ask')]
        top = max(100000, average // 100000 * 100000)
        options = [amount for amount in (top, top-100000, top-200000) if amount > 0]
        recommended = 1 if len(options) > 1 else 0
        choices = [dict(label=t('cap_option', amount=money(amount),
                              recommended=t('cap_recommended') if n == recommended else ''), value=str(amount))
                   for n, amount in enumerate(options)]
        from . import onboarding as O
        q = card(qid, lines, free=True, big_budget=cap, original_big_budget=average,
                 shopping_cap_version=1, answer_format={'amount': cap})
        q['choices'] = choices
        return O._interactive(q, [[choice] for choice in choices])
    if qid == 'reduce_goal':
        a = amounts(flow)
        edits = [t('habit_change', name=text.t('ledger.onboarding.reduce.habit_label_'+key),
                   before=compact_money(g[key], unit=False), after=compact_money(value))
                 for key, value in flow.get('targets', {}).get('habit_budgets', {}).items() if value != g[key]]
        rows = [t('summary_fixed', amount=money(a['after']['fixed']))]
        for area in ('subscriptions', 'living', 'big'):
            rows.append(t('summary_row', name=t('shopping' if area == 'big' else area), before=money(a['before'][area]),
                          after=money(a['after'][area]), edits=t('edits', rows=t('join').join(edits)) if area == 'living' and edits else ''))
        lines = [t('summary_title'), t('income', amount=money(a['income'])), t('outgoing'), quote(rows),
                 after_installments(flow, a['shortage_after'], shortage=True) or
                 t('shortage_change', before=money(a['shortage_before']), after=money(a['shortage_after'])),
                 t('remaining_shortage', amount=money(a['shortage_after']))]
        annual = yearly_rows(flow)
        if annual:
            lines += [t('yearly_title'), quote(annual)]
        return card(qid, lines,
                    [('confirm', 'confirm'), ('revise', 'revise')], arithmetic=a)
    if qid == 'reduce_revisit':
        return card(qid, [t('revisit_ask')], [('subscriptions', 'subscriptions'), ('living', 'living'), ('big', 'big')])
    if qid == 'reduce_apply':
        from ledger_plan import HABIT_BUCKETS, LEVERS
        from . import reduction_flow as R
        # Keep ac7dbb94: budget - actual, signed, with no proration or carry.
        progress = R._projection(flow)['progress']['buckets']
        today = datetime.date.fromisoformat(flow['today'])
        days = calendar.monthrange(today.year, today.month)[1] - today.day + 1
        lines = [t('apply_title', month=today.month, day=today.day, days=days), t('apply_intro')]
        rows = []
        for key in HABIT_BUCKETS:
            row = progress[key]
            rows.append(apply_row(text.t('ledger.onboarding.reduce.habit_label_'+key), row['budget'], row['spent']))
        others = [r for key, r in progress.items() if key not in (*LEVERS, 'fixed', 'subscriptions', 'big', 'loans')]
        rows.append(apply_row(t('other_living'), sum(r['budget'] for r in others), sum(r['spent'] for r in others)))
        row = progress['big']; load = installments(p)
        # Shopping cap excludes the separate installment obligation in step 2.
        installment_spent = sum(p.get('month_progress', {}).get('installment_spent', {}).values())
        rows.append(apply_row(t('shopping'), max(0, row['budget']-load), max(0, row['spent']-installment_spent)))
        lines.append(quote(rows))
        lines.append(t('next_month', month=today.month % 12 + 1))
        return card(qid, lines, [('start', 'start')])
    raise ValueError('unknown budget step')


def apply_row(name, budget, spent):
    if spent == 0:
        return t('apply_unspent', name=name, budget=compact_money(budget))
    remaining = budget - spent
    return t('apply_row', name=name, budget=compact_money(budget), spent=compact_money(spent),
             remaining=t('over_budget' if remaining < 0 else 'remaining', amount=compact_money(abs(remaining))))


def numbers(value, total):
    data = json.loads(value) if value.lstrip().startswith('[') else [int(s) for s in re.split(r'[,\s]+', value.strip()) if s]
    if not isinstance(data, list) or any(type(n) is not int or not 1 <= n <= total for n in data) or len(set(data)) != len(data):
        raise ValueError('choose only issued numbers once')
    return data


def answer(flow, qid, value, said):
    """Return None only for the existing commit or amount-edit handlers."""
    q = flow['questions'][qid]; targets = flow.setdefault('targets', {})
    if qid == 'reduce_fixed':
        if value == 'custom':
            return False
        if value != 'keep':
            # Corrections are facts, not reductions. Re-read the plan after
            # the same public owner-fact verb used by the existing intake.
            from . import reduction_flow as R
            data = json.loads(value)
            facts = data.get('facts')
            if not isinstance(facts, list) or not facts:
                raise ValueError('record corrected ledger facts before confirming')
            R.kit.run('ledger-plan-answer', '--data', json.dumps(dict(kind='batch', items=facts, said=said), ensure_ascii=False))
            R._read(flow)
            if flow.get('history'):
                flow['history'] = F._history(flow)
                flow['budget_actuals'] = copy.deepcopy(flow['history']['money_flow'])
                normalize_plan(flow)
            flow['questions'][qid] = screen(flow, qid)
            return False
        if flow.get('fixed_mismatch'):
            # A just-corrected line still reads wrong on the issued card.
            raise ValueError('fixed_line_mismatch: the reduce_fixed card does not show the correction %s yet; '
                             'fix the source fact and run fixed-correct again before keep'
                             % json.dumps(flow['fixed_mismatch'], ensure_ascii=False))
        advance(flow, qid)
        return True
    if qid == 'reduce_subscriptions' and q.get('drop'):
        d = q['drop']
        if value not in ('set', 'once'):
            raise ValueError('answer the price-drop card with one of its buttons')
        from . import reduction_flow as R
        today_month = flow['today'][:7]
        R.kit.run('ledger-split', 'sub-drop-answer', '--data', json.dumps(dict(
            stream_id=d['stream_id'], month=d['month'], answer=value,
            effective_from=today_month), ensure_ascii=False))
        if value == 'set':
            flow.setdefault('subscription_drop_amounts', {})[d['key']] = d['now']
        flow['subscription_drops'] = [r for r in flow['subscription_drops'] if r['stream_id'] != d['stream_id']]
        if not flow['subscription_drops']:
            flow['subscription_drop_done'] = True
        R._read(flow)
        flow['questions'].pop(qid, None)
        return False
    if qid == 'reduce_subscriptions' and q.get('find'):
        rows = q['items']
        selected = [] if value == 'none' else numbers(value, len(rows))
        from . import reduction_flow as R
        for n in selected:
            row = rows[n-1]
            R.kit.run('ledger-plan-answer', '--today', flow['today'], '--data', json.dumps(dict(
                kind='subscription', key=row['key'], cycle='yearly', cancelled=False,
                anchor_date=row['date'], said=said), ensure_ascii=False))
        flow['subscription_find_done'] = True
        R._read(flow)
        flow['questions'].pop(qid, None)
        return False
    if qid == 'reduce_subscriptions':
        subs = q['items']
        data = json.loads(value) if value.lstrip().startswith('{') else {}
        if data.get('move'):
            move = data['move']; n = move.get('number'); group = move.get('group')
            if type(n) is not int or not 1 <= n <= len(subs) or group not in GROUPS:
                raise ValueError('move an issued service to a purpose group')
            flow.setdefault('subscription_purposes', {})[subs[n-1]['key']] = group
            groups = [key for key, _ in subscription_groups(flow)]
            flow['subscription_group_index'] = min(flow.get('subscription_group_index', 0), groups.index(group))
            flow['questions'].pop(qid, None)
            return False
        # Natural language corrections use locale templates; names are exact
        # issued merchant labels, so unrelated text never changes a group.
        for n, sub in enumerate(subs, 1):
            for group in GROUPS:
                if value.strip() == t('move_words', name=sub.get('display_name') or sub['name'], group=t('purpose_'+group)):
                    return answer(flow, qid, json.dumps({'move': {'number': n, 'group': group}}), said)
        selected = ([] if value == 'keep' else data.get('cancel', []) if 'cancel' in data or 'lower' in data
                    else numbers(value, len(subs)))
        selected = numbers(json.dumps(selected), len(subs))
        # "keep only Plus": the owner keeps the service at a lower plan. The
        # target is that plan's exact monthly won, never keep-as-is or cancel.
        lower = {}
        plan_name = {}
        for item in data.get('lower') or []:
            n = item.get('number') if isinstance(item, dict) else None
            amount = item.get('amount') if isinstance(item, dict) else None
            if type(n) is not int or not 1 <= n <= len(subs) or n in selected or n in lower:
                raise ValueError('lower names one issued service number once, never a cancelled one')
            if type(amount) is not int or not 0 < amount < subs[n-1]['monthly']:
                raise ValueError('lower amount is the lower plan in exact won, below the issued amount')
            lower[n] = amount
            plan_name[n] = item.get('plan_name') if isinstance(item.get('plan_name'), str) and item['plan_name'].strip() else None
        requested = targets.setdefault('subscription_targets', {})
        changes = targets.setdefault('subscription_plan_changes', {})
        for n, sub in enumerate(subs, 1):
            requested[sub['key']] = 0 if n in selected else lower.get(n, sub['monthly'])
            if n in lower:
                changes[sub['key']] = dict(kind='lower_plan', previous=sub['monthly'], amount=lower[n], said=said)
                if plan_name[n]:
                    changes[sub['key']]['plan_name'] = plan_name[n].strip()
            else:
                changes.pop(sub['key'], None)
        if not changes:
            targets.pop('subscription_plan_changes')
        # Keep unrepresented historical shares. A sparse service list cannot
        # silently remove another subscription's measured cost.
        targets['subscriptions'] = max(0, flow['plan']['groups']['subscriptions'] - sum(
            s.get('orig_monthly', s['monthly']) - requested.get(s['key'], s['monthly']) for s in services(flow)))
        targets['subscriptions_from'] = flow['today'][:7]
        if lower:
            flow['lower_ack'] = lower_ack(subs, lower, plan_name, targets['subscriptions'])
        index = flow.get('subscription_group_index', 0) + 1
        if index < len(subscription_groups(flow)):
            flow['subscription_group_index'] = index
            flow['questions'].pop(qid, None)
            return False
        flow.pop('subscription_group_index', None)
        advance(flow, qid)
        return True
    if qid == 'reduce_big_review':
        # A tap on a posted necessity card only retires it. It must never
        # zero the shopping allowance or produce another purchase question.
        if value not in ('all', 'none'):
            numbers(value, len(q.get('items', [])))
        flow.pop('shopping_month_index', None)
        flow.pop('needed_shopping', None)
        advance(flow, qid)
        # Keep the posted card's identity so a transport retry can replay its
        # receipt after the cap card has been issued.
        flow['questions'][qid] = q
        flow['revisit'] = 'reduce_cap'
        return True
    if qid == 'reduce_cap' and value == 'keep':
        targets['big'] = flow['plan'].get('owner_budget_amounts', {}).get('big', q['big_budget'])
        targets.get('owner_amounts', {}).pop('big', None)
        advance(flow, qid)
        return True
    if qid == 'reduce_goal' and value == 'revise':
        flow['revisit'] = 'reduce_revisit'
        return False
    if qid == 'reduce_revisit':
        step = dict(subscriptions='reduce_subscriptions', living='reduce_habits', big='reduce_cap').get(value)
        if not step:
            raise ValueError('choose an issued budget area')
        flow['budget_return'] = step
        flow['revisit'] = step
        if step == 'reduce_subscriptions':
            flow.pop('subscription_group_index', None)
        flow['questions'].pop(step, None)
        return True
    if qid == 'reduce_apply':
        if value != 'start':
            raise ValueError('confirm starting this month')
        advance(flow, qid)
        return True
    return None
