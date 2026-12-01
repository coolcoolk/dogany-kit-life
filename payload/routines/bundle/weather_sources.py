#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared morning weather chain; Open-Meteo-shaped payloads for both views.

MET Norway mapping: https://docs.api.met.no/doc/ForecastJSON.html
MET data: Norwegian Meteorological Institute, CC BY 4.0.
Network calls have process deadlines (including DNS); one web-search CLI call
serves all failed families. No retries: 3 * 6s + 85s <= 103s before rendering.
Cache timestamps are per family so a fresh AQ result cannot freshen old weather.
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

import datetime as dt
import json
import importlib.util
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

# UI-GATE pending owner wording. The sole tier-4 display template in both views.
SEARCH_SOURCE_LABEL_KEY = 'brief.weather.search_source'
USER_AGENT = 'dogany-kit-life-morning-brief/1.0 (+https://github.com/coolcoolk/dogany-kit-life-canonical)'
HTTP_DEADLINE = 6
SEARCH_DEADLINE = 85
WMO_CODES = {0, 1, 2, 3, 45, 48, 51, 53, 55, 56, 57, 61, 63, 65, 66, 67,
             71, 73, 75, 77, 80, 81, 82, 85, 86, 95, 96, 99}


def log(message):
    print('[brief] ' + message, file=sys.stderr, flush=True)


def error_summary(error):
    if isinstance(error, subprocess.TimeoutExpired):
        return f'deadline exceeded ({error.timeout}s)'
    if isinstance(error, subprocess.CalledProcessError):
        return f'process exited {error.returncode}'
    return f'{type(error).__name__}: {error}'


def number(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('missing/non-numeric value')
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError('value out of range')
    return value


def local_now(offset):
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=offset)))


def symbol_code(symbol):
    base = symbol.rsplit('_', 1)[0] if '_' in symbol else symbol
    if 'thunder' in base:
        return 95
    if 'snow' in base or 'sleet' in base:
        return 75 if base.startswith('heavy') else 71
    if 'rain' in base:
        if 'showers' in base:
            return 82 if base.startswith('heavy') else 80
        return 65 if base.startswith('heavy') else 61
    return {'clearsky': 0, 'fair': 1, 'partlycloudy': 2,
            'cloudy': 3, 'fog': 45}.get(base)


def map_met(payload, now):
    """Keep today's local points only. Unsupported probability/feels stay null.

    Locationforecast outside the Nordic region often has no probability of
    precipitation. Amount (mm) must NEVER be relabelled as probability (%).
    Daily extrema are extrema of the available forecast points for today.
    """
    points = []
    for item in payload['properties']['timeseries']:
        when = dt.datetime.fromisoformat(item['time'].replace('Z', '+00:00')).astimezone(now.tzinfo)
        if when.date() != now.date():
            continue
        data = item['data']
        temp = number(data['instant']['details']['air_temperature'], -40, 50)
        period = data.get('next_1_hours', {})
        # A 6h/12h symbol is useful when the hourly one is absent. Its rainfall
        # amount/probability is NOT an hourly observation.
        symbol = next((data.get(window, {}).get('summary', {}).get('symbol_code')
                       for window in ('next_1_hours', 'next_6_hours', 'next_12_hours')
                       if data.get(window, {}).get('summary', {}).get('symbol_code')), '')
        code = symbol_code(symbol)
        prob = period.get('details', {}).get('probability_of_precipitation')
        if prob is not None:
            number(prob, 0, 100)
        points.append((when, temp, code, prob))
    if not points:
        raise ValueError('MET has no forecast for today')
    current = min(points, key=lambda p: abs((p[0] - now).total_seconds()))
    if abs((current[0] - now).total_seconds()) > 3 * 3600:
        raise ValueError('MET current forecast too far from now')
    return {'current': {'time': current[0].strftime('%Y-%m-%dT%H:%M'),
                        'temperature_2m': current[1], 'weather_code': current[2],
                        'apparent_temperature': None},
            'daily': {'time': [now.date().isoformat()],
                      'temperature_2m_max': [max(p[1] for p in points)],
                      'temperature_2m_min': [min(p[1] for p in points)]},
            'hourly': {'time': [p[0].strftime('%Y-%m-%dT%H:%M') for p in points],
                       'temperature_2m': [p[1] for p in points],
                       'weather_code': [p[2] for p in points],
                       'precipitation_probability': [p[3] for p in points]}}


