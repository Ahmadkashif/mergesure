# mergesure

When two people change the same lines, git stops and asks you to choose, over and over. mergesure settles the clashes it is fairly sure about and leaves the rest to you, with its best guess and a reason. On unseen projects, about five in six of the clashes it settled matched what the developer did.

It runs on your computer. No language model is used, and nothing is sent anywhere.

![A made-up file with seven clashes, two of them settled](demo/screenshot.png)

## Quick start

```sh
uv run mergesure demo                      # a made-up file, under a second
uv run mergesure src/OrderDesk.java        # look only, changes nothing
uv run mergesure src/*.java --write        # settle the fairly sure ones
uv run mergesure src/*.java --at 90        # be stricter
```

```
OrderDesk.java:31  KEEP OURS  (94%)
    Both sides are the same code. Only the spacing differs.
OrderDesk.java:45  YOU DECIDE  (best guess: join both changes, 66%)
    The two sides changed different words, so both changes fit together.
```

The exit code is 0 when no conflict is left, 1 when some are, and 2 on an error. `--json` prints everything.

**It works best when git shows the original code too.** Turn that on with `git config --global merge.conflictStyle diff3`. For a file that is already in conflict, use `git checkout --conflict=diff3 FILE`, which resets the file to its unsettled state. Without the original, mergesure settles only clashes that differ in spacing.

## How it works

1. **List the choices.** Ours, theirs, both in either order, both sets of word edits joined, or the imports joined. A join is offered only when the edits don't touch.
2. **Score each one.** About 50 clues, such as "theirs only changed the spacing" or "this drops a word that ours added", go into small decision trees fitted on real conflicts.
3. **Act or stop.** From 78% up it counts as sure. That line was set on the fitting projects, where the sure part was right 85% of the time.

## Measured results

"Right" means the same code as the developer committed, ignoring spacing and the order of imports. The score is on 2,341 conflicts from 141 Java projects that were set aside, by a hash of their names, before anything was designed.

| | Conflicts settled | Right |
|---|---|---|
| **mergesure, sure part** | 18.7% | 82.8% |
| Two rules: only spacing differs, or one side changed only spacing | 15.5% | 82.0% |
| Keep the side that contains the other | 28.2% | 52.5% |

| Answering more, surest first | 20% | 40% | All |
|---|---|---|---|
| **mergesure** | 82.5% | 78.0% | 58.7% |
| Best chain of simple rules | 75.7% | 64.5% | 49.7% |
| Always keep ours | | | 35.3% |

**How to read this**

- **About one settled clash in six does not match the developer.** It aimed at 85% and got 82.8% (95% interval 78.7 to 86.5). Read the result before you commit.
- **On the easiest clashes, two simple rules are as good.** The gain comes after them: 13.5 points at 40% answered (10.1 to 17.3), and 7 at 20% (2.9 to 10.7).
- **Some clashes are trivial.** Leaving out those that differ only in spacing, the sure part is right 80.4% of the time, and the two rules 78.9%.
- **Its percentages held up.** Where it said 70 to 80%, it was right 76.0% of the time.
- **Without the original code it is much weaker**: 37.4% right on all conflicts. Its sure part was right only 74.5% of the time, so after seeing that I made it settle only spacing there. That is the one change to its choices made after the score. The choices in the tables are not affected.
- **An earlier look.** A rough trial, before this project was split, used the dataset's own small validation and test parts. Those are in the fitting part here, not in the score.

To repeat it: `sh scripts/fetch.sh`, then `uv run --group study python scripts/study.py final`. `study/frozen.sha256` lists the files as they were before the score.

## Limits

- Java only. It reads any text file, but the percentages were not tested on other languages.
- The developer's choice is not proof of a correct merge. Developers often drop one side's change, and nobody knows if they meant to.
- It never writes new code. In about one conflict in seven of the fitting part, none of its choices was what the developer did.
- It doesn't check that the result compiles.
- The dataset leaves out conflicts whose answer could not be found, about 14%, and sides longer than 30 lines.

## Data

[Java merge conflicts](https://huggingface.co/datasets/ModelTrainingProject/java-merge-conflicts), code under Apache 2.0, MIT and BSD licences. None of it is in this repo, only fitted weights and scores. See [DATA_LICENSES.md](DATA_LICENSES.md). Code is MIT.
