"""mergesure: settle the merge conflicts it is fairly sure about and leave the rest to you."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from .judge import judge
from .markers import BadMarkers, fill, find
from .options import squash

DO = {"ours": "keep ours", "theirs": "keep theirs", "ours+theirs": "keep both, ours first", "theirs+ours": "keep both, theirs first",
      "weave": "join both changes", "imports": "join the imports"}


def read(path):
    return Path(path).read_bytes().decode("utf-8", "surrogateescape")


def settle(text, cut=None):
    """Lines, places and a verdict for each. Without the original code only a difference in spacing counts as sure."""
    lines, places = find(text)
    verdicts = [judge(p.conflict, cut=cut) for p in places]
    for p, v in zip(places, verdicts):
        if p.conflict.base is None and squash(p.conflict.ours) != squash(p.conflict.theirs):
            v.sure = False
        if v.reason.startswith("No simple reason") and v.chance < 0.5:
            v.reason = "No simple reason. This is only the least unlikely choice."
    return lines, places, verdicts


def write(path, text):
    """Swap the new file in whole, so that a crash can't leave half of one."""
    path = Path(path).resolve()
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".mergesure-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(text.encode("utf-8", "surrogateescape"))
        os.chmod(tmp, path.stat().st_mode & 0o7777)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def percent(text):
    v = float(text)
    if not 50 <= v <= 100:
        raise argparse.ArgumentTypeError("give a number from 50 to 100")
    return v / 100


def run(a):
    left, failed, report, bare, other = 0, False, [], False, False
    for path in a.files:
        try:
            lines, places, verdicts = settle(read(path), a.at)
        except (OSError, BadMarkers) as e:
            print(f"{path}: {e}", file=sys.stderr)
            failed = True
            continue
        other |= bool(places) and Path(path).suffix != ".java"
        for p, v in zip(places, verdicts):
            bare |= p.conflict.base is None
            report.append({"file": str(path), "line": p.start + 1, "sure": v.sure, "choice": v.kind, "chance": round(v.chance, 3), "reason": v.reason, "lines": v.lines})
            if not a.json:
                n = round(100 * v.chance)
                head = f"{DO[v.kind].upper()}  ({n}%)" if v.sure else f"YOU DECIDE  (best guess: {DO[v.kind]}, {n}%)"
                print(f"{path}:{p.start + 1}  {head}\n    {v.reason}")
        sure = {n: v.lines for n, v in enumerate(verdicts) if v.sure}
        left += len(places) - (len(sure) if a.write else 0)
        if a.write and sure:
            write(path, fill(lines, places, sure))
    if a.json:
        print(json.dumps(report, indent=1))
    else:
        n = sum(r["sure"] for r in report)
        print(f"\n{len(report)} conflicts: {n} {'settled' if a.write else 'it would settle'}, {len(report) - n} for you.")
        if n and not a.write:
            print("Nothing was changed. Add --write to settle them. Look at the result before you commit.")
        if bare:
            print("Some conflicts don't show the original code, so only differences in spacing are settled there.\n"
                  "To add it: git checkout --conflict=diff3 FILE  (this resets FILE to its unsettled state)")
        if other:
            print("Tested on Java only. Treat the percentages for other files as a guess.")
    return 2 if failed else 1 if left else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["demo"] and not Path("demo").is_file():
        from .page import demo
        return demo(argv[1:])
    ap = argparse.ArgumentParser(prog="mergesure", description=__doc__, epilog="'mergesure demo' runs on a made-up project. Exit code: 0 nothing left, 1 conflicts left, 2 error.")
    ap.add_argument("files", nargs="+", metavar="FILE")
    ap.add_argument("--write", action="store_true", help="settle the fairly sure ones in the file")
    ap.add_argument("--at", type=percent, metavar="PERCENT", help="how sure it must be, 50 to 100 (normally 78)")
    ap.add_argument("--json", action="store_true")
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
