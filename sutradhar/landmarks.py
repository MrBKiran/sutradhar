"""Read ward, house numbers, named places and work type out of a tender title.

Kanpur titles mix English and Hindi written in Latin letters, so spellings vary a lot.
"""
import re

_WARD = re.compile(r"\b(?:ward|vard|w)[\s.\-]*(?:no|number|sankhya)?[\s.\-:]*(\d{1,3})\b", re.I)

# Order matters: each pattern's matches are removed before the next one runs.
_HOUSE_PATTERNS = [
    # 117/L/352
    (re.compile(r"(?<![\w/])(\d{2,3})\s*/\s*([A-Z]{1,2})\s*/\s*(\d{1,4})"),
     lambda m: (f"{m[1]}/{m[2]}", int(m[3]))),
    # 101/01, 58E/17, 117/98A1 (a following "-26" means a financial year, not a house)
    (re.compile(r"(?<![\w/])(\d{2,3}[A-Z]?)\s*/\s*(\d{1,4})(?!\d|-\d)"),
     lambda m: (m[1], int(m[2]))),
    # R/857, C/53
    (re.compile(r"(?<![\w/])([A-HJ-Z]{1,2})\s*/\s*(\d{1,4})(?!\d|-\d)"),
     lambda m: (m[1], int(m[2]))),
    # 124 U 120 (M is skipped: it usually means metres)
    (re.compile(r"(?<![\w/])(\d{3})\s+([A-LN-Z])\s+(\d{1,4})(?!\w)"),
     lambda m: (f"{m[1]}{m[2]}", int(m[3]))),
]

_SUFFIXES = ("mandir|masjid|school|college|gate|chauraha|park|nagar|purwa|vihar|colony|basti|"
             "ganj|bagiya|hata|compound|market|puram|estate|state|tola")
_STOP = ("the in of at near from to ke se tak and kanpur ward zone under mein me ka ki saamne "
         "samne mohalla road new old shri sri smt block")


def _fold(word):
    """Make common transliteration variants compare equal (Sarwodaya / Sarvodaya)."""
    word = word.lower().replace("w", "v").replace("ee", "i").replace("oo", "u")
    return re.sub(r"(.)\1", r"\1", word)


_FOLDED_SUFFIXES = {_fold(s) for s in _SUFFIXES.split("|")}
_FOLDED_STOP = {_fold(s) for s in _STOP.split()}


def ward(title):
    """The ward the title names, or None if it names none or two different ones."""
    found = {int(number) for number in _WARD.findall(title)}
    return found.pop() if len(found) == 1 else None


def houses(title):
    """Return {(block, number)}, for example ("117/L", 352)."""
    text = re.sub(r"\s*\bslash\b\s*", "/", title, flags=re.I).upper()
    found = set()
    for pattern, build in _HOUSE_PATTERNS:
        found.update(build(m) for m in pattern.finditer(text))
        text = pattern.sub(" ", text)
    return found


def place_names(title):
    """Return {comparison key: the phrase as written} for named places."""
    words = re.findall(r"[A-Za-z]+", title)
    names = {}
    for first, second in zip(words, words[1:]):
        name, suffix = _fold(first), _fold(second)
        if suffix in _FOLDED_SUFFIXES and name not in _FOLDED_STOP and len(first) >= 3:
            names[f"{name} {suffix}"] = f"{first} {second}".title()
    return names


def places(title):
    return set(place_names(title))


_SEWER = re.compile(r"sew[ea]r|सीवर", re.I)
_LINE = re.compile(r"line|लाइन|लाईन", re.I)
_PIPE = re.compile(r"pipe\s*-?\s*line|पाइप\s*लाइन", re.I)
_ROAD = re.compile(
    r"\broad\b|interlock|inter lock|\bi/l\b|hot\s?mix|\bhmp\b|(?<![a-z.])(?<!r)\bc\.?c\b|\bsadak|kharanja|"
    r"patch\s?(work|repair)|marg\s+(sudhar|nirman|marammat)|सड़क|इंटरलॉ?क", re.I)


_LIGHTING = re.compile(r"street\s*light|\bled\b|lighting|high\s?mast", re.I)


def kind(title):
    """"sewer" or "water" for a line that must be dug, "road" for surface work, else None."""
    if _SEWER.search(title) and _LINE.search(title):
        return "sewer"
    if _PIPE.search(title):
        return "water"
    if _ROAD.search(title) and not _LIGHTING.search(title):
        return "road"
    return None