def validate(raw, family, today, *, partial=False, legacy=False):
    if not isinstance(raw, dict):
        raise ValueError('expected object')
    cur = raw.get('current', {})
    hourly = raw.get('hourly', {})
    if not isinstance(cur, dict) or not isinstance(hourly, dict):
        raise ValueError('bad current/hourly object')
    times = hourly.get('time', [])
    if not isinstance(times, list):
        raise ValueError('bad hourly times')
    for stamp in times:
        when = dt.datetime.fromisoformat(stamp)
        if not legacy and when.date().isoformat() != today:
            raise ValueError('hourly data is not today')
    if cur.get('time') and not legacy and cur['time'][:10] != today:
        raise ValueError('current data is not today')
    if family == 'weather':
        if not legacy or cur or 'daily' in raw:
            number(cur.get('temperature_2m'), -40, 50)
            code = cur.get('weather_code')
            if (code is not None or not (partial or legacy)) and (isinstance(code, bool) or code not in WMO_CODES):
                raise ValueError('bad weather code')
            daily = raw.get('daily', {})
            if not isinstance(daily, dict):
                raise ValueError('bad daily object')
            if not legacy and daily.get('time') and daily['time'][0] != today:
                raise ValueError('daily data is not today')
            lo = number(daily.get('temperature_2m_min', [None])[0], -40, 50)
            hi = number(daily.get('temperature_2m_max', [None])[0], -40, 50)
            if lo > hi:
                raise ValueError('min exceeds max')
        ranges = {'temperature_2m': (-40, 50), 'precipitation_probability': (0, 100)}
        if legacy and not cur and not any(v is not None for v in hourly.get('temperature_2m', [])):
            raise ValueError('cache has no temperatures')
    else:
        number(cur.get('pm10'), 0, 2000)
        number(cur.get('pm2_5'), 0, 2000)
        ranges = {'pm10': (0, 2000), 'pm2_5': (0, 2000)}
    for field, bounds in ranges.items():
        values = hourly.get(field, [])
        if not isinstance(values, list):
            raise ValueError('bad hourly array: ' + field)
        if len(values) != len(times):
            raise ValueError('hourly array length mismatch: ' + field)
        for value in values:
            if value is not None:
                number(value, *bounds)
    if family == 'weather':
        codes = hourly.get('weather_code', [])
        if codes and len(codes) != len(times):
            raise ValueError('hourly code length mismatch')
        for code in codes:
            if code is not None and (isinstance(code, bool) or code not in WMO_CODES):
                raise ValueError('bad hourly weather code')
        feels = cur.get('apparent_temperature')
        if feels is not None:
            number(feels, -60, 65)
    return raw


def fetch_json(url):
    # A child is used solely to bound DNS, TLS and body reads, not just each
    # socket read. subprocess.run waits in the foreground and kills on timeout.
    run = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()),
                          '_http', url], capture_output=True, text=True,
                         timeout=HTTP_DEADLINE, check=True)
    return json.loads(run.stdout)


def read_source_template(root):
    """Use the brief's layered i18n lookup, with its old-framework fallback."""
    root = Path(root)
    lang = 'en'
    try:
        for line in (root / 'config' / 'agent.conf').read_text().splitlines():
            if line.startswith('AGENT_LANG='):
                lang = line.split('=', 1)[1].strip().strip("\"'") or 'en'
                break
    except OSError:
        pass
    lookup = root / 'routines' / 'lib' / 'i18n_lookup.py'
    for language in dict.fromkeys((lang, 'en')):
        if lookup.is_file():
            try:
                spec = importlib.util.spec_from_file_location('brief_i18n_lookup', lookup)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                value = module.merged_bundle(str(root), language).get(SEARCH_SOURCE_LABEL_KEY)
                if isinstance(value, str) and '{source}' in value:
                    return value
            except Exception:
                pass  # Same fail-open contract as morning-brief.sh i18n_get.
        merged = {}
        for path in (root / 'config' / 'i18n' / (language + '.json'),
                     root / 'service' / 'kit_life' / 'i18n' / (language + '.json')):
            try:
                merged.update(json.loads(path.read_text(encoding='utf-8')))
            except (OSError, ValueError, TypeError):
                pass
        value = merged.get(SEARCH_SOURCE_LABEL_KEY)
        if isinstance(value, str) and '{source}' in value:
            return value
    # A copied routine may not carry the instance's i18n yet. The shipped kit
    # service copy is the same default, without another hardcoded UI string.
    shipped = Path(__file__).resolve().parents[2] / 'service' / 'kit_life' / 'i18n' / 'en.json'
    try:
        return json.loads(shipped.read_text(encoding='utf-8'))[SEARCH_SOURCE_LABEL_KEY]
    except (OSError, ValueError, KeyError):
        return ''


