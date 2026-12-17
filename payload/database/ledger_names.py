"""Merchant presentation facts, separate from receipt matching and classification.

No vocabulary or translation rules live here. The agent supplies a name once;
an owner's correction has priority. Existing explicit fixed aliases and stream
links connect receipt spellings without fuzzy-merging merchants.
"""
import datetime
import json

TOPIC = 'ledger_merchant_display_name'
CHARGE_TOPIC = 'ledger_charge_display_name'
SOURCES = ('agent_inferred', 'owner_said')
RESOLUTION = dict(
    verb='ledger-merchant-names-set',
    instructions='Before relaying the card, resolve display_name_missing merchants from your own '
                 'knowledge, batch-save their names, then render again. Do not invent a code mapping '
                 'or ask the owner about names you know. For an owner correction use owner_said '
                 'and preserve the exact owner words in said. Never replace an owner_said name '
                 'with agent inference. A purchase/item/installment name belongs on the issued installment answer '
                 '(installment.name or billed_terms.name), or ledger-charge-names-set with exact charge ids. '
                 'Never save an item name against a merchant key. An intentional whole-business owner correction '
                 'uses scope=merchant after the business is resolved. Only a resolved single business gets a '
                 'merchant-wide name; payment_processor, marketplace, intermediary and unknown keys use '
                 'charge ids. Missing-name entries provide name_scope and ids; for charge scope use charge_verb. '
                 'Classify intermediaries with ledger-merchant-kind-set after web lookup. '
                 'CLI naming errors are agent instructions, never owner card copy. '
                 'For split-payment cards, optionally supply settlement_label '
                 'with the activity/cost kind for the title; keep display_name as the merchant name.',
    charge_verb='ledger-charge-names-set',
    charge_format={'items':[{'name':'raw receipt matching key', 'ids':[123],
                            'display_name':'purchase/item name', 'source':'owner_said', 'said':'owner words'}]},
    format={'items': [{'name': 'raw receipt matching key', 'display_name': 'agent chosen name',
                        'source': 'agent_inferred'}]})


def key(raw):
    return ' '.join((raw or '').split()).casefold()


def _rank(fact):
    try:
        stamp = datetime.datetime.fromisoformat(fact['recorded_at'].replace('Z', '+00:00')).timestamp()
    except (ValueError, TypeError, AttributeError):
        stamp = 0
    return fact['source']=='owner_said', stamp


