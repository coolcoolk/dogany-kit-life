"""One shared ingredient-name normaliser for cooking.

Spacing and punctuation variants of the same ingredient ("minced-garlic" written solid and
"minced garlic" spaced, "pasta-noodles" solid and "pasta noodles" spaced) compare equal. Used by nutrition
matching, pantry resolution and ingredient-line merging so they never disagree.
"""
import unicodedata


def norm(text):
    return ''.join(ch for ch in unicodedata.normalize('NFKC', str(text or '')).casefold() if ch.isalnum())


def same(a, b):
    return bool(norm(a)) and norm(a) == norm(b)
