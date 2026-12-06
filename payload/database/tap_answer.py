"""What the owner's button tap answers: which ask, and which of its buttons.

A tap is the answer whatever its button shows (KLF-146). The bridge numbers
the labels of a model-written [[OPTIONS]] keyboard and the model may reword
them, and any other question may carry the same words. So a label never proves
a tap: a receiver checks that the tapped bubble is its own ask, then which
button was tapped there:
  * the ask: .telegram_bot/options-bubbles.json, where the bridge records the
    question line of each bubble it put an [[OPTIONS]] keyboard on;
  * the button: option_index in the inbound keyboard.
"""
import json
import os
import re
import unicodedata

_NUMBER = re.compile(r'^\s*\d{1,2}[.)]\s+')


def bare(label):
    """The label without the bridge's "N. " keyboard numbering."""
    return _NUMBER.sub('', str(label or '')).strip()


def position(ctx, size):
    """One-based index of the tapped button on a keyboard of exactly `size`
    buttons, else None."""
    if not isinstance(ctx, dict) or ctx.get('source') != 'callback':
        return None
    keyboard, index = ctx.get('keyboard'), ctx.get('option_index')
    if isinstance(keyboard, dict):
        keyboard = keyboard.get('inline_keyboard')
    if not isinstance(keyboard, list) or type(index) is not int:
        return None
    count = sum(len(row) if isinstance(row, list) else 1 for row in keyboard)
    return index if count == size and 1 <= index <= size else None


def _plain(text):
    return re.sub(r'[\W_]+', '', unicodedata.normalize('NFC', str(text or '')))


def line(root, ctx):
    """The question the bridge recorded on the tapped bubble, else None."""
    if not isinstance(ctx, dict) or ctx.get('source') != 'callback' \
            or ctx.get('message_id') is None:
        return None
    try:
        with open(os.path.join(root, '.telegram_bot', 'options-bubbles.json'),
                  encoding='utf-8') as fh:
            rows = json.load(fh)
    except (OSError, ValueError):
        return None
    for row in reversed(rows if isinstance(rows, list) else []):
        if (isinstance(row, dict) and str(row.get('message_id')) == str(ctx['message_id'])
                and (ctx.get('chat_id') is None or str(row.get('chat_id')) == str(ctx['chat_id']))):
            menu = row.get('menu')
            question = menu.get('question') if isinstance(menu, dict) else None
            return question if _plain(question) else None
    return None


def same(recorded, question):
    """True when the recorded question line carries `question`."""
    return bool(_plain(question)) and _plain(question) in _plain(recorded)


def asks(root, ctx, question):
    """True only when the bridge recorded the tapped bubble as asking
    `question`. No record, another bubble or another question: False."""
    return same(line(root, ctx), question)