class Names:
    def __init__(self, c):
        from ledger_plan import merchant_kind, merchant_kinds
        cache = merchant_kinds(c)
        self.kind = lambda raw: merchant_kind(raw, cache)
        self.facts = {r[0]: dict(json.loads(r[1]), source=r[2], recorded_at=r[3])
                      for r in c.execute('SELECT item,detail,source,recorded_at FROM ledger_preference '
                                         "WHERE topic=? AND status='active'", (TOPIC,))}
        self.charges = {int(r[0]): dict(json.loads(r[1]), source=r[2], recorded_at=r[3])
                        for r in c.execute('SELECT item,detail,source,recorded_at FROM ledger_preference '
                                           "WHERE topic=? AND status='active'", (CHARGE_TOPIC,))}
        # Names taught on installment answers belong only to their observed
        # receipts. Do not turn the schedule's source_name into a merchant alias.
        for detail, stamp in c.execute("SELECT detail,recorded_at FROM ledger_preference "
                "WHERE topic='ledger_plan_fact' AND item LIKE 'installment:%' AND status='active'"):
            fact = json.loads(detail)
            raw, label = fact.get('source_name'), fact.get('name')
            if raw and label and label != raw:
                for sid in set(fact.get('observed_ids', [])) | {fact.get('latest_source_id')}:
                    if sid is not None:
                        self._charge(sid, dict(name=raw, display_name=label,
                            source='owner_said', recorded_at=stamp))
        for sid, raw, label, stamp in c.execute(
                "SELECT s.id,s.name,l.display,p.recorded_at FROM ledger_preference p "
                "JOIN spend_entry s ON s.id=CAST(p.item AS INTEGER) "
                "JOIN entity e ON e.id=json_extract(p.detail,'$.billed_installment_id') "
                "JOIN label l ON l.token=e.token AND l.namespace='installment' "
                "WHERE p.topic='ledger_review_item' AND p.status='active'"):
            if label != raw:
                self._charge(sid, dict(name=raw, display_name=label,
                    source='owner_said', recorded_at=stamp))
        self.ids, streams = {}, {}
        for sid, raw, stream in c.execute("SELECT id,name,stream_id FROM spend_entry WHERE kind='expense' "
                                  "AND COALESCE(class,'spend')='spend' AND scope<>'business'"):
            self.ids.setdefault(key(raw), []).append(sid)
            streams.setdefault(key(raw), set()).add(stream)
        services = {fid for fid, in c.execute("SELECT id FROM fixed_cost WHERE class='subscription' AND direction='expense'")}
        self.charge_only = {raw for raw, ids in self.ids.items() if self.kind(raw) is None and len(ids)>1
                            and (len(streams[raw])!=1 or not streams[raw] <= services)}
        self.links = {}
        # Reuse explicit owner names already taught through the plan. They
        # must not become "missing" merely because this storage topic is new.
        for item, detail, stamp in c.execute(
                "SELECT item,detail,recorded_at FROM ledger_preference WHERE topic='ledger_plan_fact' "
                "AND status='active' AND source='owner' AND item LIKE 'subscription:%'"):
            fact = json.loads(detail)
            if (isinstance(fact.get('name'), str) and fact['name'].strip()
                    and self.kind(item[len('subscription:'):]) not in ('payment_processor','marketplace','intermediary')):
                identity = key(item[len('subscription:'):])
                if self.facts.get(identity, {}).get('source') != 'owner_said':
                    self.facts[identity] = dict(name=item[len('subscription:'):], display_name=fact['name'],
                                                source='owner_said', recorded_at=stamp)
        fixed = {str(fid): name for fid, name in c.execute('SELECT id,name FROM fixed_cost')}
        # The plan already groups provider receipt variants into subscription
        # identities. Reuse that identity rule, never infer aliases from labels.
        from ledger_plan import _subscription_key, _subscription_identities
        identities = _subscription_identities(c)
        raw_names = [r[0] for r in c.execute("SELECT DISTINCT name FROM spend_entry WHERE kind='expense' AND COALESCE(class,'spend')='spend'")]
        for name in raw_names:
            self.link(name, _subscription_key(name, identities))
        from ledger_profile import _base
        for item, target in c.execute("SELECT item,note FROM ledger_preference WHERE topic='ledger_merchant_merge' AND status='active'"):
            if (item or '').startswith('key:') and target:
                for raw in raw_names:
                    if _base(raw) in (item[4:], target):
                        self.link(raw, target)
        for name, fid in c.execute('SELECT DISTINCT name,stream_id FROM spend_entry WHERE stream_id IS NOT NULL'):
            if str(fid) in fixed:
                self.link(name, fixed[str(fid)])
        for item, raw, source, stamp in c.execute("SELECT item,note,source,recorded_at FROM ledger_preference WHERE topic='ledger_fixed_alias' AND status='active'"):
            fid = (item or '').partition('/')[0].removeprefix('fixed:')
            if fid in fixed and raw:
                self.link(raw, fixed[fid])
                identity = key(fixed[fid])
                if source=='owner' and key(raw)!=identity and self.facts.get(identity, {}).get('source')!='owner_said':
                    self.facts[identity] = dict(name=fixed[fid], display_name=fixed[fid],
                                                source='owner_said', recorded_at=stamp)

    def _charge(self, sid, fact):
        if sid not in self.charges or _rank(fact) > _rank(self.charges[sid]):
            self.charges[sid] = fact

    def link(self, left, right):
        if any(key(raw) in self.charge_only or self.kind(raw) in ('payment_processor','marketplace','intermediary')
               for raw in (left,right)):
            return
        a, b = key(left), key(right)
        self.links.setdefault(a, set()).add(b)
        self.links.setdefault(b, set()).add(a)

    def identities(self, raw):
        found, todo = set(), [key(raw)]
        while todo:
            item = todo.pop()
            if item not in found:
                found.add(item)
                todo.extend(self.links.get(item, set()) - found)
        return found

    def fact(self, raw, charge_id=None):
        charge = self.charges.get(charge_id)
        if charge and key(charge['name']) == key(raw):
            return charge
        candidates = [self.facts[k] for k in self.identities(raw) if k in self.facts]
        return max(candidates, key=_rank, default=None)

    def fields(self, raw, fallback=None, charge_id=None):
        fact = self.fact(raw, charge_id)
        return dict(**({'settlement_label': fact['settlement_label']} if fact and fact.get('settlement_label') else {}),
                    display_name=fact['display_name'] if fact else fallback or raw,
                    display_name_missing=fact is None,
                    display_name_source=fact['source'] if fact else None,
                    **({'display_name_scope':'charge'} if fact is not None and fact is self.charges.get(charge_id) else {}))


