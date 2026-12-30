"""Numbers that describe a conflict and one way of settling it."""
import re
from difflib import SequenceMatcher

from .options import KINDS, filled, only_imports, squash

VERSION = re.compile(r"\d+(?:\.\d+)+|\b\d+\b")
WORD = re.compile(r"[A-Za-z_]\w*")
COMMENT = re.compile(r"^\s*(//|/\*|\*|#(?!include))")


def like(a, b):
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def words(lines):
    return set(WORD.findall("".join(lines)))


def balance(lines):
    t = "".join(lines)
    return t.count("{") - t.count("}"), t.count("(") - t.count(")")


def newer(a, b):
    """1 when a and b differ only in numbers and a's are higher, -1 when lower, else 0."""
    a, b = "".join(a), "".join(b)
    if a == b or VERSION.sub("#", a) != VERSION.sub("#", b):
        return 0
    num = lambda s: [[int(p) for p in v.split(".")] for v in VERSION.findall(s)]
    return 1 if num(a) > num(b) else -1


def share(part, whole):
    return len(part & whole) / len(part) if part else 1.0


def describe(c):
    """Clues about the conflict itself, read from both sides."""
    a, b = filled(c.ours), filled(c.theirs)
    o = filled(c.base) if c.base is not None else None
    sa, sb, so = set(a), set(b), set(o or [])
    wa, wb, wo = words(c.ours), words(c.theirs), words(c.base or [])
    near = words(c.before[-8:] + c.after[:8])
    ta, tb = squash(c.ours), squash(c.theirs)
    out = {
        "ours_lines": len(a), "theirs_lines": len(b),
        "ours_letters": len(ta), "theirs_letters": len(tb),
        "ours_in_theirs": share(sa, sb), "theirs_in_ours": share(sb, sa),
        "ours_words_in_theirs": share(wa, wb), "theirs_words_in_ours": share(wb, wa),
        "alike": like(ta[:1500], tb[:1500]),
        "newer": newer(a, b),
        "imports": only_imports(a + b), "comments": all(COMMENT.match(l) for l in a + b),
        "ours_snapshot": "SNAPSHOT" in ta, "theirs_snapshot": "SNAPSHOT" in tb,
        "count": min(c.count, 20),
        "ours_near": share(wa - wb, near), "theirs_near": share(wb - wa, near),
        "known": o is not None,
    }
    if o is not None:
        to = squash(c.base)
        out |= {
            "base_lines": len(o), "both_kept": share(so, sa & sb),
            "ours_added": len(sa - so), "ours_removed": len(so - sa),
            "theirs_added": len(sb - so), "theirs_removed": len(so - sb),
            "ours_like_base": like(ta[:1500], to[:1500]), "theirs_like_base": like(tb[:1500], to[:1500]),
            "ours_same_base": ta == to, "theirs_same_base": tb == to,
            "ours_edits_in_theirs": share(wa ^ wo, wb ^ wo), "theirs_edits_in_ours": share(wb ^ wo, wa ^ wo),
        }
    return out


def score_clues(c, about, kind, lines, kinds):
    """The conflict's clues plus those of one option."""
    w = words(lines)
    b, brackets = balance(lines), [balance(s) for s in (c.ours, c.theirs)]
    f = filled(lines)
    out = dict(about)
    out |= {f"is_{k}": kind == k for k in KINDS}
    out |= {f"has_{k}": k in kinds for k in KINDS[2:]}
    out |= {
        "lines": len(f), "repeats": len(f) - len(set(f)),
        "brackets_ours": b == brackets[0], "brackets_theirs": b == brackets[1],
        "keeps_ours": share(words(c.ours), w), "keeps_theirs": share(words(c.theirs), w),
    }
    if c.base is not None:
        wo = words(c.base)
        out["brackets_base"] = b == balance(c.base)
        out["keeps_new"] = share((words(c.ours) | words(c.theirs)) - wo, w)
        out["brings_back"] = len(w & (wo - (words(c.ours) & words(c.theirs))))
    return out


def rows(c, ways):
    about, kinds = describe(c), {k for k, _ in ways}
    return [score_clues(c, about, k, lines, kinds) for k, lines in ways]
