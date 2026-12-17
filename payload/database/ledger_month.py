"""Agent-facing month ledger and known commitments; no writes or row limit."""
import calendar
import collections
import datetime

import ledger_actual as A
import ledger_diag as D
import ledger_installment as I
import ledger_names as N
import ledger_obligation as E
import ledger_plan as P
import ledger_review as R


def _groups(entries):
    grouped = collections.defaultdict(list)
    for entry in entries:
        grouped[(entry['class'], entry['kind'])].append(entry)
    return [dict(**{'class': cls, 'kind': kind}, count=len(items),
                 total=sum(r['amount'] for r in items), items=items)
            for (cls, kind), items in sorted(grouped.items())]


def read(c, month, today=None, min_amount=None):
    if not isinstance(month, str) or len(month) != 7:
        raise ValueError('month must be YYYY-MM')
    start = datetime.date.fromisoformat(month+'-01')
    if start.strftime('%Y-%m') != month:
        raise ValueError('month must be YYYY-MM')
    today = datetime.date.fromisoformat(today or datetime.date.today().isoformat()).isoformat()
    if min_amount is not None and (type(min_amount) is not int or min_amount < 0):
        raise ValueError('min-amount must be a nonnegative integer')
    last = calendar.monthrange(start.year, start.month)[1]
    end = month+'-%02d' % last
    names = N.Names(c)
    ledger = D._month_rows(c, month)
    cancelled = {sid for pair in A.order_metrics(
        r for r in ledger if r['kind'] == 'expense')['cancelled'] for sid in pair}
    ledger = [dict(r, **N.row_fields(names, r)) for r in ledger if r['id'] not in cancelled]
    upcoming, undated = [], []

    def due_day(day):
        return month+'-%02d' % min(int(day), last) if day else None

    def add(entry):
        entry.update(names.fields(entry.get('source_name', entry['name']), entry['name']))
        date = entry['next_date']
        if entry['amount'] > 0 and (date is None or today < date <= end and date >= month+'-01'):
            (undated if date is None else upcoming).append(entry)

    if end > today:
        # Use the plan's existing identities and confirmed terms. Unknown
        # installment terms remain tracking evidence, never invented counts.
        plan = P.read(c, today, display=False)
        review = R.annotations(c)
        used, installment_streams = set(), set()
        for item in I.listing(c, month)['items']:
            amount = item['this_month']
            if not amount:
                continue
            original = c.execute('SELECT name FROM spend_entry WHERE id=?', (item.get('spend_id'),)).fetchone()
            source = item.get('source_name') or (original[0] if original else item['name'])
            method = item.get('method') or item.get('card')
            day = item.get('charge_day')
            if not day and item.get('method_id'):
                card = c.execute('SELECT billing_day FROM pay_method WHERE id=?', (item['method_id'],)).fetchone()
                day = card[0] if card else None
            candidates = [r for r in ledger if r['id'] not in used and r['kind']=='expense' and r['amount'] > 0]
            matched = [r for r in candidates if review.get(r['id'], {}).get('billed_installment_id') == item['id']]
            if not matched:
                matched = [r for r in candidates if not review.get(r['id'], {}).get('billed_installment_id')
                           and r['name']==source and r['method']==method
                           and r['amount']==amount and (not day or int(r['date'][8:10])==day)][:1]
            used.update(r['id'] for r in matched)
            source_ids = {item.get('spend_id'), item.get('latest_source_id')}
            installment_streams.update(r[0] for sid in source_ids if sid is not None for r in
                                      c.execute('SELECT stream_id FROM spend_entry WHERE id=? AND stream_id IS NOT NULL', (sid,)))
            left = max(0, amount-sum(r['amount'] for r in matched))
            add(dict(identity='installment:'+str(item['id']), name=item['name'], source_name=source, method=method,
                     amount=left, next_date=due_day(day), kind='expense', **{'class':'installment'},
                     remaining_count=max(0, item['months']-item['n'])+(1 if left else 0),
                     remaining_after_month=max(0, item['months']-item['n']), end_month=item['end'],
                     provenance='scheduled'))
        for item in plan['installment_tracking']:
            if not item['active'] or item['last'][:7] >= month:
                continue
            # Tracking carries for one missing month, just as the plan does.
            if P._advance_date(item['last'][:7]+'-01', 1)[:7] != month:
                continue
            if any(r['kind']=='expense' and r['name']==item['name'] and r['method']==item['method']
                   and r['amount']==item['amount'] for r in ledger):
                continue
            add(dict(identity='tracking:'+str(item['ids'][0]), name=item['name'], method=item['method'],
                     amount=item['amount'], next_date=due_day(item['last'][8:10]), kind='expense',
                     **{'class':'installment_tracking'}, remaining_count=None, remaining_after_month=None,
                     end_month=None, provenance='estimated'))

        fixed_ids = {r[0] for r in c.execute(
            "SELECT id,next_due,expected_next,state FROM fixed_cost WHERE direction='expense'")
            if r[1] or r[2] or r[3] in ('stopped','stop_suspected')}
        for fixed in D.rows(c, "SELECT f.*,p.name AS method FROM fixed_cost f LEFT JOIN pay_method p "
                               "ON p.id=f.method_id WHERE f.direction='expense' AND f.state NOT IN ('stopped','stop_suspected')"):
            fid = fixed['id']
            due = fixed['next_due'] or fixed['expected_next']
            if not due or not today < due[:10] <= end or due[:7] != month or fid in installment_streams:
                continue
            term = E.term(c, fid)
            sub = next((s for s in plan['subscriptions'] if fid in s['fixed_ids']), None)
            if (term.get('ends_on') and due[:10] > term['ends_on']
                    or sub and sub['cancelled'] and not sub.get('ends_on')):
                continue
            aliases = {P.merchant_key(fixed['name'])} | {P.merchant_key(r[0]) for r in
                       c.execute('SELECT DISTINCT name FROM spend_entry WHERE stream_id=?', (fid,))}
            matched = [r for r in ledger if r['kind']=='expense' and r['amount'] > 0 and (
                r['stream_id']==fid or (not r['stream_id'] and P.merchant_key(r['name']) in aliases
                    and (not fixed['method'] or r['method']==fixed['method'])))]
            if matched:
                continue
            add(dict(identity='stream:'+str(fid), name=fixed['name'], method=fixed['method'],
                     amount=fixed['current_amount'] if fixed['current_amount'] is not None else fixed['amount'],
                     next_date=due[:10], kind='expense', **{'class':fixed['class'] or 'fixed'},
                     cycle=fixed['cycle'], provenance='scheduled'))

        # Cadence also supplies dates for confirmed subscriptions whose stream
        # has no due date. Explicit dates and stopped streams take precedence.
        for sub in plan['subscriptions']:
            if (sub['cancelled'] or not sub['recurrence_confirmed'] or set(sub['fixed_ids']) & fixed_ids
                    or sub['periodicity']=='one_off'):
                continue
            days = sub['recurring_days'] or ([int(sub['last']['date'][8:10])] if sub['cycle']=='monthly' else [])
            dates = [sub['renewal']] if sub['cycle']=='yearly' else [due_day(day) for day in days]
            for due in dates:
                if not due or any(r['date'][:7]==month and r['amount'] > 0
                                  and int(r['date'][8:10])==int(due[8:10]) for r in sub['members']):
                    continue
                if sub.get('ends_on') and due > sub['ends_on']:
                    continue
                # A renewal amount is a charge, not its amortized monthly share.
                amount = sub['yearly_amount'] if sub['cycle']=='yearly' else sub['last']['amount']
                add(dict(identity='subscription:'+sub['key']+':'+due, name=sub['name'], method=sub['last']['method'],
                         amount=amount, next_date=due, kind='expense', **{'class':'subscription'},
                         cycle=sub['cycle'], provenance='estimated'))

    def visible(items):
        return [r for r in items if min_amount is None or abs(r['amount']) >= min_amount]

    ledger, upcoming, undated = visible(ledger), visible(upcoming), visible(undated)
    upcoming.sort(key=lambda r:(r['next_date'], r['identity']))
    by_kind = collections.Counter()
    for r in ledger:
        by_kind[r['kind']] += r['amount']
    return dict(month=month, today=today, min_amount=min_amount, ledger=ledger, ledger_count=len(ledger),
                groups=_groups(ledger), upcoming=upcoming, upcoming_groups=_groups(upcoming), undated=undated,
                totals=dict(recorded_by_kind=dict(by_kind), upcoming=sum(r['amount'] for r in upcoming),
                            undated=sum(r['amount'] for r in undated)))
