#!/usr/bin/env python3
"""start-tap-context.py -- UserPromptSubmit hook for the task/routine start
card (database/start_card.py; declared in the kit's pack-manifest.json
hooks[], wired by pack_install.sh -- DGN-1496).

A tap on a start-card button reaches the agent as button text, possibly
wrapped in multiline outbound/reply context by the bridge. In a
session that never saw the card, a bare "done" reads as chat and "help me
start" as a request for the agent's feature list (agent rehearsal S5,
2026-10-11). The tapped bubble is known, though: the bridge writes it to
.telegram_bot/inbound-context.json (source "callback", message_id) before
the turn starts.

One line or nothing: when this turn is a callback whose message_id is a
live start card AND the resolved label is one of its live button texts,
name the card's item and the verb to run first (start-tap). An open pending
cooking context gets an internal procedure pointer on every turn, based only
on state. After existing routes, an issued deposit card supplies an exact
answer continuation for an explicit reply or label, otherwise a conditional
hint. This uses the same model relay as ask_relay.py. Other turns are silent.
Plain chat with today's tasks loads their live inventory and the existing
completion contract before skill selection. Intent remains the model's; this
hook never completes a task or infers completion from a word/suffix list.
The tap line is copy: i18n key remind.start.hook.tap in
service/kit_life/i18n/<lang>.json ({text}, {title}).

CONTRACT (fail-open, always): any error, missing file or missing DB prints
nothing and exits 0. DB reads only (mode=ro, else a query_only connection). The latest owner
turn receipt is written atomically for cooking provenance; it is not session state.
"""
import json
import os
import shlex
import sqlite3
import sys

KEY = 'remind.start.hook.tap'
CARDS_KEY = 'task_start_cards'


def root():
    env = os.environ.get('DOGANY_INSTANCE_ROOT')
    if env and os.path.isdir(env):
        return env
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def lang(r):
    val = os.environ.get('AGENT_LANG')
    if not val:
        try:
            with open(os.path.join(r, 'config', 'agent.conf'), encoding='utf-8') as fh:
                for line in fh:
                    line = line.strip()
                    if line.startswith('export '):
                        line = line[7:].lstrip()
                    if line.startswith('AGENT_LANG='):
                        val = line.split('=', 1)[1].strip().strip('"\'')
                        break
        except OSError:
            pass
    return (val or 'ko').lower().split('_')[0].split('-')[0] or 'ko'


def copy(r, key=KEY):
    for code in (lang(r), 'ko'):
        try:
            with open(os.path.join(r, 'service', 'kit_life', 'i18n', code + '.json'),
                      encoding='utf-8') as fh:
                s = json.load(fh).get(key)
            if s:
                return s
        except (OSError, ValueError):
            continue
    return None


def tapped_context(r):
    with open(os.path.join(r, '.telegram_bot', 'inbound-context.json'), encoding='utf-8') as fh:
        ctx = json.load(fh)
    if not isinstance(ctx, dict) or ctx.get('source') != 'callback':
        return {}
    return ctx


def tapped_label(ctx, payload):
    """Prefer callback metadata; prompt decoration is not callback identity.

    Older bridges omit callback_data: use their one-based option_index into
    the inbound keyboard, or (only without either field) a bare prompt.
    Every candidate is subsequently checked against the DB's live keyboard.
    """
    data = ctx.get('callback_data')
    if data is not None and data != '':
        return data[4:] if isinstance(data, str) and data.startswith('opt:') else ''
    keyboard, index = ctx.get('keyboard'), ctx.get('option_index')
    if keyboard is not None or index is not None:
        if isinstance(keyboard, dict):
            keyboard = keyboard.get('inline_keyboard')
        if not isinstance(keyboard, list) or type(index) is not int or index < 1:
            return ''
        buttons = []
        for row in keyboard:
            buttons.extend(row if isinstance(row, list) else [row])
        if index > len(buttons):
            return ''
        button = buttons[index - 1]
        return button.get('text', '') if isinstance(button, dict) else button
    return (payload.get('prompt') or '').strip() if isinstance(payload, dict) else ''


