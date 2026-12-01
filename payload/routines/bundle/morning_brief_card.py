#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Morning brief weather card generator (DGN-660 card-block design system).

Fetches weather + air quality through weather_sources (Open-Meteo, MET, search, cache) and
renders the DGN-376/DGN-660 reference weather look via the framework-canonical
card_blocks primitive:

  * card_blocks.py     -- R7 card blocks + R8 RCT gate (Chrome two-pass render)
  * card_blocks_demo   -- the locked reference weather consumer (WeatherHeroCard
                          / PmCard / TimelineCard). We reuse these domain card
                          classes verbatim and only swap the HARDCODED sample
                          data for a shared live lookup.
  * design_tokens.py   -- brand palette + air-quality grade-* scale + fonts

Design compliance: zero hardcoded hex here. Colors come from the card_blocks
CARD_LIGHT palette (which is derived from the design_tokens card-light theme +
GRADE_LIGHT scale). Air-quality bands and grade slots come from the demo's
pm10_grade / pm25_grade (official Korean PM bands). RCT (phone) width/aspect/
byte budget is enforced by CardStack.save().

Usage:
    morning_brief_card.py --output <path> [--lat <lat> --lon <lon>]
    morning_brief_card.py --output <path>  # defaults to Seoul coords

Exit codes:
    0  success -- PNG written to --output path
    1  fatal error (missing dep, network failure, render error) -- caller keeps
       the text briefing as fallback so the brief never breaks.
