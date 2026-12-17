# -*- coding: utf-8 -*-
"""
DGN-180 notification interface (grill-3 finding 8 / D180-2).
SANDBOX MODE: writes to notify_outbox table instead of pushing to Telegram.
Live cutover swaps deliver() to the routines/push.sh pattern; the interface
and the user-facing templates below are FINAL.

Templates are Korean by requirement (user-facing message content, not code).
Code itself is English/ASCII.
"""

from datetime import datetime, timezone

import mirror_i18n
from mirror_defaults import get as _D

# Final user-facing templates. The ko literals below are the FALLBACK (and the
# byte-identical zero-delta default when no locale file carries the key). At
# send time each kind is resolved through mirror_i18n by AGENT_LANG under the
# i18n key 'mirror.<kind>' (config/i18n/<lang>.json); the ko value here is used
# verbatim when the key/file is absent (DGN-268 S4).
TEMPLATES = {
    "outbox_exhausted": (
        _D("notify.templates.outbox_exhausted")),
    "circuit_breaker": (
        _D("notify.templates.circuit_breaker")),
    "inbound_cancel": (
        _D("notify.templates.inbound_cancel")),
    "task_deleted": (
        _D("notify.templates.task_deleted")),
    "inbound_adopted": (
        _D("notify.templates.inbound_adopted")),
    "recurring_skipped": (
        _D("notify.templates.recurring_skipped")),
    "outbox_exhausted_agg": (
        _D("notify.templates.outbox_exhausted_agg")),
    "overlap_notice": (
        _D("notify.templates.overlap_notice")),
    "repeated_failure": (
        _D("notify.templates.repeated_failure")),
    # 2026-08-25 inbound presence lane: an edit the one-presence-at-a-time
    # invariant cannot accept is REFUSED, the canonical block is re-pushed --
    # and the owner is told. The old behaviour dropped the edit and re-pushed
    # in total silence, which is how three calendar edits over two days
    # vanished with no signal at all.
    "presence_edit_refused": (
        _D("notify.templates.presence_edit_refused")),
    # D3-2/D4 (2026-08-25): the NON-presence inbound lane refuses terminally
    # too -- a dead (settled) row, or a derived movement/buffer block that only
    # travel-move may move. Same three-part contract as presence: audit line,
    # canonical re-push, and a MESSAGE. A silent re-push over the owner is the
    # defect this exists to close.
    "schedule_edit_refused": (
        _D("notify.templates.schedule_edit_refused")),
    # 2026-10-15: a SETTLED row's refusal is final -- the "tell me and I'll
    # change it" offer of the template above contradicts it, so it is dropped.
    "schedule_edit_refused_settled": (
        _D("notify.templates.schedule_edit_refused_settled")),
    # 2026-10-15 owner ruling: a DONE block moved in the calendar = its
    # actual time; the calendar keeps the move. {start}/{end} are H:MM in
    # the owner's display tz.
    "done_actual_recorded": (
        _D("notify.templates.done_actual_recorded")),
    # 2026-09-09 instrument honesty: {mismatch} no longer includes the
    # unrepairable-past class (past rows DGN-840 forbids re-pushing whose
    # only delta is our own render having evolved after their last push).
    # That count rides its own clause -- separated, not silenced. An instance
    # i18n override without the {unrepairable} placeholder keeps formatting
    # (str.format ignores unused kwargs); it just omits the clause.
    "reconcile_report": (
        _D("notify.templates.reconcile_report")),
    # 2026-10-02 (ticket 2026-09-26 calendar-sync-report-routing): the
    # reconcile report now goes out ONLY when a finding is NEW against the
    # stored known-set, and names each new finding ({items}, built by
    # reconcile._finding_label). A separate kind from reconcile_report on
    # purpose: installed i18n bundles override 'mirror.reconcile_report' with
    # a counts-only string, which would drop the names silently. Machine
    # report (MACHINE_REPORT_KINDS): kit operator, never the owner.
    "reconcile_new_findings": (
        _D("notify.templates.reconcile_new_findings")),
    # 2026-10-02 (ticket 2026-09-23 kitdb-index-corruption-mirror-down): the
    # mirror logged cycle_step_persistent 22 times over 1h27m and nobody was
    # told. Operator-only (OPERATOR_ONLY_KINDS below): the owner cannot act on
    # a malformed DB, the steward can. One line per incident + one recovery
    # line, raised by adapter.persistent_failure_watch. Unicode-escaped so the
    # source stays ASCII.
    "mirror_persistent_failure": (
        _D("notify.templates.mirror_persistent_failure")),
    "mirror_persistent_recovered": (
        _D("notify.templates.mirror_persistent_recovered")),
}