def _validate(data):
    items = data.get('items') if isinstance(data, dict) else None
    if not isinstance(items, list) or not items:
        raise ValueError('nonempty items batch required')
    # Validate the entire batch before the first write, including direct callers.
    for item in items:
        if not isinstance(item, dict) or any(not isinstance(item.get(k), str) or not item[k].strip()
                                             for k in ('name', 'display_name')):
            raise ValueError('raw name and display_name required')
        if item.get('source') not in SOURCES:
            raise ValueError('source must be agent_inferred or owner_said')
        if '\n' in item['display_name'] or '\r' in item['display_name']:
            raise ValueError('display_name must be one line')
        if 'settlement_label' in item and (not isinstance(item['settlement_label'], str)
                or not item['settlement_label'].strip() or any(ch in item['settlement_label'] for ch in '\r\n')):
            raise ValueError('settlement_label must be one nonempty line')
        if item['source']=='owner_said' and (not isinstance(item.get('said'), str) or not item['said'].strip()):
            raise ValueError('owner correction requires said')
    return items


def _store(c, topic, identity, detail, source):
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    c.execute("INSERT INTO ledger_preference(ulid,item,polarity,status,source,recorded_at,topic,detail) "
              "VALUES(?,?,'negotiable','active',?,?,?,?) ON CONFLICT(ulid) DO UPDATE SET "
              "detail=excluded.detail,status='active',source=excluded.source,recorded_at=excluded.recorded_at",
              (('merchant-display:' if topic == TOPIC else 'charge-display:')+str(identity),
               str(identity), source, stamp, topic, json.dumps(detail, ensure_ascii=False)))
    return dict(detail, source=source, recorded_at=stamp)


def _merchant_scope(c, names, raw):
    kinds = {names.kind(n) for n in names.identities(raw)}
    # A PG/marketplace/transfer identity cannot inherit a shop's scope via an
    # old stream link. Unknown names need positive business evidence first.
    if kinds & {'payment_processor', 'marketplace', 'intermediary', 'unresolved'}:
        return False
    if kinds - {None}:
        return True
    return any(key(raw_name) in names.identities(raw) for raw_name, in c.execute(
        "SELECT name FROM fixed_cost WHERE class='subscription' AND direction='expense'"))