"""

def _ct(_key, _c={}):
    """Shipped owner text / recognition vocab: database/code_text.json
    (code stays ASCII; a missing file or key raises, never blank copy)."""
    if not _c:
        import json as _j, os as _o
        _d = _o.path.dirname(_o.path.abspath(__file__))
        while True:
            _p = next((_x for _x in (_o.path.join(_d, 'code_text.json'),
                                     _o.path.join(_d, 'database', 'code_text.json'))
                       if _o.path.isfile(_x)), None)
            if _p:
                break
            _n = _o.path.dirname(_d)
            if _n == _d:
                raise FileNotFoundError('code_text.json')
            _d = _n
        with open(_p, encoding='utf-8') as _f:
            _c.update(_j.load(_f))
    return _c[_key]


import sys
import os
import argparse
import datetime
import json
import html
import signal

# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------
_parser = argparse.ArgumentParser(description='Morning brief weather card renderer')
_parser.add_argument('--output', required=True, help='Output PNG path (required)')
_parser.add_argument('--data', help='Shared resolver JSON from morning-brief.sh (no refetch)')
_parser.add_argument('--lat', type=float, default=37.5665, help='Latitude (default: Seoul)')
_parser.add_argument('--lon', type=float, default=126.9780, help='Longitude (default: Seoul)')
_args = _parser.parse_args()

LAT = _args.lat
LON = _args.lon
OUT_PATH = _args.output

# ---------------------------------------------------------------------------
# Load the framework-canonical card primitive + reference weather consumer.
# This script sits in routines/bundle/, so routines/lib/ is a sibling. We walk
# up to find routines/lib and add it to sys.path, then import card_blocks and
# the demo consumer by name (no package install assumed). We NEVER edit either
# module -- they are framework canon; we consume them.
# ---------------------------------------------------------------------------
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def _find_lib_dir():
    parent = _SCRIPT_DIR
    for _ in range(6):
        cand = os.path.join(parent, 'routines', 'lib')
        if os.path.isfile(os.path.join(cand, 'card_blocks.py')):
            return cand
        nxt = os.path.dirname(parent)
        if nxt == parent:
            break
        parent = nxt
    raise ImportError('routines/lib (card_blocks.py) not found from %s' % _SCRIPT_DIR)


_LIB_DIR = _find_lib_dir()
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)

from card_blocks import CardStack, QuoteCard, Row, RCT, LAYOUT          # noqa: E402
from card_blocks_demo import (                              # noqa: E402
    WeatherHeroCard, PmCard, TimelineCard, pm10_grade, pm25_grade,
)

# ---------------------------------------------------------------------------
# WMO weather code -> (display text, card_blocks icon name)
# Display text is Korean (user-facing content). Icon names are the bounded
# card_blocks ICONS vocabulary: sun/few/cloudy/overcast/rain/shower/drizzle/
# snow/thunder/fog/unknown.
# ---------------------------------------------------------------------------
WMO_KO = {
    0:  (_ct('routines/bundle/morning_brief_card.py#01'),        'sun'),
    1:  (_ct('routines/bundle/morning_brief_card.py#02'), 'few'),
    2:  (_ct('routines/bundle/morning_brief_card.py#03'), 'cloudy'),
    3:  (_ct('routines/bundle/morning_brief_card.py#04'),        'overcast'),
    45: (_ct('routines/bundle/morning_brief_card.py#05'),        'fog'),
    48: (_ct('routines/bundle/morning_brief_card.py#06'),        'fog'),
    51: (_ct('routines/bundle/morning_brief_card.py#07'),  'drizzle'),
    53: (_ct('routines/bundle/morning_brief_card.py#08'),  'drizzle'),
    55: (_ct('routines/bundle/morning_brief_card.py#09'),  'drizzle'),
    61: (_ct('routines/bundle/morning_brief_card.py#10'),              'rain'),
    63: (_ct('routines/bundle/morning_brief_card.py#11'),              'rain'),
    65: (_ct('routines/bundle/morning_brief_card.py#12'), 'rain'),
    71: (_ct('routines/bundle/morning_brief_card.py#13'),              'snow'),
    73: (_ct('routines/bundle/morning_brief_card.py#14'),              'snow'),
    75: (_ct('routines/bundle/morning_brief_card.py#15'), 'snow'),
    80: (_ct('routines/bundle/morning_brief_card.py#16'),  'shower'),
    81: (_ct('routines/bundle/morning_brief_card.py#17'),  'shower'),
    82: (_ct('routines/bundle/morning_brief_card.py#18'), 'shower'),
    95: (_ct('routines/bundle/morning_brief_card.py#19'),       'thunder'),
    96: (_ct('routines/bundle/morning_brief_card.py#20'), 'thunder'),
    99: (_ct('routines/bundle/morning_brief_card.py#21'), 'thunder'),
}


def wmo_info(code):
    """Return (display_text, icon_name) for a WMO weather code."""
    return WMO_KO.get(code, ('', 'unknown') if code is None else (_ct('routines/bundle/morning_brief_card.py#f1').format(code), 'unknown'))


# Fetch/cache decisions live in one module, shared with the text view.
from weather_sources import load_brief_data, source_label  # noqa: E402


TARGET_HOURS = [6, 9, 12, 15, 18, 21]


def _fmt_hour(h):
    """Format hour as '6AM' / '12PM' / '3PM' style."""
    if h < 12:
        return f"{h}AM"
    elif h == 12:
        return "12PM"
    else:
        return f"{h - 12}PM"


def _slot_index(times, target_h):
    for i, t in enumerate(times):
        if int(t[11:13]) == target_h:
            return i
    return None


def parse_weather(data):
    cur = data['current']
    daily = data['daily']
    hourly = data['hourly']

    temp_now = cur['temperature_2m']
    feels_like = cur.get('apparent_temperature')
    code_now = cur.get('weather_code')
    temp_max = daily['temperature_2m_max'][0]
    temp_min = daily['temperature_2m_min'][0]

    times = hourly['time']
    slots = []
    for target_h in TARGET_HOURS:
        idx = _slot_index(times, target_h)
        if idx is not None:
            slots.append({
                'time':   _fmt_hour(target_h),
                'temp':   hourly['temperature_2m'][idx],
                'code':   hourly.get('weather_code', [None] * len(times))[idx],
                'precip': hourly['precipitation_probability'][idx],
            })

    return {
        'temp_now':   temp_now,
        'feels_like': feels_like,
        'code_now':   code_now,
        'temp_max':   temp_max,
        'temp_min':   temp_min,
        'slots':      slots,
    }


def parse_air_quality(aq_data):
    current = aq_data.get('current', {})
    pm10_now = current['pm10']
    pm25_now = current['pm2_5']

    hourly = aq_data.get('hourly', {})
    times_h = hourly.get('time', [])
    pm10_h = hourly.get('pm10', [])
    pm25_h = hourly.get('pm2_5', [])

    slots = []
    for target_h in TARGET_HOURS:
        idx = _slot_index(times_h, target_h)
        if idx is not None:
            if idx >= len(pm10_h) or idx >= len(pm25_h):
                continue
            pm10_val, pm25_val = pm10_h[idx], pm25_h[idx]
            if pm10_val is None or pm25_val is None:
                continue
            slots.append({
                'time': f"{target_h:02d}:00",
                'pm10': pm10_val,
                'pm25': pm25_val,
            })

    return {
        'pm10_now': pm10_now,
        'pm25_now': pm25_now,
        'slots':    slots,
    }


# ---------------------------------------------------------------------------
# Daily quote (date-cycled). The pool is data, not code: the shipped verified
# file routines/bundle/i18n/brief_quotes.json + the instance-owned
# files/brief/quotes.local.json (kit_life.sh brief-quote-add). brief_quotes
# owns loading, merge and rotation; a broken local file is ignored there.
# ---------------------------------------------------------------------------
import brief_quotes  # noqa: E402

# Last resort only if the shipped pool itself cannot be read (a kit bug); the
# card keeps its layout instead of failing the whole render.
FALLBACK_QUOTE = (_ct('routines/bundle/morning_brief_card.py#22'), _ct('routines/bundle/morning_brief_card.py#23'))


def get_quote(today=None):
    root = os.environ.get('AGENT_ROOT', os.path.dirname(os.path.dirname(_SCRIPT_DIR)))
    try:
        return brief_quotes.get_quote(today or datetime.date.today(), root)
    except (OSError, ValueError, KeyError, ZeroDivisionError) as error:
        sys.stderr.write(f'[brief] weather card: quote pool unreadable ({error}); fallback quote\n')
        return FALLBACK_QUOTE


# ---------------------------------------------------------------------------
# Korean weekday abbreviations for the card header (user-facing content)
# ---------------------------------------------------------------------------
WDAY_KO = [_ct('routines/bundle/morning_brief_card.py#24'), _ct('routines/bundle/morning_brief_card.py#25'), _ct('routines/bundle/morning_brief_card.py#26'), _ct('routines/bundle/morning_brief_card.py#27'), _ct('routines/bundle/morning_brief_card.py#28'), _ct('routines/bundle/morning_brief_card.py#29'), _ct('routines/bundle/morning_brief_card.py#30')]


def build_card_data(weather, aq):
    """Assemble the card_blocks_demo SAMPLE-shaped dict from live data."""
    today = datetime.date.today()
    wday = WDAY_KO[today.weekday()]
    date_str = f"{today.year}.{today.month:02d}.{today.day:02d} ({wday})"

    condition, hero_icon = wmo_info(weather['code_now'])

    # Keep every available weather slot. The reference timeline needs a
    # probability number, so the adapter below blanks only unsupported fields.
    w_slots = [s for s in weather['slots'] if s['temp'] is not None][:6]
    by_hour = {int(s['time'][:2]): s for s in aq['slots']}
    a_slots = []
    for s in w_slots:
        hour = int(s['time'].replace('AM', '').replace('PM', ''))
        if 'PM' in s['time'] and hour != 12:
            hour += 12
        if hour in by_hour:
            a_slots.append(by_hour[hour])
    slots = []
    for s in w_slots:
        _, icon = wmo_info(s['code'])
        precip = int(s['precip']) if s['precip'] is not None else None
        slots.append((s['time'], f"{s['temp']:.0f}°", icon, precip))

    # Current-only agent observations must not be made into hourly forecasts.
    # Only show timeline PM bars when each weather slot has a matching AQ hour.
    complete_aq = len(a_slots) == len(w_slots)
    pm25_series = [round(s['pm25']) for s in a_slots] if complete_aq else []
    pm10_series = [round(s['pm10']) for s in a_slots] if complete_aq else []

    quote_text, quote_author = get_quote()

    # PM cards: the demo PmCard shows a max / min pair with grade tags. Use the
    # day's slot extrema so the card conveys the range, matching the reference.
    pm25_vals = [round(s['pm25']) for s in aq['slots']] or [round(aq['pm25_now'])]
    pm10_vals = [round(s['pm10']) for s in aq['slots']] or [round(aq['pm10_now'])]

    return {
        "city": _ct('routines/bundle/morning_brief_card.py#31'),
        "date": date_str,
        "temp": f"{weather['temp_now']:.0f}°",
        "icon": hero_icon,
        "condition": condition,
        "feels": (_ct('routines/bundle/morning_brief_card.py#f2').format(weather['feels_like'])
                  if weather['feels_like'] is not None else ""),
        "hi": f"{weather['temp_max']:.0f}°",
        "lo": f"{weather['temp_min']:.0f}°",
        "pm25": {"label": _ct('routines/bundle/morning_brief_card.py#32'), "tag": "PM2.5",
                 "max": max(pm25_vals), "min": min(pm25_vals)},
        "pm10": {"label": _ct('routines/bundle/morning_brief_card.py#33'), "tag": "PM10",
                 "max": max(pm10_vals), "min": min(pm10_vals)},
        "slots": slots,
        "pm25_series": pm25_series,
        "pm10_series": pm10_series,
        "quote": quote_text,
        "quote_author": quote_author,
    }


class PartialTimelineCard(TimelineCard):
    """Reference layout, with absent numeric fields left blank, never zero.

    The canonical consumer only accepts integer probabilities and complete PM
    series. Adapt those two missing-field cases without changing its layout.
    With complete provider data we use TimelineCard itself, byte for byte.
    """
    def __init__(self, title, slots, pm25_series, pm10_series):
        slots = [(hour, temp, icon, -1 if precip is None else precip)
                 for hour, temp, icon, precip in slots]
        super().__init__(title, slots, pm25_series, pm10_series)

    def _bar_row(self, palette, label, series, grade_fn, floor, threshold):
        if not series:
            return ''
        return super()._bar_row(palette, label, series, grade_fn, floor, threshold)

    def inner_html(self, palette):
        return super().inner_html(palette).replace('>-1%</span>', '></span>')


class PartialForecastStack(CardStack):
    """Keep the reference cards when a source lacks hourly weather or PM.

    Anchor the unchanged quote at the portrait budget's minimum height so
    missing hourly data does not cause the R8 gate to reject the entire card.
    Complete forecasts use the unmodified CardStack and reference timeline.
    """
    def html(self):
        minimum = int(self.width / RCT['aspect_max']) + LAYOUT['stack_pad']
        extra = ('<style>.stack { min-height: %dpx; } '
                 '.stack > .qc { margin-top: auto; }</style>' % minimum)
        return super().html().replace('</head>', extra + '</head>')


def build_stack(data):
    """Assemble the reference weather stack from live data. Card classes and
    palette come from the framework canon (never edited here)."""
    complete_timeline = data['slots'] and data['pm25_series'] and data['pm10_series']
    stack = CardStack() if complete_timeline else PartialForecastStack()
    stack.add(WeatherHeroCard(data))
    stack.add(Row(PmCard(data["pm25"], pm25_grade),
                  PmCard(data["pm10"], pm10_grade)))
    if data["slots"]:
        cls = (PartialTimelineCard if any(s[3] is None for s in data['slots'])
               or not data['pm25_series'] or not data['pm10_series'] else TimelineCard)
        stack.add(cls(_ct('routines/bundle/morning_brief_card.py#34'), data["slots"],
                      data["pm25_series"], data["pm10_series"]))
    stack.add(QuoteCard(data["quote"], data["quote_author"]))
    return stack


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    if _args.data:
        with open(_args.data, encoding='utf-8') as file:
            resolved = json.load(file)
    else:
        root = os.environ.get('AGENT_ROOT', os.path.dirname(os.path.dirname(_SCRIPT_DIR)))
        offset = int(os.environ.get('AGENT_TZ_OFFSET_HOURS', '9'))
        resolved = load_brief_data(LAT, LON, root, offset)
    # The shared live chain has a 103s ceiling. Bound the whole render as
    # well (including both Chrome passes), leaving room within the brief's
    # ~150s window even when the native renderer's per-pass timeout is longer.
    def render_timeout(signum, frame):
        raise TimeoutError('weather card render deadline exceeded (30s)')
    signal.signal(signal.SIGALRM, render_timeout)
    signal.alarm(30)
    weather_raw, aq_raw = resolved.get('weather'), resolved.get('air_quality')
    if not weather_raw or not aq_raw:
        sys.stderr.write('[brief] weather card: weather/air quality unavailable; keeping text fallback\n')
        sys.exit(1)
    try:
        weather = parse_weather(weather_raw)
        aq = parse_air_quality(aq_raw)
        data = build_card_data(weather, aq)
    except (KeyError, ValueError, TypeError, IndexError) as error:
        sys.stderr.write(f'[brief] weather card: incompatible cache ({error}); keeping text fallback\n')
        sys.exit(1)

    metadata = resolved.get('meta', {})
    # Preserve the existing cache wording. A cached family never overwrites a
    # fresh family; use the oldest cached timestamp when only one is stale.
    cached_stamps = [m.get('cached_at', '') for m in metadata.values() if m.get('tier') == 'cache']
    if cached_stamps:
        cached_at = min(cached_stamps)
        try:
            stamp = datetime.datetime.strptime(cached_at, '%Y-%m-%dT%H:%M:%SZ')
            ts_label = stamp.replace(tzinfo=datetime.timezone.utc).astimezone().strftime('%m/%d %H:%M')
        except ValueError:
            ts_label = cached_at
        data['city'] += _ct('routines/bundle/morning_brief_card.py#f3').format(ts_label)
    sources = list(dict.fromkeys(m['source'] for m in metadata.values()
                                if m.get('tier') == 'agent-search'))
    if sources:
        # Reuse the hero's existing supporting-text field so a long source
        # cannot push the date outside the header. No primitive changes.
        label = source_label(', '.join(sources), resolved.get('source_label_template', ''))
        if label:
            data['feels'] += ('<br>' if data['feels'] else '') + html.escape(label)
    sys.stderr.write('[brief] weather card: rendering (card_blocks)\n')
    report = build_stack(data).save(OUT_PATH)
    sys.stderr.write(f'[brief] weather card: {report}\n')
    signal.alarm(0)
    print(OUT_PATH)