def live_card(r, message_id, text):
    """The card shown in bubble `message_id` whose live keyboard carries
    `text`, or None."""
    db = os.path.join(r, 'database', 'kit_life.db')
    if not os.path.exists(db):
        return None
    row = None
    for uri in ('file:%s?mode=ro' % db.replace('?', '%3F'), None):
        # mode=ro on the WAL crew DB fails with "unable to open database
        # file" when the hook runs under the CLI (measured 2026-10-11, S5);
        # a plain connection pinned query_only still never writes a row
        try:
            conn = (sqlite3.connect(uri, uri=True, timeout=5) if uri
                    else sqlite3.connect(db, timeout=5))
        except sqlite3.Error:
            continue
        try:
            conn.execute('PRAGMA query_only = 1;')
            if text.startswith('pin:'):
                for (raw,) in conn.execute("SELECT value FROM config WHERE key LIKE 'day_pin_actions.%'"):
                    hit = json.loads(raw or '{}').get(text)
                    if hit:
                        live = conn.execute('SELECT 1 FROM timeblock WHERE ulid=? AND version=? AND settled_at IS NULL',
                                            (hit['ulid'], hit['version'])).fetchone()
                        return hit if live else None
                return None
            row = conn.execute('SELECT value FROM config WHERE key=?;',
                               (CARDS_KEY,)).fetchone()
            break
        except sqlite3.OperationalError:
            continue
        finally:
            conn.close()
    cards = json.loads(row[0]) if row and row[0] else {}
    for c in (cards.values() if isinstance(cards, dict) else []):
        if not isinstance(c, dict) or c.get('message_id') is None:
            continue
        if str(c['message_id']) == str(message_id) and text in (c.get('keyboard') or {}):
            return c
    # CARD_RELAY issued the pending question in a new bubble. The bridge's
    # record of that bubble names its card; start-tap binds it, never the hook.
    import start_card
    import tap_answer
    try:
        ctx = tapped_context(r)
    except (OSError, ValueError):
        ctx = {}
    hits = [c for c in cards.values() if c.get('state') == 'awaiting_done_time'
            and start_card.reminder_owner.card_sender(c) == session_agent(r)
            and tap_answer.asks(r, ctx, c.get('text'))]
    return hits[0] if len(hits) == 1 else None


def session_agent(r):
    agent = os.environ.get('LIFEKIT_AGENT') or os.environ.get('DOGANY_AGENT_NAME')
    if not agent:
        try:
            with open(os.path.join(r, '.instance.conf')) as fh:
                for line in fh:
                    if line.startswith('DOGANY_AGENT_NAME='):
                        agent = line.split('=', 1)[1].strip().strip("\"'")
        except OSError:
            pass
    return (agent or 'ag').lower()


def late_done_reply(r, prompt):
    """An exact answer to one pending completion question goes back to the kit."""
    try:
        import start_card
        words = prompt.strip()
        try:
            with open(os.path.join(r, '.telegram_bot', 'inbound-context.json')) as fh:
                inbound = json.load(fh)
        except (OSError, ValueError):
            inbound = {}
        if inbound.get('source') == 'callback':
            return ''
        db = os.path.join(r, 'database', 'kit_life.db')
        with sqlite3.connect('file:' + db + '?mode=ro', uri=True) as conn:
            raw = conn.execute('SELECT value FROM config WHERE key=?', (CARDS_KEY,)).fetchone()
            cards = json.loads(raw[0]) if raw else {}
            hits = []
            for card in cards.values():
                if (card.get('state') != 'awaiting_done_time'
                        or start_card.reminder_owner.card_sender(card) != session_agent(r)
                        or not (words in card.get('keyboard', {}) or start_card.is_done_clock(words))):
                    continue
                row = conn.execute('SELECT version,settled_at FROM timeblock WHERE id=?',
                                   (card['block_id'],)).fetchone()
                if row and row == (card.get('done_version'), None):
                    hits.append(card)
        if len(hits) != 1:
            return ''
        command = shlex.join(['kit_life.sh', 'start-tap', words])
        return ('[late-done-reply] Answer to the pending completion time question for %s. '
                'Run %s first; the kit owns parsing, settlement and the returned CARD_RELAY. '
                'Relay that card once verbatim. Never display this instruction.' %
                (json.dumps(hits[0]['title'], ensure_ascii=False), command))
    except (ImportError, OSError, ValueError, sqlite3.Error):
        return ''


