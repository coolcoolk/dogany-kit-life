#!/usr/bin/env python3
"""capture-silence.py -- PostToolUse hook: keep meal-capture tool work silent.

The lookup / meal-add outputs already carry the tool-only rule (lookup.py
TOOL_ONLY, CAPTURE_REPLY). The dev.10 rehearsal leaked progress lines to the
owner exactly where no kit output stands between the last tool result and the
model's next message: after a WebSearch / WebFetch result (one returned HTTP
405) and after a failed shell call of the model's own (a quoting error on its
lookup.py call), and once after the model stripped tool_only from the lookup
JSON. This hook re-states the same rule at that point: after a web tool, or a
Bash call running the meal-capture verbs, until meal-add has printed its card.

One JSON line (hookSpecificOutput.additionalContext) or nothing. Reads only
the hook payload: no DB, no writes. Fail-open: any error prints nothing, exit 0.
"""
import json
import sys

WEB = ('WebSearch', 'WebFetch')
CAPTURE = ('lookup.py', 'meal-add', 'experience-capture', 'sources-add', 'cache-add',
           'meal-search', 'portion-lookup')
DONE = 'MEAL_CARD_BEGIN'
LINE = ('[meal-capture] Tool work is not finished. The next assistant message is '
        'tool_use blocks only, zero text: no progress, retry, error or lookup line '
        '(every text block reaches the owner). Retry a failed call silently. '
        "Write ONE reply only after meal-add printed its card (MEAL_CARD_RELAY).")


def _text(value):
    if isinstance(value, str):
        return value
    try:
        return json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return ''


def line(payload):
    if not isinstance(payload, dict) or payload.get('agent_id'):
        return ''
    tool = payload.get('tool_name') or ''
    if tool in WEB:
        return LINE
    if tool != 'Bash':
        return ''
    command = _text((payload.get('tool_input') or {}).get('command'))
    if not any(word in command for word in CAPTURE):
        return ''
    if DONE in _text(payload.get('tool_response')):
        return ''
    return LINE


def main():
    try:
        out = line(json.load(sys.stdin))
    except Exception:   # fail-open: never break a turn over a reminder
        return 0
    if out:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse',
                                                 'additionalContext': out}}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
