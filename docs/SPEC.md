# mergesure: spec

**User:** a developer with a file full of merge conflicts.

**Core idea:** list the ways a conflict could be settled without writing new code, give each a chance fitted on real conflicts, and act only when the best one is likely enough.

## Criteria

1. It reads conflicts with or without the original code between the markers, and refuses a file whose markers don't pair up.
2. By default it changes nothing. With `--write` it settles only the sure conflicts and keeps every other byte.
3. The choices are: ours, theirs, both in either order, both sets of word edits joined, and joined imports. A join is offered only when the edits don't touch.
4. Each answer has a chance and a reason. The cut-off can be changed.
5. Without the original code, it settles only conflicts that differ in spacing.
6. It is measured on projects that were set aside before the design, and compared with the strongest chain of simple rules. If the rules are as good somewhere, the README says so.
7. `demo` works offline and writes one page. Made-up code is labelled, and no real conflict is in the repo.

## Out of scope

Writing new code, checking that the result compiles, running git, and conflicts about deleted or renamed files.
