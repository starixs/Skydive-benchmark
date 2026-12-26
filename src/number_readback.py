"""Conservative Chinese integer-format diagnostic. Never alters raw CER, prompts or product verdicts."""

import re
import unicodedata

DIGITS = dict(zip("零一二三四五六七八九", range(10)), 两=2, 〇=0)
SMALL = {"十": 10, "百": 100, "千": 1000}
LARGE = {"万": 10000, "亿": 100000000}


def integer(s):
    if all(c in DIGITS for c in s):
        return "".join(str(DIGITS[c]) for c in s)
    if s.startswith(("零", "〇")):
        return s
    tail = None
    group = 0
    total = 0
    last = 10000
    previous_large = 10**13
    for c in s:
        if c in DIGITS:
            if tail not in (None, 0):
                return s
            tail = DIGITS[c]
        elif c in SMALL:
            v = SMALL[c]
            if v >= last:
                return s
            if tail is None:
                if c != "十" or group:
                    return s
                tail = 1
            group += tail * v
            tail = None
            last = v
        elif c in LARGE:
            v = LARGE[c]
            if v >= previous_large:
                return s
            previous_large = v
            group += tail or 0
            if not group:
                return s
            total += group * v
            group = 0
            tail = None
            last = 10000
        else:
            return s
    # Colloquial omissions like 一百二 can be ambiguous.
    if tail and last >= 100 and last < 10000 and not any(c in s for c in "零〇"):
        return s
    return str(total + group + (tail or 0))


def normalized(s):
    t = unicodedata.normalize("NFKC", s).casefold()
    t = re.sub(r"(?<=\d),(?=\d{3}(?:[^\d]|$))", "", t)

    def replace(m):
        value = integer(m[1])
        if m[2]:
            value += "." + integer(m[2])
        return value

    pattern = r"([零〇一二三四五六七八九两十百千万亿]+)(?:点([零〇一二三四五六七八九]+))?"
    t = re.sub(pattern, replace, t)
    t = re.sub(r"(?<!\d)\.|\.(?!\d)", "", t)
    return "".join(x for x in t if x.isalnum() or x in ".-+%")


def only_representation(ref, heard):
    if not re.search("[0-9０-９]", ref + heard):
        return False
    return normalized(ref) == normalized(heard)
