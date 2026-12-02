#!/usr/bin/env python3
"""body-brief-refresh.py -- keep the body target's local snapshot current.

The base_contract body target (`life-body`) declares two sources: the body
module text and the owner's recorded body brief, a snapshot the framework turn
frame reads without running a provider. This hook refreshes that snapshot from
the kit DB through database/body_brief_provider.py:

  * SessionStart: always (a crew peer may have written the shared DB);
  * PostToolUse: after a Bash call that ran a kit verb (`kit_life`), so a
    constraint-add / constraint-retire / measure write in this turn is on the
    next turn's brief.

Also run by post_install with `--install` (cwd = instance root). Prints
nothing on the hook path; fail-open: any error exits 0 and leaves the previous
snapshot (the body module then tells the agent to run body-brief itself).
"""
import json
import os
import sys
from pathlib import Path


def wanted(payload):
    if not isinstance(payload, dict):
        return True
    event = payload.get("hook_event_name")
    if event != "PostToolUse":
        return True
    if payload.get("tool_name") != "Bash":
        return False
    cmd = (payload.get("tool_input") or {}).get("command") or ""
    return "kit_life" in cmd


def main(argv):
    root = Path(os.environ.get("DOGANY_INSTANCE_ROOT")
                or Path(__file__).absolute().parents[2])
    if "--install" in argv:
        root = Path.cwd()
        payload = None
    else:
        try:
            payload = json.loads(sys.stdin.read() or "{}")
        except ValueError:
            payload = {}
    try:
        if not wanted(payload):
            return 0
        sys.path.insert(0, str(root / "database"))
        import body_brief_provider
        ok, changed = body_brief_provider.snapshot(str(root))
        if "--install" in argv:
            print("body-brief snapshot: %s, %s" % ("ok" if ok else "read_failed",
                                                   "written" if changed else "unchanged"))
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
