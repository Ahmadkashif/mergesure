"""Find conflicts in a file, and write chosen lines back without touching anything else."""
import re
from dataclasses import dataclass

from .options import Conflict

OPEN, BASE, MID, CLOSE = (re.compile(re.escape(ch * 7) + r"(?: .*)?\r?\n?$") for ch in "<|=>")
CONTEXT = 20


class BadMarkers(ValueError):
    pass


@dataclass
class Place:
    start: int      # index of the <<<<<<< line
    end: int        # one past the >>>>>>> line
    conflict: Conflict


def find(text):
    """All lines of the text, and where its conflicts are. Raises BadMarkers when the markers don't pair up."""
    lines = re.findall(r"[^\n]*\n|[^\n]+$", text)
    spans, part, start = [], None, 0
    for i, line in enumerate(lines):
        if OPEN.match(line):
            if part is not None:
                raise BadMarkers(f"line {i + 1}: a conflict starts inside another one")
            part, start, parts = "ours", i, {"ours": [], "theirs": []}
        elif part is None:
            if CLOSE.match(line):
                raise BadMarkers(f"line {i + 1}: a conflict ends that never started")
        elif BASE.match(line) and part == "ours":
            part = "base"
            parts["base"] = []
        elif MID.match(line):
            if part == "theirs":
                raise BadMarkers(f"line {i + 1}: a second ======= in one conflict")
            part = "theirs"
        elif CLOSE.match(line):
            if part != "theirs":
                raise BadMarkers(f"line {i + 1}: the conflict from line {start + 1} has no =======")
            spans.append((start, i + 1, parts))
            part = None
        else:
            parts[part].append(line)
    if part is not None:
        raise BadMarkers(f"line {start + 1}: this conflict never ends")
    places = []
    for n, (a, b, p) in enumerate(spans):
        low = spans[n - 1][1] if n else 0
        high = spans[n + 1][0] if n + 1 < len(spans) else len(lines)
        places.append(Place(a, b, Conflict(p["ours"], p["theirs"], p.get("base"),
                                           lines[max(low, a - CONTEXT):a], lines[b:min(high, b + CONTEXT)], len(spans))))
    return lines, places


def fill(lines, places, chosen):
    """The text with conflict n replaced by chosen[n]. Conflicts not in chosen stay as they are."""
    out, at = [], 0
    for n, p in enumerate(places):
        out += lines[at:p.start]
        out += chosen.get(n, lines[p.start:p.end])
        at = p.end
    return "".join(out + lines[at:])