def task_chat_context(r, prompt):
    """Make the completion entry reachable without first selecting a skill.

    The skill catalogue exposes descriptions, not their reference bodies.
    Read the same scoped rows as task-done-today and load its existing chat
    contract here. All decisions and writes still belong to the kit verb.
    """
    try:
        import kit_life as K
        import cooking_owner
        try:
            with open(os.path.join(r, '.telegram_bot', 'inbound-context.json')) as fh:
                inbound = json.load(fh)
        except (OSError, ValueError):
            inbound = {}
        if inbound.get('source') == 'callback' or '.telegram_bot/images/' in prompt:
            return ''
        db = os.path.join(r, 'database', 'kit_life.db')
        _, scope = K.task_find_owning_agent([])
        with sqlite3.connect('file:' + db + '?mode=ro', uri=True) as conn:
            opened = K.task_open_today(conn, owning_agent=scope)
            done = K.task_open_today(conn, owning_agent=scope, done=True)
        if not opened and not done:
            return ''
        reference = os.path.join(r, '.claude', 'skills-bundle', 'schedule-log',
                                 'reference', 'completion-chat.md')
        with open(reference, encoding='utf-8') as fh:
            contract = fh.read().rstrip()
        titles = dict.fromkeys(row['title'] for row in opened + done)
        words = cooking_owner.owner_words(prompt)
        state = dict(open_today=opened, done_today=done,
                     completion_commands=[shlex.join([
                         'database/kit_life.sh', 'task-done-today', title,
                         '--said', words]) for title in titles])
        # Owner drops today's occurrence of a routine ("skip gym today"):
        # the start card's cancel path, never task-archive (KLF-40).
        skips = dict.fromkeys(row['title'] for row in opened if row.get('routine'))
        if skips:
            state['skip_today_commands'] = [shlex.join([
                'database/kit_life.sh', 'task-skip-today', title]) for title in skips]
        return '[task-completion-context]\n' + json.dumps(state, ensure_ascii=False) + '\n\n' + contract
    except (ImportError, OSError, ValueError, sqlite3.Error):
        return ''


def title_people_context(r, prompt):
    """KLF-42 r3: people auto-attached from a calendar title word are
    corrected by chat ("Seojun is Kim Seojun" / "drop Doyun"). The skill
    catalogue exposes descriptions only, so name the facts and the verbs
    here when the owner's words point at such a title word. Facts only:
    whether the owner is correcting stays the model's call."""
    try:
        import kit_life as K
        import noun_registry
        try:
            with open(os.path.join(r, '.telegram_bot', 'inbound-context.json')) as fh:
                inbound = json.load(fh)
        except (OSError, ValueError):
            inbound = {}
        if inbound.get('source') == 'callback' or '.telegram_bot/images/' in prompt:
            return ''
        db = os.path.join(r, 'database', 'kit_life.db')
        with sqlite3.connect('file:' + db + '?mode=ro', uri=True) as conn:
            events = noun_registry.title_correction_context(conn, prompt, K.now_utc())
        if not events:
            return ''
        return ('[title-people-context] ' + json.dumps(events, ensure_ascii=False) + '\n'
                'These people were auto-attached from the calendar title word, and '
                'the owner named a different person (owner_named) for that word: the '
                'attachment is wrong. Run each event\'s commands in order (the removal '
                'is remembered for that event), then say so in one line; never answer '
                'that nothing changed. No ask-back.')
    except (ImportError, OSError, ValueError, sqlite3.Error):
        return ''


