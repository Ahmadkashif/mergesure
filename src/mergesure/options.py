"""The ways a conflict could be settled without writing new code."""
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

KINDS = ("ours", "theirs", "ours+theirs", "theirs+ours", "weave", "imports")
TOKEN = re.compile(r"\s+|\w+|[^\w\s]")
IMPORT = re.compile(r"\s*(import\s|from\s+\S+\s+import\s|using\s+[\w.= ]+;|#include\b|use\s+[\w:]+)")


@dataclass
class Conflict:
    ours: list[str]
    theirs: list[str]
    base: list[str] | None = None          # None when the markers do not show it
    before: list[str] = field(default_factory=list)
    after: list[str] = field(default_factory=list)
    count: int = 1                         # conflicts in this file


def squash(lines):
    """The code without any spacing."""
    return "".join("".join(lines).split())


def filled(lines):
    return [l.strip() for l in lines if l.strip()]


def only_imports(lines):
    return all(IMPORT.match(l) for l in filled(lines))


def same(a, b):
    """Same code: spacing never counts, and neither does the order of a block of imports."""
    if squash(a) == squash(b):
        return True
    a, b = filled(a), filled(b)
    return bool(a) and only_imports(a) and only_imports(b) and sorted(map(squash, a)) == sorted(map(squash, b))


def edits(base, new):
    ops = SequenceMatcher(None, base, new, autojunk=False).get_opcodes()
    return [(i, j, new[k:l]) for tag, i, j, k, l in ops if tag != "equal"]


def weave(c):
    """Apply both sides' edits word by word. None when they touch the same place."""
    if not c.base:
        return None
    base = TOKEN.findall("".join(c.base))
    ours, theirs = (edits(base, TOKEN.findall("".join(s))) for s in (c.ours, c.theirs))
    if not ours or not theirs:
        return None
    for i, j, new in ours:
        for k, l, other in theirs:
            if i <= l and k <= j and (i, j, new) != (k, l, other):
                return None
    out, at = [], 0
    for i, j, new in sorted({(i, j, tuple(n)) for i, j, n in ours + theirs}):
        out += base[at:i] + list(new)
        at = j
    return "".join(out + base[at:]).splitlines(keepends=True)


def join_imports(c):
    """Lines either side added, minus the ones either side removed."""
    if c.base is None or not filled(c.ours + c.theirs) or not only_imports(c.ours + c.theirs + c.base):
        return None
    ours, theirs, base = ({squash([l]) for l in filled(s)} for s in (c.ours, c.theirs, c.base))
    keep = (ours & theirs) | (ours - base) | (theirs - base)
    out, seen = [], set()
    for line in c.ours + c.theirs:
        key = squash([line])
        if key in keep and key not in seen:
            seen.add(key)
            out.append(line)
    return out


def ended(lines):
    return lines[:-1] + [lines[-1] + "\n"] if lines and not lines[-1].endswith("\n") else lines


def options(c):
    """Every distinct way to settle it, in KINDS order."""
    ways = [("ours", c.ours), ("theirs", c.theirs)]
    if filled(c.ours) and filled(c.theirs):
        ways += [("ours+theirs", ended(c.ours) + c.theirs), ("theirs+ours", ended(c.theirs) + c.ours)]
    ways += [("weave", weave(c)), ("imports", join_imports(c))]
    out = []
    for kind, lines in ways:
        if lines is not None and not any(same(lines, seen) for _, seen in out):
            out.append((kind, lines))
    return out