# Locked Google copy only; never interpolate provider bodies into a pause.
_CALENDAR_INTERNAL = _D("notify.calendar_internal")
for _cls in ("needs_consent", "token_revoked", "client_invalid", "store_unwritable",
             "account_mismatch", "target_mismatch", "not_built", "dual_target",
             "backend_not_available", "unknown_backend", "invalid_transport",
             "cap_suspected", "scope_partial"):
    TEMPLATES["calendar_paused_" + _cls] = _CALENDAR_INTERNAL
TEMPLATES["calendar_paused_token_revoked"] = (
    _D("notify.templates.calendar_paused_token_revoked"))
TEMPLATES["calendar_recovered"] = _D("notify.templates.calendar_recovered")


# User-facing {reason} fragments for presence_edit_refused, keyed by the
# terminal verb result. i18n-resolved like the templates above.
PRESENCE_REFUSAL_REASONS = {
    "overlap_reject": _D("notify.presence_refusal_reasons.overlap_reject"),
    "rejected_untimed": _D("notify.presence_refusal_reasons.rejected_untimed"),
    "rejected_kind_change": _D("notify.presence_refusal_reasons.rejected_kind_change"),
    "rejected_unbounded": _D("notify.presence_refusal_reasons.rejected_unbounded"),
    "rejected_not_presence": _D("notify.presence_refusal_reasons.rejected_not_presence"),
    "rejected_settled": _D("notify.presence_refusal_reasons.rejected_settled"),
}
_PRESENCE_REFUSAL_FALLBACK = _D("notify.presence_refusal_fallback")


# User-facing {reason} fragments for schedule_edit_refused (the non-presence
# inbound lane), keyed by the terminal verb result. i18n-resolved exactly like
# the presence fragments above.
SCHEDULE_REFUSAL_REASONS = {
    # Kept short: the template already closes with the offer to do it for
    # him, so the fragment only has to explain WHY it bounced.
    "rejected_travel_block": (
        _D("notify.schedule_refusal_reasons.rejected_travel_block")),
    "rejected_settled": _D("notify.schedule_refusal_reasons.rejected_settled"),
    "rejected_done_shape": _D("notify.schedule_refusal_reasons.rejected_done_shape"),
    "rejected_untimed": _D("notify.schedule_refusal_reasons.rejected_untimed"),
    "rejected_presence": _D("notify.schedule_refusal_reasons.rejected_presence"),
}
_SCHEDULE_REFUSAL_FALLBACK = _D("notify.schedule_refusal_fallback")


SETTLED_REFUSALS = ("rejected_settled", "rejected_done_shape")


def schedule_refusal_kind(result):
    """notify kind for a terminal inbound-schedule refusal: settled-row
    refusals drop the closing offer to change it for the owner."""
    return ("schedule_edit_refused_settled" if result in SETTLED_REFUSALS
            else "schedule_edit_refused")


def local_hm(instant_utc, tz_name):
    """'H:MM' of a canonical UTC-Z instant in tz_name (no zero-padded hour)."""
    from zoneinfo import ZoneInfo
    dt = datetime.strptime(instant_utc, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc).astimezone(ZoneInfo(tz_name))
    return "%d:%02d" % (dt.hour, dt.minute)


def schedule_refusal_reason(result):
    """Resolve the user-facing reason fragment for a terminal inbound-schedule
    refusal on a non-presence row. Unknown results fall back to a generic
    (never empty) sentence -- a refusal must never reach the owner blank."""
    key = "mirror.schedule_refusal.%s" % result
    fallback = SCHEDULE_REFUSAL_REASONS.get(result,
                                            _SCHEDULE_REFUSAL_FALLBACK)
    return mirror_i18n.t(key, fallback)


