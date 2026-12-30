"""Score mergesure and simple rules. `python scripts/study.py final` is meant to run once, after study/frozen.sha256 was written."""
import json
import random
import sys
import time
from pathlib import Path

from data import load
from mergesure.judge import judge, weights
from mergesure.options import Conflict, ended, filled, same, squash, weave

HERE = Path(__file__).parent.parent
LEVELS = [0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.75, 1]


def ladder(c):
    """The strongest simple rules, surest first (order taken from the design projects): step number and choice."""
    a, b, o = squash(c.ours), squash(c.theirs), squash(c.base or [])
    if a == b:
        return 0, c.ours
    if a == o:
        return 1, c.theirs
    if b == o:
        return 1, c.ours
    if (w := weave(c)) is not None:
        return 2, w
    if not filled(c.base or []):
        return 3, ended(c.ours) + c.theirs
    return 4, c.ours


def superset(c):
    a, b = set(filled(c.ours)), set(filled(c.theirs))
    return c.ours if b <= a else c.theirs if a <= b else None


def right_at(items, share):
    """Share right in the surest part. Ties are averaged, so a rule gains nothing from their order."""
    items = sorted(items, key=lambda x: -x[0])
    want = left = share * len(items)
    got = i = 0
    while left > 1e-9 and i < len(items):
        j = i
        while j < len(items) and items[j][0] == items[i][0]:
            j += 1
        take = min(left, j - i)
        got += take * sum(x[1] for x in items[i:j]) / (j - i)
        left -= take
        i = j
    return got / want


def main(which):
    D = load(which)
    rec = []
    slow = []
    for repo, c, answer, _ in D:
        t = time.perf_counter()
        v = judge(c)
        slow.append(time.perf_counter() - t)
        bare = judge(Conflict(c.ours, c.theirs, None, c.before, c.after, c.count))
        step, line = ladder(c)
        sup = superset(c)
        rec.append({"repo": repo, "p": v.chance, "sure": v.sure, "ok": same(v.lines, answer), "kind": v.kind,
                    "bp": bare.chance, "bsure": bare.sure, "bok": same(bare.lines, answer),
                    "step": step, "lok": same(line, answer), "ours": same(c.ours, answer),
                    "sup": sup is not None, "sok": sup is not None and same(sup, answer), "spacing": step == 0})
    share = lambda part, of: [len(part), round(100 * len(part) / len(of), 1)]
    pct = lambda rows, key: round(100 * sum(r[key] for r in rows) / len(rows), 1)

    def tell(R):
        sure, bare = [r for r in R if r["sure"]], [r for r in R if r["bsure"]]
        two, sup = [r for r in R if r["step"] < 2], [r for r in R if r["sup"]]
        return {"conflicts": len(R),
                "sure": {"answers": share(sure, R), "right": pct(sure, "ok")},
                "sure_without_original": {"answers": share(bare, R), "right": pct(bare, "bok")},
                "two_rules": {"answers": share(two, R), "right": pct(two, "lok")},
                "side_that_contains_the_other": {"answers": share(sup, R), "right": pct(sup, "sok")},
                "all_right": {"mergesure": pct(R, "ok"), "without_original": pct(R, "bok"), "rule_ladder": pct(R, "lok"), "always_ours": pct(R, "ours")}}

    curve = {name: [round(100 * right_at([(r[p] if name != "rule_ladder" else -r[p], r[ok]) for r in rec], s), 1) for s in LEVELS]
             for name, p, ok in (("mergesure", "p", "ok"), ("without_original", "bp", "bok"), ("rule_ladder", "step", "lok"))}
    repos = {}
    for r in rec:
        repos.setdefault(r["repo"], []).append(r)
    rnd, names, boot = random.Random(0), sorted(repos), []
    for _ in range(500):
        R = [r for n in rnd.choices(names, k=len(names)) for r in repos[n]]
        s = [r for r in R if r["sure"]]
        diff = lambda q: 100 * (right_at([(r["p"], r["ok"]) for r in R], q) - right_at([(-r["step"], r["lok"]) for r in R], q))
        boot.append((pct(s, "ok"), diff(0.2), diff(0.4), diff(1)))
    span = lambda k: [round(sorted(b[k] for b in boot)[i], 1) for i in (12, 487)]
    bands = []
    for lo in (0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        hi = {0: 0.2, 0.2: 0.4, 0.9: 1.01}.get(lo, lo + 0.1)
        part = [r for r in rec if lo <= r["p"] < hi]
        if part:
            bands.append([lo, min(round(hi, 1), 1), len(part), round(100 * sum(r["p"] for r in part) / len(part), 1), pct(part, "ok")])
    out = {"part": which, "projects": len(repos), "cut": weights()["base"]["cut"], **tell(rec), "without_spacing_only": tell([r for r in rec if not r["spacing"]]),
           "levels": LEVELS, "curve": curve,
           "interval95": {"sure_right": span(0), "ahead_of_ladder_at_20": span(1), "ahead_of_ladder_at_40": span(2), "ahead_of_ladder_on_all": span(3)},
           "said_and_found": bands, "milliseconds": {"middle": round(1000 * sorted(slow)[len(slow) // 2], 1), "worst": round(1000 * max(slow))}}
    text = json.dumps(out, indent=1)
    if which == "final":
        (HERE / "src/mergesure/data/result.json").write_text(text + "\n")
    print(text)


main(sys.argv[1])
