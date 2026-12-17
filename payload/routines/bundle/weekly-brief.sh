#!/bin/bash
# weekly-brief.sh -- kit_life bundle routine: the Sunday weekly briefing.
#
# Its own owner message, never part of the weekly retro (owner 2026-11-15
# 21:55). Deterministic: no model, no greeting. Logic and copy live in
# database/weekly_brief.py; this wrapper only resolves the root, the sender and
# the timezone.
#   (no arg)              the 22:00 trigger: send when the retro is not started
#                         or quiet for 15+ min; wait while the owner is still
#                         replying, and send right after it ends.
#   --after-retro <Sun>   called by the Stop hook after the retro's closing
#                         message: send now if the retro is finished (idempotent, one per ISO week).
#   --ensure              register/unregister the 22:00 unit to follow the weekly
#                         retro (on wherever the retro is on; off when it is off).
#   --dry                 print the message, send nothing.
# Exit: 0 ok (also silence/skip) / 1 delivery failed or config error / 2 usage
set -euo pipefail
usage() { echo 'Usage: weekly-brief.sh [--dry | --ensure | --after-retro YYYY-MM-DD | --help]'; }
MODE=trigger; WEEK_END=(); DRY=()
case "${1:-}" in
  --help|-h) usage; exit 0 ;;
  '') ;;
  --dry) DRY=(--dry) ;;
  --ensure) MODE=ensure ;;
  --after-retro) [[ -n "${2:-}" && "$#" -eq 2 ]] || { usage >&2; exit 2; }
                 MODE=after-retro; WEEK_END=(--week-end "$2") ;;
  *) usage >&2; exit 2 ;;
esac
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGENT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
PUSH_SH="$AGENT_DIR/routines/push.sh"
PY="$AGENT_DIR/database/weekly_brief.py"
[[ -f "$PY" ]] || { echo "[weekly-brief] weekly_brief.py not found: $PY" >&2; exit 1; }
[[ ${#DRY[@]} -eq 1 || -f "$PUSH_SH" ]] || { echo "[weekly-brief] push.sh not found: $PUSH_SH" >&2; exit 1; }
if [[ "$MODE" == ensure ]]; then
  RCTL="$AGENT_DIR/routines/lib/routine-ctl.sh"
  [[ -f "$RCTL" ]] || { echo "[weekly-brief] routine-ctl.sh not found" >&2; exit 1; }
  WANT="$(python3 "$PY" brief-on --root "$AGENT_DIR" --push "$PUSH_SH")"
  bash "$RCTL" status weekly-brief >/dev/null 2>&1 && HAVE=on || HAVE=off
  if [[ "$WANT" == on && "$HAVE" == off ]]; then
    bash "$RCTL" enable weekly-brief routines/bundle/weekly-brief.sh 22:00 sun >&2
  elif [[ "$WANT" == off && "$HAVE" == on ]]; then
    bash "$RCTL" disable weekly-brief >&2
  fi
  echo "ENSURE	weekly-brief	$WANT"
  exit 0
fi
TZ_H=""
if [[ -f "$AGENT_DIR/routines/lib/tz_offset.sh" ]]; then
  TZ_H="$(bash "$AGENT_DIR/routines/lib/tz_offset.sh" resolve "$AGENT_DIR" 2>/dev/null || true)"
fi
if ! [[ "$TZ_H" =~ ^-?[0-9]+$ ]]; then
  TZ_H="$(grep -E '^AGENT_TZ_OFFSET_HOURS=' "$AGENT_DIR/config/agent.conf" 2>/dev/null | head -1 | cut -d= -f2 | tr -d '[:space:]"' || true)"
  [[ "$TZ_H" =~ ^-?[0-9]+$ ]] || TZ_H=0
fi
exec python3 "$PY" run --root "$AGENT_DIR" --push "$PUSH_SH" --tz-offset "$TZ_H" --mode "$MODE" ${WEEK_END[@]+"${WEEK_END[@]}"} ${DRY[@]+"${DRY[@]}"}