def presence_refusal_reason(result):
    """Resolve the user-facing reason fragment for a terminal inbound-presence
    refusal. Unknown results fall back to a generic (never empty) sentence --
    a refusal must never reach the owner as a blank explanation."""
    key = "mirror.presence_refusal.%s" % result
    fallback = PRESENCE_REFUSAL_REASONS.get(result,
                                            _PRESENCE_REFUSAL_FALLBACK)
    return mirror_i18n.t(key, fallback)


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def notify(state_conn, kind, event_ulid=None, dedup=True, **kwargs):
    """Queue a user notification. SANDBOX: insert into notify_outbox
    (delivered=0). Dedup: skip when an undelivered row for the same
    (kind, event_ulid) already exists (poll-repeat spam guard).
    Returns True if queued, False if deduped."""
    if kind.startswith("calendar_paused_") and kind not in TEMPLATES:
        TEMPLATES[kind] = _CALENDAR_INTERNAL
    if kind not in TEMPLATES:
        raise ValueError("unknown notify kind: %r" % kind)
    # i18n resolve: locale bundle by AGENT_LANG, else the ko literal fallback
    # (zero-delta when no locale file carries 'mirror.<kind>').
    message = mirror_i18n.t("mirror.%s" % kind, TEMPLATES[kind], **kwargs)
    if dedup:
        row = state_conn.execute(
            "SELECT 1 FROM notify_outbox WHERE kind=? AND delivered=0 AND "
            "COALESCE(event_ulid,'')=COALESCE(?,'')",
            (kind, event_ulid)).fetchone()
        if row:
            return False
    state_conn.execute(
        "INSERT INTO notify_outbox(ts, kind, event_ulid, message, delivered) "
        "VALUES(?,?,?,?,0)", (_now(), kind, event_ulid, message))
    state_conn.commit()
    return True


# Machine reports (the kit's own status/ops findings; the owner cannot act on
# them). ONE routing rule for all of them -- ticket 2026-09-26
# calendar-sync-report-routing, owner ruling 2026-09-26 20:24: the operator
# of the kit's machine reports is the kit steward (its operator), not the owner and
# not the framework steward. Destination order (push_sh_deliver):
#   1. kit conf MIRROR_OPS_ENV_FILE (the kit's own operator channel), when
#      set and the file exists: push.sh --env <file>.
#   2. else the framework audience axis: push.sh --audience operator
#      --no-owner-fallback (DGN-1585/DGN-1808, STEWARD_ENV_FILE).
#   3. else NOTHING is sent. NEVER the owner chat. push.sh exits 9 for
#      "operator unresolved"; that is consumed as handled-by-design (one
#      mirror_log 'notify_unrouted' line + one stderr line) because retrying
#      cannot resolve a config gap, and a stuck row would hold every later
#      owner notice hostage in deliver_pending's id order.
# The old OPS_KINDS persona fallback (reconcile_report landing in the owner
# chat when MIRROR_OPS_ENV_FILE was unset) is the defect this closes.
OPS_KINDS = frozenset(["reconcile_report", "reconcile_new_findings"])
OPERATOR_ONLY_KINDS = frozenset(["mirror_persistent_failure",
                                 "mirror_persistent_recovered"])
MACHINE_REPORT_KINDS = OPS_KINDS | OPERATOR_ONLY_KINDS
PUSH_RC_OPERATOR_UNRESOLVED = 9
# push_sh_deliver's return value for a machine report that reached nobody.
UNROUTED = "unrouted"

# Ops prefix: i18n key mirror.ops.prefix parameterized with the agent label.
# The label SOURCE is the S1 conf key DOGANY_AGENT_LABEL (R2-2: the named
# parameter source -- no other conf key resolves the label). The ko fallback
# below is unicode-escaped (source stays ASCII, A7):
# "[<label> calendar sync] ".
_OPS_PREFIX_FALLBACK = _D("notify.ops_prefix_fallback")


def _notify_conf():
    """Minimal shell-style conf reader (DGN-364 2.8: must stay
    circular-import-free -- adapter imports notify, so notify never imports
    adapter). Same sources + precedence as adapter._load_conf:
    ../config/kit_life.conf first, then ../.instance.conf; earlier source
    wins; missing files are no-ops."""
    import os
    conf = {}
    base = os.path.dirname(os.path.abspath(__file__))
    for parts in (("..", "config", "kit_life.conf"), ("..", ".instance.conf")):
        path = os.path.normpath(os.path.join(base, *parts))
        try:
            with open(path, "r") as fh:
                lines = fh.readlines()
        except (OSError, IOError):
            continue
        for raw in lines:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = key.strip()
            if not key or key in conf:
                continue
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            conf[key] = val
    return conf


