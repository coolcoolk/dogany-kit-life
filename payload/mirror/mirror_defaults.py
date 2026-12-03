"""Kit default copy for the mirror: the owner-facing text that
mirror_i18n.t() falls back to when no locale bundle carries the key.

English/ASCII only in code; the text lives in the kit's translation bundle
<instance>/service/kit_life/i18n/mirror.defaults.json (same layer
mirror_i18n reads).  A missing file or name raises: owner copy is never
silently blank.
"""

import json
import os

_ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
_FILE = os.path.join(_ROOT, "service", "kit_life", "i18n", "mirror.defaults.json")
_CACHE = None


def _data():
    global _CACHE
    if _CACHE is None:
        with open(_FILE, "r", encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    return _CACHE


def get(name):
    """Default text for `name` (e.g. 'notify.templates.task_deleted')."""
    return _data()[name]