def set_names(c, data):
    items = _validate(data)
    names, results = Names(c), []
    scoped = {}
    for index, item in enumerate(items):
        if item.get('scope')=='charge' or any(k in item for k in ('ids', 'id', 'issued_ids', 'installment', 'restore_merchant_name')):
            raise ValueError('purchase names require ledger-charge-names-set with ids, or ledger-plan-answer billed_terms.name')
        old = names.fact(item['name'])
        if old and item['source']=='agent_inferred':
            continue
        if (item['source']=='owner_said' and item.get('scope')!='merchant'
                and key(item['display_name'])!=key(item['name'])):
            from ledger_installment import billed_groups
            if any(set(names.ids.get(key(item['name']), [])) - {r['id'] for r in group}
                   for group in billed_groups(c) if key(group[0]['name'])==key(item['name'])):
                raise ValueError('mixed purchase history: use ledger-charge-names-set or ledger-plan-answer billed_terms.name; '
                                 'an intentional single-business rename requires scope=merchant')
        labelled = {sid for sid, fact in names.charges.items() if key(fact['name'])==key(item['name'])
                    and fact['display_name']==item['display_name'].strip()}
        if labelled and any(sid not in labelled for sid, raw in c.execute(
                "SELECT id,name FROM spend_entry WHERE kind='expense' AND COALESCE(class,'spend')='spend'")
                if key(raw)==key(item['name'])):
            raise ValueError('observed purchase name: use ledger-charge-names-set or ledger-plan-answer billed_terms.name')
        if not _merchant_scope(c, names, item['name']):
            ids = names.ids.get(key(item['name']), [])
            # fixed-correct/stream-set already changed the stream's own name.
            # An identity label on that name cannot rename another receipt.
            if (not ids and key(item['name'])==key(item['display_name'])
                    and c.execute('SELECT 1 FROM fixed_cost WHERE name=?', (item['name'].strip(),)).fetchone()):
                continue
            if len(ids) != 1:
                raise ValueError('intermediary or unknown merchant: use ledger-charge-names-set with exact ids; '
                                 'installment names use ledger-plan-answer billed_terms.name')
            scoped[index] = ids
    for index, item in enumerate(items):
        if index in scoped:
            result = set_charge_names(c, dict(items=[dict(item, ids=scoped[index])]))
            results.extend(result['items'])
            continue
        old = names.fact(item['name'])
        if old and item['source']=='agent_inferred':
            if (old['source']=='agent_inferred' and not old.get('settlement_label')
                    and item.get('settlement_label')):
                item = dict(item, display_name=old['display_name'])
            else:
                results.append(dict(old, name=item['name'], saved=False))
                continue
        identity = key(item['name'])
        detail = {k: item[k].strip() for k in ('name', 'display_name')}
        if item.get('settlement_label') or old and old.get('settlement_label'):
            detail['settlement_label'] = (item.get('settlement_label') or old['settlement_label']).strip()
        if item.get('said'):
            detail['said'] = item['said']
        names.facts[identity] = _store(c, TOPIC, identity, detail, item['source'])
        results.append(dict(saved=True, **names.facts[identity]))
    return dict(items=results)


def set_charge_names(c, data):
    """Name explicit receipts; optionally repair an old leaked merchant label.

    A repair must move that exact old label onto the selected receipts and
    carry the owner's correction. Validate every item before any write.
    """
    items = _validate(data)
    names = Names(c)
    for item in items:
        ids = item.get('ids')
        if (not isinstance(ids, list) or not ids or any(type(sid) is not int for sid in ids)
                or len(ids) != len(set(ids))):
            raise ValueError('ledger-charge-names-set requires distinct observed charge ids')
        for sid in ids:
            row = c.execute("SELECT name FROM spend_entry WHERE id=? AND kind='expense' "
                            "AND COALESCE(class,'spend')='spend' AND scope<>'business'", (sid,)).fetchone()
            if not row or key(row[0]) != key(item['name']):
                raise ValueError('charge ids must belong to the supplied raw name')
        if 'restore_merchant_name' in item:
            restored, old = item['restore_merchant_name'], names.fact(item['name'])
            if (item['source'] != 'owner_said' or not isinstance(restored, str) or not restored.strip()
                    or any(ch in restored for ch in '\r\n') or not old
                    or old['display_name'] != item['display_name'].strip()):
                raise ValueError('merchant repair requires owner_said, said, the existing leaked display_name and restore_merchant_name')
    results, corrections = [], []
    for item in items:
        for sid in item['ids']:
            old = names.charges.get(sid)
            if old and item['source']=='agent_inferred':
                if not old.get('settlement_label') and item.get('settlement_label'):
                    item = dict(item, display_name=old['display_name'])
                else:
                    results.append(dict(old, id=sid, saved=False))
                    continue
            detail = {k: item[k].strip() for k in ('name', 'display_name')}
            if item.get('said'):
                detail['said'] = item['said']
            if item.get('settlement_label') or old and old.get('settlement_label'):
                detail['settlement_label'] = (item.get('settlement_label') or old['settlement_label']).strip()
            names.charges[sid] = _store(c, CHARGE_TOPIC, sid, detail, item['source'])
            results.append(dict(names.charges[sid], id=sid, saved=True))
        if 'restore_merchant_name' in item:
            detail = dict(name=item['name'].strip(), display_name=item['restore_merchant_name'].strip(), said=item['said'])
            names.facts[key(item['name'])] = _store(c, TOPIC, key(item['name']), detail, 'owner_said')
            corrections.append(dict(name=item['name'], display_name=detail['display_name'], saved=True))
    return dict(items=results, merchant_corrections=corrections)


