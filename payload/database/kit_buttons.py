"""The one place that decides keyboard rows for every kit card (KLF-110).

Owner rule (2026-11-23, restated after the 2026-11-17 settlement card): never
lay word buttons side by side. A button with a word label gets its own row. Only short
numeric pickers (rep counts, RIR, plain numbers) may share a row. Cards pass
their buttons here; none lays out rows by itself.
"""
import re

_NUMERIC = re.compile(r'^[\s\d.,:+\-/~%]{1,6}$')


def is_numeric(button):
    """A numeric-picker button: its label is a short run of digits/punctuation."""
    return bool(_NUMERIC.match(str(button.get('text', '')))) and any(
        ch.isdigit() for ch in str(button.get('text', '')))


def rows(buttons):
    """Rows for a keyboard. `buttons` is a flat list of button dicts or a list
    of rows (lists). Word-label buttons go one per row; a row made only of
    numeric buttons keeps its grouping (a flat list of numerics is one row)."""
    buttons = list(buttons or [])
    if buttons and all(isinstance(b, dict) for b in buttons):
        return [list(buttons)] if all(is_numeric(b) for b in buttons) else [[b] for b in buttons]
    out = []
    for row in buttons:
        row = [row] if isinstance(row, dict) else list(row)
        if len(row) > 1 and all(is_numeric(b) for b in row):
            out.append(row)
        else:
            out.extend([b] for b in row)
    return out


# ---- the emission point (KLF-110 round 2) -------------------------------
# Every keyboard that leaves the kit passes here: `--buttons-json` values
# (Python callers and shell via the CLI below) and the `buttons` of the JSON
# cards the ledger scripts print. A layout built anywhere else is rewritten
# here, so no card can bypass the rule.
import json


def _is_keyboard(value):
    if not isinstance(value, list) or not value:
        return False
    for item in value:
        if isinstance(item, dict):
            if 'text' not in item:
                return False
        elif isinstance(item, list):
            if not all(isinstance(b, dict) and 'text' in b for b in item):
                return False
        else:
            return False
    return True


def buttons_json(buttons, **kw):
    """The keyboard JSON a sender receives: rows() applied, then dumped."""
    kw.setdefault('ensure_ascii', False)
    return json.dumps(rows(buttons), **kw)


def parse_keyboard(text):
    """The keyboard in `text`: the whole text as JSON, else the last line that
    parses as one (a script may print a stray line around its JSON). None if
    there is none."""
    text = str(text or '').strip()
    for cand in [text] + list(reversed(text.splitlines())):
        try:
            parsed = json.loads(cand)
        except ValueError:
            continue
        if parsed == [] or _is_keyboard(parsed):
            return parsed
    return None


def normalize_text(text):
    """A keyboard's JSON text, rows() applied. A keyboard that cannot be
    parsed is returned as given (the sender validates it); never dropped,
    never raises."""
    parsed = parse_keyboard(text)
    if parsed is None:
        return str(text or '').strip() or '[]'
    return buttons_json(parsed)


def enforce_args(args):
    """argv with every --buttons-json value rewritten through rows(). A value
    that is not a keyboard goes out unchanged for the sender to validate; this
    never raises."""
    args = list(args)
    for i, a in enumerate(args[:-1]):
        if a == '--buttons-json':
            args[i + 1] = normalize_text(args[i + 1])
    return args


KEYBOARD_KEYS = ('buttons', 'rows', 'keyboard', 'inline_keyboard', 'button_rows')


def enforce_card(value):
    """A JSON value with every keyboard under a keyboard key put through rows()."""
    if isinstance(value, dict):
        return {k: (rows(v) if k in KEYBOARD_KEYS and _is_keyboard(v) else enforce_card(v))
                for k, v in value.items()}
    if isinstance(value, list):
        return [enforce_card(v) for v in value]
    return value


def dumps_card(value, **kw):
    """json.dumps for a ledger script's output: keyboards go out through rows()."""
    kw.setdefault('ensure_ascii', False)
    return json.dumps(enforce_card(value), **kw)


if __name__ == '__main__':
    import sys
    if sys.argv[1:2] == ['normalize']:
        data = sys.stdin.read()
        if parse_keyboard(data) is None and data.strip():
            sys.stderr.write('[kit_buttons] not a keyboard; passed through unchanged\n')
        sys.stdout.write(normalize_text(data) + '\n')
    else:
        sys.exit('usage: kit_buttons.py normalize < keyboard.json')
