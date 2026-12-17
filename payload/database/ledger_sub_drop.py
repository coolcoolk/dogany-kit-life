"""A subscription that charged less this month than its previous monthly amount.

The stream already turns 'changed' (ledger_diag._update_stream); this module is
the owner ask on top of that state: one card per stream per month, two taps.
  set  -> the new amount becomes the owner-set stream amount (ledger_diag
          mark_owner_amount) and the subscription budget target from next month
          (an owner budget amount, kept by every later budget commit).
  once -> only 'this month is a one-off' is recorded for that stream + month (ledger_diag skips the month
          when it compares amounts and keeps the earlier amount for this month); nothing is pinned, so next
          month's normal comparison still runs and a later real drop asks again.
Nothing here talks to the owner: the service renders the card from the data.
"""
import datetime
import json

import ledger_diag as D

ASKED_TOPIC = 'sub_drop_asked'
ONCE_TOPIC = D.ONCE_TOPIC
SUB_PREFIX = 'sub:'            # owner budget amount key: 'sub:<subscription key>'


def next_month(ym):
    n = D.month_index(ym) + 1
    return '%04d-%02d' % ((n - 1) // 12, (n - 1) % 12 + 1)


def _put_pref(c, ulid, item, topic, detail):
    c.execute("INSERT INTO ledger_preference(ulid,item,polarity,status,source,recorded_at,topic,detail) "
              "VALUES(?,?,'negotiable','active','owner',?,?,?) ON CONFLICT(ulid) DO UPDATE SET "
              "detail=excluded.detail,status='active',recorded_at=excluded.recorded_at",
              (ulid, item, datetime.datetime.now().isoformat(), topic, json.dumps(detail)))


def asked(c, sid, month):
    return c.execute("SELECT 1 FROM ledger_preference WHERE topic=? AND item=? AND status='active'",
                     (ASKED_TOPIC, 'stream:%d:%s' % (sid, month))).fetchone() is not None


def mark_asked(c, sid, month):
    _put_pref(c, 'sda-%d-%s' % (sid, month), 'stream:%d:%s' % (sid, month), ASKED_TOPIC, {'month': month})


def mark_once(c, sid, month):
    _put_pref(c, 'sdo-%d-%s' % (sid, month), 'stream:%d:%s' % (sid, month), ONCE_TOPIC, {'month': month})


def sub_keys(c, sid, name):
    """Subscription keys one stream can carry in the plan and its stored budget."""
    from ledger_plan import facts, merchant_key
    keys = {'stream:%d' % sid, merchant_key(name)}
    stored = facts(c).get('budget') or {}
    for field in ('subscriptions', 'current_subscriptions'):
        for sub in (stored.get('plan') or {}).get(field, []):
            if sid in (sub.get('fixed_ids') or []):
                keys.add(sub['key'])
    return keys, stored


def stored_lower_amounts(c, sid, name):
    """lower_plan amounts the owner already stored for this service."""
    keys, stored = sub_keys(c, sid, name)
    targets = stored.get('targets') or {}
    return {ch['amount'] for k, ch in (targets.get('subscription_plan_changes') or {}).items()
            if k in keys and ch.get('kind') == 'lower_plan' and type(ch.get('amount')) is int}


def shown(c, raw):
    """The merchant display name (the one every other card uses), else the stored name."""
    from ledger_names import Names
    fact = Names(c).fact(raw)
    return fact['display_name'] if fact else raw


def drops(c, month, sid=None, ids=None):
    """Subscription streams whose charge this month fell below the previous amount, not yet asked."""
    out = []
    for r in D.rows(c, "SELECT id,name,current_amount,changed_from,changed_at FROM fixed_cost "
                       "WHERE class='subscription' AND state='changed'"):
        if sid is not None and r['id'] != sid or ids is not None and r['id'] not in ids:
            continue
        now, was = r['current_amount'], r['changed_from']
        if not (now and was and 0 < now < was and (was - now) / was > D.CHANGE_TOL):
            continue
        if not r['changed_at'] or D.month_of(r['changed_at']) != month:
            continue
        if D.owner_amount(c, r['id']) is not None or asked(c, r['id'], month):
            continue
        if now in stored_lower_amounts(c, r['id'], r['name']):
            continue
        out.append(dict(stream_id=r['id'], name=r['name'], display_name=shown(c, r['name']), now=int(now), was=int(was), month=month))
    seen = {d['stream_id'] for d in out}
    for d in split_drops(c, month, sid=sid, ids=ids):
        if d['stream_id'] not in seen:
            out.append(d)
    return out


def split_drops(c, month, sid=None, ids=None):
    """The band-split case: a subscription-class service (one display name) whose latest month total is below its
    previous monthly total beyond CHANGE_TOL although stream detection put the new amount in a stream of its own,
    so no stream ever turned 'changed'. Streams are stored as they are; this only reads the recorded charges."""
    from ledger_plan import merchant_key
    by = {}
    for r in D.rows(c, "SELECT s.name,s.date,s.amount,s.stream_id FROM spend_entry s WHERE s.kind='expense' "
                       "AND s.amount>0 AND substr(s.date,1,7)<=?", (month,)):
        by.setdefault(merchant_key(r['name']), []).append(r)
    classes = {r['id']: r['class'] for r in D.rows(c, "SELECT id,class FROM fixed_cost")}
    once = {r[0] for r in c.execute("SELECT item FROM ledger_preference WHERE topic=? AND status='active'", (ONCE_TOPIC,))}
    out = []
    for rows_ in by.values():
        cur = [r for r in rows_ if r['date'][:7] == month]
        # the stream the new band landed in, else the service's earlier band: either carries the subscription class
        stream = max((r['stream_id'] for r in cur if classes.get(r['stream_id']) == 'subscription'), default=None)
        if stream is None:
            stream = max((r['stream_id'] for r in rows_ if classes.get(r['stream_id']) == 'subscription'), default=None)
        if not cur or stream is None or sid is not None and stream != sid or ids is not None and stream not in ids:
            continue
        totals = {}
        for r in rows_:
            totals[r['date'][:7]] = totals.get(r['date'][:7], 0) + r['amount']
        past = [m for m in sorted(totals) if m < month]
        if not past:
            continue
        # a month the owner called a one-off does not count as the previous amount
        past = [m for m in past if not any(i.startswith('stream:') and i.endswith(':' + m) and
                                           int(i.split(':')[1]) in {x['stream_id'] for x in rows_ if x['stream_id']}
                                           for i in once)] or past
        now, was = totals[month], totals[past[-1]]
        if not (0 < now < was and (was - now) / was > D.CHANGE_TOL):
            continue
        if D.owner_amount(c, stream) is not None or asked(c, stream, month):
            continue
        name = cur[-1]['name']
        if now in stored_lower_amounts(c, stream, name):
            continue
        out.append(dict(stream_id=stream, name=name, display_name=shown(c, name), now=int(now), was=int(was), month=month))
    return out


def check(c, spend_id):
    """After a charge is recorded: the card data when its stream just dropped (once per stream + month)."""
    row = c.execute('SELECT date,name,kind FROM spend_entry WHERE id=?', (spend_id,)).fetchone()
    if not row or row[2] != 'expense':
        return None
    from ledger_plan import merchant_key
    month, who = row[0][:7], merchant_key(row[1])
    D.stream_reconcile(c, month)
    sid = c.execute('SELECT stream_id FROM spend_entry WHERE id=?', (spend_id,)).fetchone()[0]
    # The charge's own stream, or the same service under another amount band (band-split drop).
    found = [d for d in drops(c, month) if d['stream_id'] == sid or merchant_key(d['name']) == who]
    if not found:
        return None
    mark_asked(c, found[0]['stream_id'], month)
    return found[0]


def sweep(c, month):
    """Every drop among this month's recorded charges, marked asked (once per stream + month). For the
    recording paths that land many charges at once (capture review, history file import): the caller
    passes only the CURRENT month, so older months of a bulk import never ask."""
    D.stream_reconcile(c, month)
    found = drops(c, month)
    for d in found:
        mark_asked(c, d['stream_id'], month)
    return found


def pending(c, month, ids):
    """Onboarding: drops among the given streams, without marking them asked."""
    D.stream_reconcile(c, month)
    return drops(c, month, ids=set(ids))


def answer(c, sid, month, choice, effective_from=None):
    r = D.rows(c, "SELECT id,name,current_amount,changed_from FROM fixed_cost WHERE id=?", (sid,))
    if not r:
        raise ValueError('stream not found')
    r = r[0]
    if choice == 'set':
        now = r['current_amount']
        if not now or now <= 0:
            raise ValueError('no charge to set')
        D.mark_owner_amount(c, sid, now)
        start = effective_from or next_month(month)
        set_budget_target(c, sid, r['name'], int(now), start)
        out = dict(stream_id=sid, answer='set', amount=int(now), effective_from=start)
    elif choice == 'once':
        was = r['changed_from']
        if not was or was <= 0:
            raise ValueError('no previous amount to keep')
        mark_once(c, sid, month)
        D.stream_reconcile(c, month)
        out = dict(stream_id=sid, answer='once', amount=int(was))
    else:
        raise ValueError('unknown sub-drop answer')
    mark_asked(c, sid, month)
    return out


def set_budget_target(c, sid, name, amount, start, key=None):
    """The subscription budget target from `start`: an owner budget amount (kept by every later budget
    commit) and, when a budget is already published, its stored targets."""
    from ledger_plan import facts, put
    keys, stored = sub_keys(c, sid, name)
    key = key or ('stream:%d' % sid)
    _put_pref(c, 'bam-sub-%s' % key, 'budget:' + SUB_PREFIX + key, 'budget_amount_owner',
              {'amount': amount, 'from': start})
    if stored and stored.get('targets') is not None:
        t = stored['targets']
        for k in keys:
            t.setdefault('subscription_targets', {})[k] = amount
            t.setdefault('subscription_effective_from', {})[k] = start
        put(c, 'budget', stored)


def owner_sub_targets(c):
    """{subscription key: (amount, effective month)} the owner set from a drop card."""
    out = {}
    for item, detail in c.execute("SELECT item,detail FROM ledger_preference WHERE topic='budget_amount_owner' "
                                  "AND status='active' AND item LIKE ?", ('budget:' + SUB_PREFIX + '%',)):
        try:
            d = json.loads(detail)
            amount, start = d['amount'], d['from']
        except (TypeError, ValueError, KeyError):
            continue
        if type(amount) is int and amount >= 0 and isinstance(start, str):
            out[item[len('budget:' + SUB_PREFIX):]] = (amount, start)
    return out
