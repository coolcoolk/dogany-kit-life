#!/usr/bin/env python3
"""Compatibility prompt hook; weekly-retro-start owns the typed transition.

No free message routes a weekly review or stamps its marker. The only thing
it records is WHEN the owner last wrote (files/tmp/weekly-owner-activity.json,
no text, no routing): the weekly briefing waits while a retro is being
answered and goes out once it has been quiet for 15 minutes.
"""
import sys as _sys, os as _os; _sys.dont_write_bytecode = True; _os.environ["PYTHONDONTWRITEBYTECODE"] = "1"   # C4b: residue under payload/ makes pack_install refuse the pack
import importlib.util
import json
import os
import sys


def root():
    env = os.environ.get('DOGANY_INSTANCE_ROOT')
    if env and os.path.isdir(env):
        return env
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    # Compatibility hook is inert. The agent selects weekly-retro-start with
    # a typed week end; neither marker writes nor routing depend on wording.
    try:
        from datetime import datetime, timezone
        d = os.path.join(root(), 'files', 'tmp')
        os.makedirs(d, exist_ok=True)
        tmp = os.path.join(d, '.weekly-owner-activity.tmp')
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump({'last_owner_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}, fh)
        os.replace(tmp, os.path.join(d, 'weekly-owner-activity.json'))
    except OSError:
        pass
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
