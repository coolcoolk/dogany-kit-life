#!/bin/bash
# shell_text.sh -- the one shared helper shipped .sh scripts use for owner-facing
# text, recognition patterns and the holiday table (code stays ASCII; the text
# lives in database/shell_text.json, a declared bundle file).
#
# Usage:  . <root>/database/shell_text.sh
#         kit_st <key>     print the value for <key> (no trailing newline);
#                          a missing file or key is an error, never blank copy
# Exports KIT_SHELL_TEXT_JSON (path of the bundle) for scripts that hand it to python.
KIT_SHELL_TEXT_JSON="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/shell_text.json"
export KIT_SHELL_TEXT_JSON
kit_st() {
  python3 -c '
import json, sys
with open(sys.argv[1], encoding="utf-8") as fh:
    v = json.load(fh)[sys.argv[2]]
sys.stdout.buffer.write((v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)).encode("utf-8"))
' "$KIT_SHELL_TEXT_JSON" "$1"
}
