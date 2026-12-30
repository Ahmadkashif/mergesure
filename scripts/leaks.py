"""Do set-aside conflicts also turn up in the design part? Counts only, no answers are looked at."""
from data import load
from mergesure.options import squash
d, f = load("design"), load("final")
key = lambda c: (squash(c.ours), squash(c.theirs))
seen, merges = {key(c) for _, c, _, _ in d}, {r["merge"] for *_, r in d}
dn = {r.split("/")[-1].lower() for r, *_ in d}
print("design", len(d), len({r for r, *_ in d}), "final", len(f), len({r for r, *_ in f}))
print("same sides", sum(key(c) in seen for _, c, _, _ in f), "same merge", sum(r["merge"] in merges for *_, r in f), "same repo name", len({r for r, *_ in f if r.split("/")[-1].lower() in dn}))