def row_fields(names, row, raw=None):
    raw = raw or row.get('source_name') or row.get('name') or row.get('merchant')
    sid = row.get('row_id') or (row.get('id') if 'date' in row else None)
    # A schedule's id is not a receipt id. Use only retained source identities.
    sid = sid or row.get('spend_id') or row.get('latest_source_id')
    item_name = row.get('installment_name') or (row.get('name') if row.get('source_name') else None)
    if item_name and item_name != raw and not names.charges.get(sid):
        return dict(display_name=item_name, display_name_missing=False, display_name_source='owner_said', display_name_scope='charge')
    return names.fields(raw, row.get('display_name'), sid)


def catalog(c):
    names = Names(c)
    raw = [r[0] for r in c.execute("SELECT DISTINCT name FROM spend_entry WHERE kind='expense' AND COALESCE(class,'spend')='spend' ORDER BY name")]
    raw += [r[0] for r in c.execute("SELECT name FROM fixed_cost WHERE direction='expense'")]
    raw += [fact['name'] for fact in names.facts.values()]
    return dict(items=[dict(name=n, **names.fields(n), name_scope='merchant' if _merchant_scope(c,names,n) else 'charge',
                           ids=names.ids.get(key(n), [])) for n in dict.fromkeys(raw)],
                charges=[dict(id=sid, **names.fields(fact['name'], charge_id=sid), name=fact['name'])
                         for sid, fact in names.charges.items()],
                display_name_resolution=RESOLUTION)


def present(c, payload):
    """Annotate structured ledger evidence; never rewrite matching fields."""
    names = Names(c)
    merchants = {key(r[0]) for r in c.execute(
        "SELECT DISTINCT name FROM spend_entry WHERE kind='expense' AND COALESCE(class,'spend')='spend'")}
    merchants.update(key(r[0]) for r in c.execute("SELECT name FROM fixed_cost WHERE direction='expense'"))
    missing = {}

    def visit(value):
        if isinstance(value, list):
            for row in value:
                visit(row)
        elif isinstance(value, dict):
            raw = value.get('last', {}).get('name') if isinstance(value.get('last'), dict) else None
            raw = raw or value.get('source_name') or value.get('name') or value.get('merchant')
            instrument = value.get('kind') in ('account', 'credit_card', 'corporate_card', 'debit_card', 'easy_pay', 'cash')
            if isinstance(raw, str) and key(raw) in merchants and not instrument:
                value.update(row_fields(names, value, raw))
                if value['display_name_missing']:
                    missing[key(raw)] = dict(name=raw, display_name_missing=True,
                        name_scope='merchant' if _merchant_scope(c,names,raw) else 'charge',
                        ids=names.ids.get(key(raw), []))
            for field, row in list(value.items()):
                if field not in ('facts', 'display_name_missing', 'display_name_resolution'):
                    visit(row)

    visit(payload)
    if isinstance(payload, dict):
        payload['display_name_missing'] = list(missing.values())
        payload['display_name_resolution'] = RESOLUTION
    return payload