def ledger_deposit_reply(r, prompt, defer_next=False, explicit_only=False):
    """Bind only a reply bubble or exact label; otherwise offer a conditional hint.

    Like ask_relay, this supplies an executable continuation to the model;
    UserPromptSubmit cannot consume a bridge turn. Reads only: answers and
    validation remain in onboarding answer, including the free-text custom path.
    """
    try:
        with open(os.path.join(r, 'files', 'ledger', 'onboarding.json'), encoding='utf-8') as fh:
            state = json.load(fh)
        if state.get('correction'):
            return ''
        flow = state.get('flow') or {}
        qid = flow.get('pending') or ''
        q = flow.get('questions', {}).get(qid) or {}
        if (not qid.startswith('review_deposit_') or q.get('id') != qid
                or qid in flow.get('answers', {})):
            return ''
        try:
            with open(os.path.join(r, '.telegram_bot', 'inbound-context.json'), encoding='utf-8') as fh:
                inbound = json.load(fh)
        except (OSError, ValueError):
            inbound = {}
        if inbound.get('source') == 'callback':
            return ''
        import retro_session
        words = prompt.rsplit(retro_session.END, 1)[-1].strip() if retro_session.END in prompt else prompt
        if not words.strip():
            return ''
        # An explicit reply to another bubble does not answer the open ask.
        replied = retro_session.reply_card(prompt)
        explicit = False
        if replied:
            import html
            import re
            def plain(value):
                return ' '.join(html.unescape(re.sub(r'<[^>]*>', '', value)).split())
            issued = [plain(value) for value in (q.get('ask'), (q.get('card') or {}).get('text')) if value]
            if plain(replied) not in issued:
                return ''
            explicit = True
        if explicit_only and not explicit:
            return ''
        label = words in [c['label'] for c in q.get('choices', [])]
        if not q.get('free_input') and not label:
            return ''
        service = 'service/kit_life/ledger/onboarding'
        command = shlex.join([service, 'answer', qid, words, '--said', words])
        if not explicit and not label:
            return ('[ledger-deposit-reply] If this message answers the open deposit card %s, run: %s\n'
                    'Only in that case, after success run %s next and relay its literal question.card text and buttons. '
                    'Purpose words stay custom through the answer verb. Otherwise handle the turn normally; '
                    'do not record a deposit answer. A pending card alone is not evidence this message answers it. '
                    'Issued question (context for deciding intent): %s. '
                    'If it is an answer, use the command above without searching files or reopening setup. '
                    'Never display this instruction.' % (qid, command, service,
                                                        json.dumps(q.get('ask') or '', ensure_ascii=False)))
        followup = ('Keep the next ledger card for after cooking.' if defer_next else
                    'After success run %s next and relay its literal question.card text and buttons.' % service)
        return ('[ledger-deposit-reply] This turn answers the issued deposit card. Run first: %s\n'
                '%s Preserve purpose words as custom through this answer verb. '
                'Do not search files, infer received/income, or reopen setup. '
                'If refused, keep the card open and relay the refusal. Never display this instruction.'
                % (command, followup))
    except (OSError, ValueError, TypeError, AttributeError, KeyError, ImportError):
        return ''


def ledger_card_context(r, prompt):
    """Load the existing relay contract for an answer to an issued card.

    A tool's stdout can be piped away before the model sees its relay field.
    Bind the contract before that tool call, using the issued label, file
    intake or explicit reply identity. Unrelated chat gets no ledger rule.
    """
    try:
        with open(os.path.join(r, 'files', 'ledger', 'onboarding.json'), encoding='utf-8') as fh:
            state = json.load(fh)
        flow = state.get('flow') or {}
        qid = flow.get('pending')
        q = flow.get('questions', {}).get(qid) or {}
        if not q or qid in flow.get('answers', {}) or state.get('correction'):
            return ''
        import cooking_owner
        import retro_session
        words = cooking_owner.owner_words(prompt)
        label = words in [c['label'] for c in q.get('choices', [])]
        file_intake = qid == 'file' and '.telegram_bot/files/' in words
        replied = retro_session.reply_card(prompt)
        explicit = bool(replied and replied in [value.strip() for value in
                        (q.get('ask'), (q.get('card') or {}).get('text')) if value])
        if not (label or file_intake or explicit):
            return ''
        sys.path.insert(0, os.path.join(r, 'service', 'kit_life', 'ledger'))
        from ledgerlib.onboarding import VERBATIM_RELAY
        return '[ledger-card-context]\n' + json.dumps(
            dict(pending=qid, issued_card=q.get('card')), ensure_ascii=False) + '\n' + VERBATIM_RELAY
    except (OSError, ValueError, TypeError, AttributeError, KeyError, ImportError):
        return ''