def _ops_prefix(conf):
    """Resolved ops prefix: i18n mirror.ops.prefix with {label} from the
    DOGANY_AGENT_LABEL conf value ('agent' keeps the string well-formed on a
    bare checkout)."""
    label = conf.get("DOGANY_AGENT_LABEL") or "agent"
    return mirror_i18n.t("mirror.ops.prefix", _OPS_PREFIX_FALLBACK,
                         label=label)


def push_sh_deliver(message, kind=None):
    """PRODUCTION delivery (patch 03): route through the instance's own
    push.sh (self-locating: mirror/ -> ../routines/push.sh). Raises on a
    non-zero exit so the row stays undelivered and retries next cycle.
    Machine-report kinds (MACHINE_REPORT_KINDS) follow the destination order
    in the comment on that set, carry the agent-labeled ops prefix, and never
    reach the owner chat; when no operator channel resolves they return
    UNROUTED (nothing sent) instead of raising. Owner kinds return None."""
    import os
    import subprocess
    import sys
    push = os.path.normpath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "routines", "push.sh"))
    cmd = [push, "--text", message]
    tolerated = (0,)
    if kind in MACHINE_REPORT_KINDS:
        conf = _notify_conf()
        text = _ops_prefix(conf) + message
        ops_env = conf.get("MIRROR_OPS_ENV_FILE") or ""
        if ops_env and os.path.isfile(ops_env):
            cmd = [push, "--env", ops_env, "--text", text]
        else:
            if ops_env:
                sys.stderr.write("[mirror notify] MIRROR_OPS_ENV_FILE not a "
                                 "file; trying the framework operator\n")
            cmd = [push, "--text", text,
                   "--audience", "operator", "--no-owner-fallback"]
            tolerated = (0, PUSH_RC_OPERATOR_UNRESOLVED)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if r.returncode not in tolerated:
        raise RuntimeError("push.sh exit %d: %s" % (r.returncode,
                                                    r.stderr[:200]))
    if r.returncode == PUSH_RC_OPERATOR_UNRESOLVED:
        sys.stderr.write("[mirror notify] %s: no operator channel "
                         "(MIRROR_OPS_ENV_FILE / STEWARD_ENV_FILE) -> not "
                         "sent\n" % kind)
        return UNROUTED
    return None


def deliver_pending(state_conn, deliver_fn=None):
    """Cutover seam: drain undelivered notifications through deliver_fn
    (live = routines/push.sh wrapper). SANDBOX: no-op unless a deliver_fn
    is supplied. DGN-306/DGN-364 2.8: the row's kind is passed to a 2-arg
    deliver_fn so ops kinds can route to the operator channel; a 1-arg
    deliver_fn stays backward compatible (sandbox unaffected)."""
    if deliver_fn is None:
        return 0
    import inspect
    try:
        multi_arg = len(inspect.signature(deliver_fn).parameters) >= 2
    except (TypeError, ValueError):
        multi_arg = False
    rows = state_conn.execute(
        "SELECT id, kind, event_ulid, message FROM notify_outbox "
        "WHERE delivered=0 ORDER BY id"
    ).fetchall()
    n = 0
    for r in rows:
        if multi_arg:
            res = deliver_fn(r["message"], r["kind"])
        else:
            res = deliver_fn(r["message"])
        if res == UNROUTED:
            # Machine report with no operator channel: handled, not sent.
            # Audit line so the gap is findable; the row is consumed below.
            state_conn.execute(
                "INSERT INTO mirror_log(ts, event_ulid, category, detail) "
                "VALUES(?,?,?,?)", (_now(), r["event_ulid"],
                                    "notify_unrouted", "kind=%s" % r["kind"]))
        # g10: commit PER ROW -- a failure at row k must not redeliver
        # rows 1..k-1 on the next cycle (duplicate flood guard).
        state_conn.execute(
            "UPDATE notify_outbox SET delivered=1 WHERE id=?", (r["id"],))
        state_conn.commit()
        n += 1
    return n
