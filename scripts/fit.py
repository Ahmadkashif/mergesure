"""Fit the small trees on the design projects, choose the cut-offs there, and write the weights."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import GroupKFold

from data import load
from mergesure.clues import rows
from mergesure.options import options, same

OUT = Path(__file__).parent.parent / "src/mergesure/data/weights.json"
TARGET = 0.85      # the sure part must be right this often on design projects the trees had not seen


def new():
    return GradientBoostingClassifier(n_estimators=120, max_depth=4, learning_rate=0.1, subsample=0.5, min_samples_leaf=20, random_state=0)


def fit(which):
    raw, y, own, group = [], [], [], []
    for n, (repo, c, answer, _) in enumerate(load("design")):
        if which == "nobase":
            c.base = None
        ways = options(c)
        for (_, lines), row in zip(ways, rows(c, ways)):
            raw.append(row); y.append(same(lines, answer)); own.append(n); group.append(repo)
    clues = sorted({k for r in raw for k in r})
    X = np.array([[float(r.get(k, -1)) for k in clues] for r in raw])
    y, own = np.array(y), np.array(own)
    p = np.zeros(len(y))
    for a, b in GroupKFold(4).split(X, y, group):
        p[b] = new().fit(X[a], y[a]).predict_proba(X[b])[:, 1]
    best = {}
    for i in range(len(y)):
        if own[i] not in best or p[i] > p[best[own[i]]]:
            best[own[i]] = i
    i = np.array(list(best.values()))
    i = i[np.argsort(-p[i])]
    right = np.cumsum(y[i]) / np.arange(1, len(i) + 1)
    last = np.where(right >= TARGET)[0].max()
    m = new().fit(X, y)
    trees = []
    for (t,) in m.estimators_:
        t = t.tree_
        trees.append([[int(f) for f in t.feature], [float(f"{v:.6g}") for v in t.threshold], t.children_left.tolist(), t.children_right.tolist(),
                      [round(float(v) * m.learning_rate, 5) for v in t.value.ravel()]])
    prior = y.mean()
    print(which, "options", len(y), "sure share", round((last + 1) / len(i), 3), "right", round(right[last], 3), "cut", round(p[i][last], 3), "all", round(right[-1], 3), file=sys.stderr)
    model = {"clues": clues, "start": float(np.log(prior / (1 - prior))), "cut": round(float(p[i][last]), 3), "trees": trees}
    from mergesure.judge import chance
    gap = max(abs(chance(model, raw[k]) - q) for k, q in zip(range(0, len(raw), 97), m.predict_proba(X[::97])[:, 1]))
    print(which, "largest gap between plain Python and scikit-learn", round(gap, 5), file=sys.stderr)
    return model


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        OUT.write_text(json.dumps(dict(zip(("base", "nobase"), pool.map(fit, ("base", "nobase")))), separators=(",", ":")))