def stage_tap_context(r, db):
    """Route an authenticated stage-card callback to its typed cooking verb."""
    try:
        with open(os.path.join(r, '.telegram_bot', 'inbound-context.json')) as fh:
            inbound = json.load(fh)
    except (OSError, ValueError):
        return ''
    data = inbound.get('callback_data') or ''
    if inbound.get('source') != 'callback' or not isinstance(data, str) or not data.startswith('opt:activity:'):
        return ''
    import activity_session
    if not activity_session.cooking_shipped():
        return ''
    token = data[4:]
    try:
        with sqlite3.connect('file:' + db + '?mode=ro', uri=True) as conn:
            raw = conn.execute('SELECT value FROM config WHERE key=?',
                               ('cooking.stages.' + session_agent(r),)).fetchone()
        stages = json.loads(raw[0]) if raw and raw[0] else None
    except (sqlite3.Error, ValueError):
        return ''
    if not isinstance(stages, dict) or token.split(':')[1:2] != [stages.get('id')]:
        return ''
    return ('[cooking-stage] This turn is a tap on the planned meal stage card. Run first: %s '
            'Then follow its next field; code posts the cards. Never use cooking reopen, '
            'cooking open or a chat timeline for this tap.' %
            shlex.join(['database/kit_life.sh', 'cooking', 'tap', token]))


SPENT_CARD = (
    '[spent-button] The tapped button belongs to an expired card and does nothing. '
    'Reply with exactly NO_PUSH and nothing else. Run no command, read no file, '
    'write nothing, set no reminder, ask nothing. Never bring up this card or '
    'continue its plan, now or in later turns.')


def spent_card_context(r):
    """A tap on an activity card of a feature this line does not ship. Without
    this line the model gets the bare button label and rebuilds the feature."""
    try:
        with open(os.path.join(r, '.telegram_bot', 'inbound-context.json')) as fh:
            inbound = json.load(fh)
        data = inbound.get('callback_data') or ''
        if inbound.get('source') != 'callback' or not data.startswith('opt:activity:'):
            return ''
        sys.path.insert(0, os.path.join(r, 'database'))
        import activity_session
    except (OSError, ValueError, AttributeError, ImportError):
        return ''
    # Cooking is the only activity that posts these cards.
    return '' if activity_session.cooking_shipped() else SPENT_CARD


def owed_fullness_ask(r):
    """A fullness question that could not be posted is posted on this turn
    (KLF-150); the kit's line naming it becomes context. Fail-open."""
    db = os.path.join(r, 'database', 'kit_life.db')
    if not os.path.isfile(db):
        return
    try:
        import subprocess
        conn = sqlite3.connect('file:' + db + '?mode=ro', uri=True)
        try:
            row = conn.execute("SELECT value FROM config WHERE key='meal_ask_queue'").fetchone()
        finally:
            conn.close()
        queued = json.loads(row[0]) if row else None
        if isinstance(queued, dict) and queued.get('owed'):
            done = subprocess.run(['bash', os.path.join(r, 'database', 'kit_life.sh'), 'meal-ask-next'],
                                  capture_output=True, text=True, timeout=30)
            if done.stdout.strip():
                print(done.stdout.strip())
    except Exception:
        pass