def source_label(source, template):
    # Replace this token only; an owner's literal braces are not Python format.
    return template.replace('{source}', source) if source else ''


def search_schema(families, today):
    """Ask the CLI to enforce JSON, instead of trusting prose instructions."""
    def obj(properties, required=None):
        return {'type': 'object', 'properties': properties,
                'required': list(properties) if required is None else required,
                'additionalProperties': False}

    def series(item):
        return {'type': 'array', 'items': item}

    temp = {'type': 'number', 'minimum': -40, 'maximum': 50}
    pm = {'type': 'number', 'minimum': 0, 'maximum': 2000}
    stamp = {'type': 'string'}
    current_weather = obj({'time': stamp, 'temperature_2m': temp,
                           'weather_code': {'type': 'integer', 'enum': sorted(WMO_CODES)},
                           'apparent_temperature': {'type': ['number', 'null']}})
    weather_hourly = obj({'time': series(stamp), 'temperature_2m': series(temp),
                          'weather_code': series({'type': 'integer', 'enum': sorted(WMO_CODES)}),
                          'precipitation_probability': series(
                              {'type': ['number', 'null'], 'minimum': 0, 'maximum': 100})})
    daily = obj({field: dict(series(temp), minItems=1, maxItems=1)
                 for field in ('temperature_2m_max', 'temperature_2m_min')})
    common = {'source': {'type': 'string', 'minLength': 1, 'maxLength': 80},
              'date': {'type': 'string', 'const': today}}
    shapes = {
        'weather': obj(dict(common, current=current_weather, daily=daily, hourly=weather_hourly)),
        'air_quality': obj(dict(common, current=obj({'pm10': pm, 'pm2_5': pm}),
                                hourly=obj({'time': series(stamp), 'pm10': series(pm),
                                            'pm2_5': series(pm)}))),
    }
    return obj({family: {'anyOf': [shapes[family], {'type': 'null'}]} for family in families})


def search_values(families, lat, lon, now, root):
    weather_example = {'source': 'site name', 'date': now.date().isoformat(),
                       'current': {'time': now.strftime('%Y-%m-%dT%H:%M'),
                                   'temperature_2m': 10, 'weather_code': 0,
                                   'apparent_temperature': None},
                       'daily': {'temperature_2m_max': [15], 'temperature_2m_min': [5]},
                       'hourly': {'time': [], 'temperature_2m': [],
                                  'weather_code': [], 'precipitation_probability': []}}
    aq_example = {'source': 'site name', 'date': now.date().isoformat(),
                  'current': {'pm10': 20, 'pm2_5': 10},
                  'hourly': {'time': [], 'pm10': [], 'pm2_5': []}}
    examples = {'weather': weather_example, 'air_quality': aq_example}
    prompt = (
        _ct('routines/bundle/weather_sources.py#01')
    ) % (lat, lon, now.isoformat(), ', '.join(families),
         json.dumps({f: examples[f] for f in families}))
    with tempfile.TemporaryDirectory(prefix='brief-search-') as cwd:
        command = ['claude', '-p', prompt, '--model', 'haiku',
                   '--tools', 'WebSearch,WebFetch', '--allowedTools', 'WebSearch,WebFetch',
                   '--output-format', 'stream-json', '--verbose',
                   '--json-schema', json.dumps(search_schema(families, now.date().isoformat())),
                   '--no-session-persistence',
                   '--disable-slash-commands', '--setting-sources', '',
                   '--strict-mcp-config', '--mcp-config', '{"mcpServers":{}}']
        run = subprocess.run(command, cwd=cwd, stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, timeout=SEARCH_DEADLINE,
                             check=True)
    events = [json.loads(line) for line in run.stdout.splitlines() if line.strip()]
    if any(not isinstance(event, dict) for event in events):
        raise ValueError('bad agent event object')
    tools, web_ids, successful = [], set(), set()
    for event in events:
        if event.get('type') not in ('assistant', 'user'):
            continue
        message = event.get('message')
        if not isinstance(message, dict) or not isinstance(message.get('content'), list):
            raise ValueError('bad agent message object')
        for block in message['content']:
            if not isinstance(block, dict):
                raise ValueError('bad agent content block')
            if block.get('type') == 'tool_use':
                tools.append(block.get('name', ''))
                if block.get('name') in ('WebSearch', 'WebFetch') and block.get('id'):
                    web_ids.add(block['id'])
            if block.get('type') == 'tool_result' and not block.get('is_error') and block.get('content'):
                successful.add(block.get('tool_use_id'))
    result = next(e for e in reversed(events) if e.get('type') == 'result')
    if not web_ids.intersection(successful):
        raise ValueError('agent has no successful web search/fetch result')
    if result.get('is_error') or result.get('permission_denials'):
        raise ValueError('agent search failed/denied')
    log('agent-search web tools: ' + ', '.join(tools))
    # Structured output is already a JSON object from the CLI's schema tool.
    # For older CLI responses, accept only strict JSON text (never fences).
    answer = result.get('structured_output')
    if answer is None:
        answer = json.loads(result['result'])
    if not isinstance(answer, dict):
        raise ValueError('agent JSON is not an object')
    good = {}
    for family in families:
        try:
            raw = answer[family]
            if not isinstance(raw, dict):
                raise ValueError('agent family unavailable')
            if raw['date'] != now.date().isoformat():
                raise ValueError('agent date is not today')
            source = raw['source']
            if (not isinstance(source, str) or not source.strip() or len(source) > 80
                    or source.strip().lower() in ('site name', 'unknown', 'example')
                    or any(c in source for c in '\n\r<>[]{}') or not source.isprintable()):
                raise ValueError('bad source name')
            validate(raw, family, now.date().isoformat())
            good[family] = raw
            log(f'{family} agent-search success ({source})')
        except (KeyError, TypeError, ValueError, IndexError) as error:
            log(f'{family} agent-search rejected: {error}')
    return good


