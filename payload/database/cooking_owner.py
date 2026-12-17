"""Owner-turn receipts written by UserPromptSubmit, never by a cooking CLI argument.

The receipt is bound to the bridge request. Missing or stale evidence fails
closed at the public CLI boundary; internal domain calls remain testable.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import time
import unicodedata


def owner_words(prompt):
    prompt = re.sub(r'\[bridge:outbound-context\].*?\[/bridge:outbound-context\]\s*', '', prompt, flags=re.S).strip()
    if prompt.startswith('\uc0ac\uc6a9\uc790\uac00 \uc0ac\uc9c4\uc744 \ubcf4\ub0c8\uc2b5\ub2c8\ub2e4.') and '\uc0ac\uc6a9\uc790 \ucea1\uc158:' in prompt:
        return prompt.split('\uc0ac\uc6a9\uc790 \ucea1\uc158:', 1)[1].strip()
    return prompt


def identity(ctx):
    return {k: ctx.get(k) for k in ('request_id', 'message_id', 'ts', 'source', 'callback_data')}


def record(root, prompt):
    bot = Path(root) / '.telegram_bot'
    try:
        ctx = json.loads((bot / 'inbound-context.json').read_text())
    except (OSError, ValueError):
        ctx = {}
    # No bridge identity means no trustworthy receipt can be issued.
    if not ctx.get('request_id'):
        return
    bot.mkdir(parents=True, exist_ok=True)
    tmp = bot / 'cooking-owner-turn.json.tmp'
    tmp.write_text(json.dumps(dict(context=identity(ctx), words=owner_words(prompt)), ensure_ascii=False))
    os.replace(tmp, bot / 'cooking-owner-turn.json')
    remember(bot, ctx, prompt)


# KLF-163: the owner's last few messages, so a clock they wrote shortly before
# can still be checked against what they really sent.
RECENT_FILE = 'owner-recent-words.json'
RECENT_COUNT = 6
RECENT_SECONDS = 12 * 3600


def recent_rows(bot):
    try:
        rows = json.loads((Path(bot) / RECENT_FILE).read_text())
    except (OSError, ValueError):
        return []
    floor = time.time() - RECENT_SECONDS
    return [r for r in rows if isinstance(r, dict) and r.get('ts', 0) >= floor]


def remember(bot, ctx, prompt):
    """Only a prompt the bridge hashed as this owner message: never a tap, a
    forward, or an injected prompt that finds an earlier turn's context."""
    if ctx.get('source') == 'callback' or ctx.get('forwarded'):
        return
    sha = hashlib.sha256(unicodedata.normalize('NFC', prompt).encode('utf-8')).hexdigest()
    if ctx.get('text_sha') != sha:
        return
    words = re.sub(r'^(?:\s*\[[^\]\n]*\]\s*)+', '', owner_words(prompt))
    rows = [r for r in recent_rows(bot) if r.get('request_id') != ctx['request_id']]
    rows.append(dict(request_id=ctx['request_id'], ts=time.time(), words=words))
    tmp = Path(bot) / (RECENT_FILE + '.tmp')
    tmp.write_text(json.dumps(rows[-RECENT_COUNT:], ensure_ascii=False))
    os.replace(tmp, Path(bot) / RECENT_FILE)


def recent(K):
    """The words of the owner's recent messages, oldest first."""
    return [r.get('words') or '' for r in recent_rows(Path(K._instance_root()) / '.telegram_bot')]


def latest(K):
    import activity_session as frame
    try:
        receipt = json.loads((Path(K._instance_root()) / '.telegram_bot/cooking-owner-turn.json').read_text())
    except (OSError, ValueError):
        return None
    ctx = frame.inbound(K)
    if not ctx.get('request_id') or receipt.get('context') != identity(ctx):
        return None
    return receipt.get('words')


def require(K, text):
    said = latest(K)
    if said is None or owner_words(text) != said:
        raise ValueError('owner provenance required: use the latest owner message verbatim; never invent progress wording')
    return said
