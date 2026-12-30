"""Read the conflicts and split them by project, before anything is designed.

FINAL is one project in four from the published training part, chosen by a hash of the name without its owner,
so that forks with the same name stay together.
"""
import gzip
import hashlib
import json
from pathlib import Path

from mergesure.options import Conflict

DATA = Path(__file__).parent.parent / "data"


def is_final(repo):
    return int(hashlib.sha256(repo.split("/")[-1].lower().encode()).hexdigest(), 16) % 4 == 0


def load(which):
    """'design' or 'final'."""
    out = []
    for part in ("train", "validation", "test"):
        with gzip.open(DATA / f"merge_{part}.jsonl.gz", "rt") as f:
            for r in map(json.loads, f):
                final = part == "train" and is_final(r["repository"])
                if final == (which == "final"):
                    c = Conflict(r["side_a"] or [], r["side_b"] or [], r["base"], r["before"] or [], r["after"] or [], r["conflicts_in_file"])
                    out.append((r["repository"], c, r["answer"] or [], r))
    return out