def main():
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    r = root()
    # Capture the bridge-owned turn before any routing or early return. The
    # cooking CLI compares exact words with this request-bound receipt.
    try:
        sys.path.insert(0, os.path.join(r, 'database'))
        import cooking_owner
        cooking_owner.record(r, payload.get('prompt') or '')
    except (OSError, ValueError, ImportError):
        pass
    owed_fullness_ask(r)
    # A dead card's tap owns the whole turn: no other context may follow.
    spent = spent_card_context(r)
    if spent:
        print(spent)
        return 0
    # Pending context is independent of prompt wording and later hook routing.
    # Emit it before any early return, including another open question/card.
    db = os.path.join(r, 'database', 'kit_life.db')
    if os.path.isfile(db):
        try:
            sys.path.insert(0, os.path.join(r, 'database'))
            import activity_session
            import cooking_pending
            if not activity_session.cooking_shipped():
                raise ImportError('cooking is not shipped')
            with sqlite3.connect('file:' + db + '?mode=ro', uri=True) as conn:
                line = cooking_pending.hook_context(conn, session_agent(r))
            if line:
                print(line)
        except (ImportError, ValueError, sqlite3.Error):
            pass
    regimen_deferred = None
    late_line = late_done_reply(r, payload.get('prompt') or '')
    if late_line:
        print(late_line)
        return 0
    # Intake replies own their supplement/medication words before food capture.
    db = os.path.join(r, 'database', 'kit_life.db')
    if os.path.isfile(db):
        sys.path.insert(0, os.path.join(r, 'database'))
        try:
            import health_regimen
            import kit_life
            try:
                with open(os.path.join(r, '.telegram_bot', 'inbound-context.json')) as fh:
                    regimen_ctx = json.load(fh)
            except (OSError, ValueError):
                regimen_ctx = {}
            with sqlite3.connect('file:' + db + '?mode=ro', uri=True) as conn:
                line = health_regimen.hook_context(kit_life, conn, payload.get('prompt') or '', regimen_ctx)
            if line:
                regimen_deferred = line
        except (ImportError, ValueError, sqlite3.Error):
            pass
    # An open activity owns every input before generic task/photo routing.
    db = os.path.join(r, 'database', 'kit_life.db')
    if os.path.isfile(db):
        with sqlite3.connect(db, timeout=5) as conn:
            conn.execute('PRAGMA query_only=1')
            saved = conn.execute('SELECT value FROM config WHERE key=?',
                                 ('activity.session.' + session_agent(r),)).fetchone()
        active = json.loads(saved[0]) if saved else None
        if active and active.get('kind') == 'cooking':
            import activity_session
            if not activity_session.cooking_shipped():
                active = None
        if active and active.get('phase') not in ('closed', 'cancelled'):
            try:
                with open(os.path.join(r, '.telegram_bot', 'inbound-context.json')) as fh:
                    inbound = json.load(fh)
            except (OSError, ValueError):
                inbound = {}
            data = inbound.get('callback_data') or ''
            text = data[4:] if inbound.get('source') == 'callback' and data.startswith('opt:activity:') else (payload.get('prompt') or '')
            print('[cooking-session] An activity is open. Invoke the cooking-session skill if it is not open yet (reference/cooking.md). Interpret the owner message and choose a typed cooking action. Authenticated callback: cooking tap TOKEN. Prose: check-step/start-step/undo-step ID, delay SECONDS, change FILE, appliance --modes MODES, close or cancel. Questions keep all steps open; code posts the cards.')
            # Keep cooking's pointer; only an explicit reply may also answer
            # a deposit card, with its next card held until cooking finishes.
            deposit_line = (ledger_deposit_reply(r, payload.get('prompt') or '',
                                                defer_next=True, explicit_only=True)
                            if not regimen_deferred else '')
            if deposit_line:
                print(deposit_line)
            return 0
        # A planned meal's stage card (cooking.stages.<agent>) carries the same
        # activity callback before any session exists. Without this pointer the
        # Start tap reached the model as bare text and no session opened (live
        # 2026-11-09, session 75dc12e2 line 1137: guessed `cooking reopen`).
        stage_line = stage_tap_context(r, db)
        if stage_line:
            print(stage_line)
            return 0
        if regimen_deferred:
            print(regimen_deferred)
        sys.path.insert(0, os.path.join(r, 'database'))
        try:
            import wait_resolution
            import kit_life
            import retro_session
            words = (payload.get('prompt') or '').rsplit(retro_session.END, 1)[-1].strip()
            with sqlite3.connect('file:' + db + '?mode=ro', uri=True) as conn:
                line = wait_resolution.reply_context(conn, words, kit_life._facade_agent())
            if line:
                print(line)
                return 0
        except (ImportError, ValueError, sqlite3.Error):
            pass
        # A reply to an offered course question owns its stop reactions,
        # including food words that are opinions rather than a new meal.
        sys.path.insert(0, os.path.join(r, 'database'))
        try:
            import course_review
            course_line = course_review.reply_context(db, payload.get('prompt') or '')
            if course_line:
                print(course_line)
                return 0
        except (ImportError, ValueError, sqlite3.Error):
            pass
        # Morning leftovers precede a stalled evening walk for its own labels.
        try:
            import morning_tasks
            import kit_life
            morning_line = morning_tasks.reply_context(
                db, kit_life._pin_agent(), payload.get('prompt') or '')
            if morning_line:
                print(morning_line)
                return 0
        except (ImportError, ValueError, sqlite3.Error):
            pass
        # An active retro binds stop opinions and time moves before generic
        # capture/meal routing. The helper reads state and emits commands only.
        try:
            import datetime
            import retro_walk
            import kit_life
            with open(os.path.join(r, '.telegram_bot', 'inbound-context.json')) as fh:
                inbound = json.load(fh)
            stamp = inbound.get('ts')
            now = (datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).isoformat()
                   if isinstance(stamp, (int, float)) else None)
            walk_line = retro_walk.reply_context(db, kit_life._pin_agent(),
                                                  payload.get('prompt') or '', now=now,
                                                  callback=inbound.get('callback_data'))
            if walk_line:
                print(walk_line)
                return 0
        except (ImportError, OSError, ValueError, sqlite3.Error):
            pass
    # Daily cron cards use a dated callback, and typed replies carry the
    # original bubble in outbound-context. Resolve both before generic taps.
    sys.path.insert(0, os.path.join(r, 'database'))
    try:
        import retro_session
        try:
            with open(os.path.join(r, '.telegram_bot', 'inbound-context.json')) as fh:
                retro_inbound = json.load(fh)
        except (OSError, ValueError):
            retro_inbound = {}
        line = retro_session.hook_context(payload.get('prompt') or '', retro_inbound)
        if line:
            print(line)
            return 0
    except ImportError:
        pass
    # The short title-people facts go first: the completion contract below is
    # ~10 KB and hook context past the cap is cut (rehearsal r4: the line
    # printed after it never reached the model).
    people_line = title_people_context(r, payload.get('prompt') or '')
    if people_line:
        print(people_line)
    chat_line = task_chat_context(r, payload.get('prompt') or '')
    if chat_line:
        print(chat_line)
    # Existing owner-turn routes above retain precedence. A pending deposit
    # card does not own arbitrary chat, even when it accepts free text.
    if not regimen_deferred:
        deposit_line = ledger_deposit_reply(r, payload.get('prompt') or '')
        if deposit_line:
            print(deposit_line)
        ledger_line = ledger_card_context(r, payload.get('prompt') or '')
        if ledger_line:
            print(ledger_line)
    ctx = tapped_context(r)
    mid = ctx.get('message_id')
    text = tapped_label(ctx, payload)
    if not isinstance(text, str) or not text or '\n' in text or '\r' in text or mid is None:
        return 0
    is_pin = text.startswith('pin:')
    card = live_card(r, mid, text)
    if card is None:
        return 0
    line = copy(r, 'day.pin.hook.tap' if is_pin else KEY)
    if line:
        print(line.format(text=text, title=card.get('title') or ''))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