def load_brief_data(lat, lon, root, offset=9):
    number(lat, -90, 90)
    number(lon, -180, 180)
    now = local_now(offset)
    today = now.date().isoformat()
    cache_path = Path(root) / 'runtime' / 'weather_cache.json'
    try:
        cached = json.loads(cache_path.read_text(encoding='utf-8'))
        if cached.get('coordinates', [lat, lon]) != [lat, lon]:
            cached = {}
    except (OSError, ValueError, AttributeError):
        cached = {}
    if not isinstance(cached, dict):
        cached = {}
    result = {'weather': None, 'air_quality': None, 'meta': {},
              'source_label_template': read_source_template(root)}
    params = urllib.parse.urlencode({'latitude': lat, 'longitude': lon,
                                    'timezone': 'auto', 'forecast_days': 1})
    weather_url = ('https://api.open-meteo.com/v1/forecast?' + params +
                   '&current=temperature_2m,weather_code,apparent_temperature' +
                   '&hourly=temperature_2m,weather_code,precipitation_probability' +
                   '&daily=temperature_2m_max,temperature_2m_min')
    aq_url = ('https://air-quality-api.open-meteo.com/v1/air-quality?' + params +
              '&current=pm10,pm2_5&hourly=pm10,pm2_5')
    met_url = ('https://api.met.no/weatherapi/locationforecast/2.0/compact?' +
               urllib.parse.urlencode({'lat': math.trunc(lat * 10000) / 10000,
                                       'lon': math.trunc(lon * 10000) / 10000}))
    # Endpoint overrides support dry-run outage drills without touching DNS or
    # live configuration. They replace only the endpoint; coordinates stay ours.
    def endpoint(name, default):
        override = os.environ.get(name)
        if not override:
            return default
        return override + ('&' if '?' in override else '?') + default.split('?', 1)[1]

    for family, tiers in (
        ('weather', [('open-meteo', endpoint('BRIEF_FORECAST_URL', weather_url)),
                     ('met-norway', endpoint('BRIEF_MET_URL', met_url))]),
        ('air_quality', [('open-meteo', endpoint('BRIEF_AQ_URL', aq_url))]),
    ):
        for tier, url in tiers:
            log(f'{family} {tier} attempt (deadline {HTTP_DEADLINE}s)')
            try:
                raw = fetch_json(url)
                if tier == 'met-norway':
                    raw = map_met(raw, now)
                result[family] = validate(raw, family, today, partial=tier == 'met-norway')
                result['meta'][family] = {'tier': tier}
                log(f'{family} {tier} success')
                break
            except (OSError, ValueError, KeyError, TypeError, IndexError,
                    subprocess.SubprocessError) as error:
                log(f'{family} {tier} failed: {error_summary(error)}')
    failed = [f for f in ('weather', 'air_quality') if result[f] is None]
    if failed:
        log('agent-search attempt for ' + ', '.join(failed) + f' (deadline {SEARCH_DEADLINE}s total)')
        try:
            found = search_values(failed, lat, lon, now, root)
            for family, raw in found.items():
                result[family] = raw
                result['meta'][family] = {'tier': 'agent-search', 'source': raw['source']}
            log('agent-search complete')
        except (OSError, ValueError, KeyError, TypeError, StopIteration,
                subprocess.SubprocessError) as error:
            log(f'agent-search failed: {error_summary(error)}')
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    next_cache = dict(cached, coordinates=[lat, lon])
    timestamps = cached.get('family_cached_at', {})
    sources = cached.get('family_sources', {})
    timestamps = dict(timestamps) if isinstance(timestamps, dict) else {}
    sources = dict(sources) if isinstance(sources, dict) else {}
    changed = False
    for family in ('weather', 'air_quality'):
        if result[family] is not None:
            next_cache[family] = result[family]
            timestamps[family] = stamp
            sources[family] = result['meta'][family]
            changed = True
            continue
        log(f'{family} cache attempt')
        try:
            raw = validate(cached[family], family, today, legacy=True)
            result[family] = raw
            cached_at = timestamps.get(family, cached.get('cached_at', ''))
            if not isinstance(cached_at, str):
                cached_at = ''
            # Capture the legacy timestamp before storing the other fresh family.
            timestamps[family] = cached_at
            result['meta'][family] = {'tier': 'cache', 'cached_at': cached_at}
            log(f'{family} cache success ({cached_at})')
        except (KeyError, TypeError, ValueError, IndexError) as error:
            log(f'{family} cache failed: {error}')
            result['meta'][family] = {'tier': 'unavailable'}
    if changed:
        next_cache.update(cached_at=stamp, family_cached_at=timestamps, family_sources=sources)
        try:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=cache_path.parent,
                                             prefix='.weather-', delete=False) as file:
                temporary = Path(file.name)
                json.dump(next_cache, file)
            try:
                os.replace(temporary, cache_path)
            finally:
                temporary.unlink(missing_ok=True)
        except OSError as error:
            log(f'weather cache write failed: {error}')
    return result


