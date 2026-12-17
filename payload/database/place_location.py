"""Separate a venue's identity from calendar room/address text."""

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

import re

# A country/province token followed by address text; never split a bare name.
_REGION = (
    _ct('database/place_location.py#01'))
_ADDRESS = re.compile(r'\s+(?=' + _REGION + r'\s+)')
_ROOM = re.compile(
    _ct('database/place_location.py#02'))
_ROAD = re.compile(
    r'^((?:' + _REGION + _ct('database/place_location.py#03'))
_ADDRESS_ROOM = re.compile(
    _ct('database/place_location.py#04'),
    re.IGNORECASE)
_LOCALITY = re.compile(_ct('database/place_location.py#05'))


def _address_annotation(match):
    """Keep building names from a road address's locality annotation."""
    return ' '.join(part for part in re.split(r'[\s,]+', match[1])
                    if part and not _LOCALITY.fullmatch(part))


def road_address(value):
    """A road/building query, excluding unit and trailing venue text.

    Floors remain in the stored address. The map locates the building;
    searching for a floor plus a generic category often finds nothing.
    """
    match = _ROAD.fullmatch(' '.join(str(value or '').split()))
    return match[1] if match else ''


def same_road_address(left, right):
    """Compare map building evidence without treating another road as a hit."""
    def key(value):
        road = road_address(value)
        road = re.sub(_ct('database/place_location.py#06'), '', road)
        road = re.sub(_ct('database/place_location.py#07'), _ct('database/place_location.py#08'), road)
        return address_key(road)
    return bool(key(left)) and key(left) == key(right)


def split_location(value):
    """Return (label, room, address), leaving the event's raw text to callers."""
    text = ' '.join(str(value or '').split())
    if text.startswith(('http://', 'https://')):
        return text, '', ''
    road = _ROAD.fullmatch(text)
    if road:
        # Keep the existing stored address (including immediately following
        # floors), but separate units wherever they occur in the suffix.
        address = road[1] + road[2]
        suffix = re.sub(r'\(([^()]*)\)', _address_annotation,
                        road[2] + ' ' + (road[3] or ''))
        rooms = [match[1] for match in _ADDRESS_ROOM.finditer(suffix)]
        label = re.sub(r'[\s,·]+', ' ', _ADDRESS_ROOM.sub(' ', suffix)).strip()
        return label or road[1], ' '.join(rooms), address
    match = _ADDRESS.search(text)
    address = text[match.end():].strip() if match else ''
    label = text[:match.start()].rstrip(' ,') if match else text
    label = re.sub(r'[ ,]+[0-9]{5}$', '', label)
    room = _ROOM.search(label)
    if room:
        label, room = label[:room.start()].strip(), room[1].strip(' ,')
    else:
        room = ''
    return label, room, address


# A floor marker (N floor, basement N floor, B N floor) that follows a venue name.
_FLOOR = re.compile(
    r'\s+((?:\uC9C0\uD558\s*|B\s*)?[0-9]+\s*\uCE35(?:\s.*)?)$')


def split_floor_hall(text):
    """Return (venue, sub_text): a venue name followed by a floor marker and
    the hall words after it splits at the marker. No floor marker, or a
    marker with no venue before it, leaves the text whole: (text, '')."""
    text = ' '.join(str(text or '').split())
    if text.startswith(('http://', 'https://')):
        return text, ''
    match = _FLOOR.search(text)
    if not match or not text[:match.start()].strip():
        return text, ''
    return text[:match.start()].strip(), match[1].strip()


def address_key(value):
    """Compare exact address spellings, ignoring country and whitespace only."""
    return re.sub(r'\s+', '', re.sub(_ct('database/place_location.py#09'), '', str(value or '').strip())).casefold()
