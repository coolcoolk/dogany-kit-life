#!/bin/bash
# day-tap.sh -- framework section tap handler for the day pin (agent.conf
# WB_TAP_COMMAND_LIFEDAY); $1 = wb:lifeday:<verb>:<id>. The framework reads
# stdout as an optional JSON reply: stay silent (board refresh only). The
# verb itself republishes the day card. Non-zero = the tap was not applied.
set -euo pipefail
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)/database/kit_life.sh" day-pin-tap "$@" >/dev/null