def format_text(result, offset):
    """Incumbent text bytes, with unknown MET fields omitted individually."""
    raw = result.get('weather')
    if not raw:
        return _ct('routines/bundle/weather_sources.py#02')
    hourly = raw.get('hourly', {})
    temps = hourly.get('temperature_2m', [])
    valid = [t for t in temps if t is not None]
    if valid and not raw.get('source'):
        hi, lo = max(valid), min(valid)
    else:
        hi = raw['daily']['temperature_2m_max'][0]
        lo = raw['daily']['temperature_2m_min'][0]
    lines = [_ct('routines/bundle/weather_sources.py#03') + str(round(hi)) + _ct('routines/bundle/weather_sources.py#04') + str(round(lo)) + 'C']
    meta = result.get('meta', {}).get('weather', {})
    if meta.get('tier') == 'cache':
        try:
            stamp = dt.datetime.strptime(meta.get('cached_at', ''), '%Y-%m-%dT%H:%M:%SZ')
            stamp += dt.timedelta(hours=offset)
            lines.append(_ct('routines/bundle/weather_sources.py#05') + stamp.strftime('%m/%d %H:%M') + ')')
        except ValueError:
            lines.append(_ct('routines/bundle/weather_sources.py#06'))
    if meta.get('tier') == 'agent-search':
        lines.append(source_label(meta['source'], result.get('source_label_template', '')))
    key_hours = [h for h in [9, 12, 15, 18, 21] if h >= local_now(offset).hour]
    precip = hourly.get('precipitation_probability', [])
    for i, ts in enumerate(hourly.get('time', [])):
        hour = dt.datetime.fromisoformat(ts).hour
        if hour in key_hours and temps[i] is not None:
            prob = precip[i] if i < len(precip) else None
            line = '- ' + str(hour).zfill(2) + _ct('routines/bundle/weather_sources.py#07')
            if prob is not None:
                line += str(round(prob)) + '% '
            lines.append(line + str(round(temps[i])) + 'C')
    return '\n'.join(lines)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '_http':
        request = urllib.request.Request(sys.argv[2], headers={'User-Agent': USER_AGENT})
        with urllib.request.urlopen(request, timeout=4) as response:
            body = response.read(2 * 1024 * 1024 + 1)
            if len(body) > 2 * 1024 * 1024:
                raise ValueError('oversized weather response')
            sys.stdout.write(body.decode('utf-8'))
    else:
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument('--lat', type=float, required=True)
        parser.add_argument('--lon', type=float, required=True)
        parser.add_argument('--root', required=True)
        parser.add_argument('--offset', type=int, default=9)
        args = parser.parse_args()
        json.dump(load_brief_data(args.lat, args.lon, args.root, args.offset), sys.stdout)
