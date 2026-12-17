#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Morning weather card quote pool (KLF-60, owner 2026-11-19 21:27 / 2026-11-20 06:49).

Two sources, rotated together:

  * SHIPPED  routines/bundle/i18n/brief_quotes.json -- kit-owned, replaced by every
             pack install. Each entry: text_ko, author, source, strand
             (general | existentialism | buddhism), verified_by. Every
             attribution was checked against a source; the source is recorded.
  * LOCAL    <instance>/files/brief/quotes.local.json -- instance-owned. The
             pack payload has no files/ tree, so installs never touch it (same
             ownership as files/program, files/ledger). Same schema; author,
             source and strand are optional. Written by
             `kit_life.sh brief-quote-add`, read by `brief-quote-list`.

Rotation: shipped entries interleaved by strand (general, existentialism,
buddhism, general, ...), then local entries in the order they were added.
The pick is date.toordinal() % len(pool): consecutive days walk consecutive
entries, so every entry appears once before any repeats (deterministic, no
state file). A missing local file is normal; an unreadable or malformed one is
ignored with one stderr line -- it never breaks the card.

Stdlib only; Python 3.9 compatible (system python on the owner's Mac).
"""
import datetime
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SHIPPED_PATH = os.path.join(HERE, 'i18n', 'brief_quotes.json')
LOCAL_REL = os.path.join('files', 'brief', 'quotes.local.json')
STRANDS = ('general', 'existentialism', 'buddhism')
SHIPPED_REQUIRED = ('text_ko', 'author', 'source', 'strand')
# Card line bounds. 44 characters is the longest quote the live card has shown
# without clipping (the pre-KLF-60 pool's longest line); the author line keeps
# to 10. Shipped entries are held to these by the test suite; a longer local
# quote is refused by brief-quote-add and skipped (one log line) if hand-edited.
MAX_TEXT = 44
MAX_AUTHOR = 10


def _log(message):
    sys.stderr.write('[brief] quotes: %s\n' % message)


def local_path(root):
    return os.path.join(root, LOCAL_REL)


def _entries(doc):
    if isinstance(doc, dict):
        doc = doc.get('quotes')
    if not isinstance(doc, list):
        raise ValueError('expected {"quotes": [...]} or a list')
    return doc


def load_shipped(path=SHIPPED_PATH):
    """The kit pool. A broken shipped file is a kit bug, so it raises."""
    with open(path, encoding='utf-8') as fh:
        entries = _entries(json.load(fh))
    for n, e in enumerate(entries):
        missing = [k for k in SHIPPED_REQUIRED if not str(e.get(k) or '').strip()]
        if missing:
            raise ValueError('shipped quote %d missing %s' % (n, ','.join(missing)))
        if e['strand'] not in STRANDS:
            raise ValueError('shipped quote %d has unknown strand %r' % (n, e['strand']))
    return entries


def _clean_local(entries):
    out = []
    for e in entries:
        if not isinstance(e, dict):
            continue
        text = str(e.get('text_ko') or '').strip()
        author = str(e.get('author') or '').strip()
        if not text:
            continue
        if len(text) > MAX_TEXT or len(author) > MAX_AUTHOR:
            _log('local quote skipped, longer than the card line: %s' % text[:20])
            continue
        out.append(dict(e, text_ko=text, author=author))
    return out


def load_local(root):
    """Owner-added quotes. Missing -> []. Broken -> one log line and []."""
    path = local_path(root)
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding='utf-8') as fh:
            return _clean_local(_entries(json.load(fh)))
    except (OSError, ValueError) as error:
        _log('local file ignored (%s): %s' % (path, error))
        return []


def interleave(entries):
    """Round-robin by strand so a strand never runs for days on end."""
    lanes = [[e for e in entries if e.get('strand') == s] for s in STRANDS]
    out = []
    for i in range(max([len(l) for l in lanes] or [0])):
        out.extend(l[i] for l in lanes if i < len(l))
    return out


def pool(root, shipped_path=SHIPPED_PATH):
    """Shipped (interleaved) + local, de-duplicated on the Korean text."""
    seen, out = set(), []
    for e in interleave(load_shipped(shipped_path)) + load_local(root):
        key = ''.join(e['text_ko'].split())
        if key in seen:
            continue
        seen.add(key)
        out.append(e)
    return out


def pick(entries, day):
    return entries[day.toordinal() % len(entries)]


def get_quote(day, root, shipped_path=SHIPPED_PATH):
    """(text, author) for the card on `day` (a datetime.date)."""
    e = pick(pool(root, shipped_path), day)
    return e['text_ko'], e.get('author', '')


def add_local(root, text, author=None, today=None):
    """Append one quote to the local file. Returns (status, entry).

    status: 'added' | 'exists' (already in shipped or local pool).
    A broken local file is never overwritten: ValueError, owner keeps the data.
    """
    text = ' '.join(str(text or '').split())
    if not text:
        raise ValueError('empty quote')
    if len(text) > MAX_TEXT:
        raise ValueError('quote is %d characters; the card line holds %d' % (len(text), MAX_TEXT))
    if author and len(author.strip()) > MAX_AUTHOR:
        raise ValueError('author is longer than %d characters' % MAX_AUTHOR)
    path = local_path(root)
    doc = {'v': 1, 'quotes': []}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as fh:
            try:
                doc = json.load(fh)
                _entries(doc)
            except ValueError as error:
                raise ValueError('local file is not valid JSON, not touching it: %s (%s)'
                                 % (path, error))
        if isinstance(doc, list):
            doc = {'v': 1, 'quotes': doc}
    key = ''.join(text.split())
    for e in pool(root):
        if ''.join(e['text_ko'].split()) == key:
            return 'exists', e
    entry = {'text_ko': text}
    if author and author.strip():
        entry['author'] = author.strip()
    entry['added'] = (today or datetime.date.today()).isoformat()
    doc['quotes'].append(entry)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.quotes.', dir=os.path.dirname(path))
    with os.fdopen(fd, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.write('\n')
    os.replace(tmp, path)
    return 'added', entry


USAGE_ADD = 'Usage: kit_life.sh brief-quote-add "<text>" [--author "<name>"]'
USAGE_LIST = 'Usage: kit_life.sh brief-quote-list [--local] [--json]'


def cli(root, cmd, argv):
    """kit_life.sh brief-quote-add / brief-quote-list. Returns an exit code."""
    if cmd == 'brief-quote-add':
        text, author, rest = None, None, list(argv)
        while rest:
            arg = rest.pop(0)
            if arg == '--author' and rest:
                author = rest.pop(0)
            elif text is None and not arg.startswith('--'):
                text = arg
            else:
                print(USAGE_ADD, file=sys.stderr)
                return 2
        if not text:
            print(USAGE_ADD, file=sys.stderr)
            return 2
        try:
            status, entry = add_local(root, text, author)
        except ValueError as error:
            print('BRIEF_QUOTE_REFUSED\t%s' % error, file=sys.stderr)
            return 3
        total = len(pool(root))
        label = 'BRIEF_QUOTE_ADDED' if status == 'added' else 'BRIEF_QUOTE_EXISTS'
        print('%s\t%s\t%s\tpool=%d\t%s' % (label, entry['text_ko'], entry.get('author', ''),
                                           total, local_path(root)))
        return 0
    if cmd == 'brief-quote-list':
        flags = set(argv)
        if flags - {'--local', '--json'}:
            print(USAGE_LIST, file=sys.stderr)
            return 2
        local = load_local(root)
        entries = local if '--local' in flags else pool(root)
        local_keys = {''.join(e['text_ko'].split()) for e in local}
        if '--json' in flags:
            print(json.dumps({'v': 1, 'local_path': local_path(root), 'quotes': [
                dict(e, origin='local' if ''.join(e['text_ko'].split()) in local_keys
                     else 'shipped') for e in entries]}, ensure_ascii=False))
            return 0
        for e in entries:
            origin = 'local' if ''.join(e['text_ko'].split()) in local_keys else e['strand']
            print('%s\t%s\t%s' % (origin, e['text_ko'], e.get('author', '')))
        print('total=%d local=%d local_path=%s' % (len(entries), len(local), local_path(root)))
        return 0
    print('%s\n%s' % (USAGE_ADD, USAGE_LIST), file=sys.stderr)
    return 2


if __name__ == '__main__':
    _root = os.environ.get('LIFEKIT_INSTANCE_ROOT') or os.path.dirname(os.path.dirname(HERE))
    sys.exit(cli(_root, sys.argv[1] if len(sys.argv) > 1 else '', sys.argv[2:]))
