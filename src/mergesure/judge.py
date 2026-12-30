"""Pick a way to settle a conflict, say how sure that is, and give a reason."""
import json
import math
from dataclasses import dataclass
from functools import cache
from importlib.resources import files

from .clues import describe, newer, rows
from .options import filled, options, same, squash


@cache
def weights():
    return json.loads(files("mergesure").joinpath("data/weights.json").read_text())


def chance(model, row):
    """The fitted small trees, read in plain Python."""
    x = [float(row.get(k, -1)) for k in model["clues"]]
    total = model["start"]
    for feature, cut, left, right, value in model["trees"]:
        n = 0
        while feature[n] >= 0:
            n = left[n] if x[feature[n]] <= cut[n] else right[n]
        total += value[n]
    return 1 / (1 + math.exp(-total))


@dataclass
class Verdict:
    kind: str
    lines: list[str]
    chance: float
    sure: bool
    reason: str


def judge(c, model=None, cut=None):
    model = model or weights()["base" if c.base is not None else "nobase"]
    ways = options(c)
    scored = [(chance(model, r), -n, way) for n, (r, way) in enumerate(zip(rows(c, ways), ways))]
    p, _, (kind, lines) = max(scored)
    return Verdict(kind, lines, p, p >= (model["cut"] if cut is None else cut), reason(c, kind))


def reason(c, kind):
    """A plain fact about the conflict that speaks for this choice. It is checked, not guessed."""
    a, b = squash(c.ours), squash(c.theirs)
    if a == b:
        return "Both sides are the same code. Only the spacing differs."
    if kind in ("ours", "theirs"):
        mine, other = (c.ours, c.theirs) if kind == "ours" else (c.theirs, c.ours)
        name = "Theirs" if kind == "ours" else "Ours"
        if c.base is not None and squash(other) == squash(c.base):
            return f"{name} changed nothing here but the spacing."
        if same(c.ours, c.theirs):
            return "Both sides have the same imports in a different order."
        if not filled(other):
            return f"{name} has no lines here."
        if newer(filled(mine), filled(other)) == 1:
            return "Only numbers differ, and these are the higher ones."
        if set(filled(other)) <= set(filled(mine)):
            return f"It has every line that {name.lower()} has, and more."
        if c.base is not None:
            d = describe(c)
            if d[f"{name.lower()}_edits_in_{kind}"] == 1:
                return f"It already has every word change that {name.lower()} made."
        return "No simple reason. Clashes shaped like this were mostly settled this way."
    if kind == "weave":
        return "The two sides changed different words, so both changes fit together."
    if kind == "imports":
        return "Only imports: keeps what either side added and drops what either side removed."
    if c.base is not None and not filled(c.base):
        return "Both sides added new lines at the same spot."
    return "The two sides can stand one after the other."
