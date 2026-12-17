#!/usr/bin/env python3
"""Stop hook: the weekly briefing goes out AFTER the retro's closing message.

weekly-retro-done only records "done, closing pending" (config key
weekly_brief.pending = "<Sunday> <utc>"). This hook runs when the agent's turn
ends, i.e. after its final reply of the turn -- the retro's closing owner
message. It waits a short grace so the bridge has delivered that reply, then
runs weekly-brief.sh --after-retro <Sunday> (idempotent per ISO week) and
clears the marker. A turn with nothing pending costs one config read.

CONTRACT (fail-open): never blocks the stop, prints nothing, exits 0.
Seams: WEEKLY_BRIEF_CLOSING_GRACE_SECONDS (default 6).
"""
import sys as _sys, os as _os; _sys.dont_write_bytecode = True; _os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
import os
import subprocess
import sys
import time


def root():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    try:
        r = root()
        life = os.path.join(r, 'database', 'kit_life.sh')
        brief = os.path.join(r, 'routines', 'bundle', 'weekly-brief.sh')
        if not (os.path.isfile(life) and os.path.isfile(brief)):
            return 0
        got = subprocess.run(['bash', life, 'config-get', 'weekly_brief.pending'], cwd=r,
                             capture_output=True, text=True, timeout=30)
        parts = got.stdout.split() if got.returncode == 0 else []
        if len(parts) != 2:
            return 0
        time.sleep(float(os.environ.get('WEEKLY_BRIEF_CLOSING_GRACE_SECONDS', '6')))
        done = subprocess.run(['bash', brief, '--after-retro', parts[0]], cwd=r,
                              capture_output=True, text=True, timeout=120)
        head = done.stdout.split('\t', 1)[0]
        if done.returncode == 0 and head in ('SENT', 'SKIP', 'SILENT'):
            subprocess.run(['bash', life, 'config-set', 'weekly_brief.pending='], cwd=r,
                           capture_output=True, text=True, timeout=30)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
