#!/usr/bin/env python3
"""agent-block-retire.py -- post_install refit: the kit keeps no block in the
agent file.

Up to 2.47 the kit shipped payload/AGENT.md.add and the installer appended it
to the persona file inside a `<!-- DOGANY-PACK:kit_life:BEGIN -->` /
`<!-- DOGANY-PACK:kit_life:END -->` pair. The kit's rules now load per turn as
base_contract modules (service/kit_life/turn/*.md), so an upgrade removes that
block. The installer never excises a block whose payload file is gone, hence
this hook.

Persona file: identity/hot.custom.agent.md > PROFILE.md > AGENT.md (the
framework's resolve_persona_md order; a symlink path is resolved so the real
file is rewritten). Only the bounded kit_life block is removed; every other
byte stays. A BEGIN without a closing END is refused (rc 1, nothing written),
like the installer's own excise. No block -> no write. cwd = instance root.
"""
import os
import sys
import tempfile

BEGIN = "<!-- DOGANY-PACK:kit_life:BEGIN -->"
END = "<!-- DOGANY-PACK:kit_life:END -->"
CANDIDATES = ("identity/hot.custom.agent.md", "PROFILE.md", "AGENT.md")


def persona(root):
    for rel in CANDIDATES:
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            return os.path.realpath(p)
    return None


def excise(text):
    """(new_text, removed_blocks). Raises ValueError on an unbounded block."""
    out, removed, inblk = [], 0, False
    for line in text.splitlines(keepends=True):
        bare = line.rstrip("\r\n")
        if not inblk and bare == BEGIN:
            inblk = True
            continue
        if inblk:
            if bare == END:
                inblk = False
                removed += 1
            continue
        out.append(line)
    if inblk:
        raise ValueError("BEGIN marker without a closing END marker")
    return "".join(out), removed


def retire(root):
    path = persona(root)
    if path is None:
        return "no persona file", 0
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if BEGIN not in text:
        return "no kit block in %s" % os.path.relpath(path, root), 0
    new, removed = excise(text)
    mode = os.stat(path).st_mode & 0o7777
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".agent-block.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(new)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return "removed %d kit block(s) from %s" % (removed, os.path.relpath(path, root)), removed


def main(argv):
    root = argv[0] if argv else os.getcwd()
    try:
        msg, _n = retire(root)
    except (ValueError, OSError, UnicodeError) as e:
        print("agent-block-retire: %s -- persona file left unchanged; remove the "
              "kit_life block by hand, then re-run" % e, file=sys.stderr)
        return 1
    print("agent-block-retire: %s" % msg)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
