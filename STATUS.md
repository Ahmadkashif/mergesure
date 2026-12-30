# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: 21 passed.

**Demo:** `uv run mergesure demo`, offline, under a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. Reads both styles, refuses broken markers | `test_reads_with_and_without_the_original`, `test_broken_markers_leave_the_file_alone`, `test_lines_that_only_look_like_markers` |
| 2. Changes nothing by default, writes only the sure ones | `test_write_touches_only_the_sure_ones`, `test_fill_with_nothing_chosen_gives_the_text_back` |
| 3. Joins only when edits don't touch | `test_weave_joins_edits_to_different_words`, `test_weave_refuses_edits_to_the_same_word_or_the_same_spot`, `test_imports_drop_what_one_side_removed` |
| 4. A chance, a reason, a cut-off | `test_reason_states_a_checked_fact`, `test_the_cut_off_decides` |
| 5. Without the original, only spacing | `test_without_the_original_it_settles_only_spacing` |
| 6. Fair comparison on set-aside projects, scored once | `src/mergesure/data/result.json`, `study/frozen.sha256`, `test_readme_numbers_match_the_record` |
| 7. Self-contained, labelled page | `test_demo_page_is_self_contained_and_labelled`, page viewed at 1100 and 500 pixels wide |

**Known gaps**

- The sure part matches the developer 82.8% of the time, below the 85% it aimed at. "Sure" means likely, not certain.
- On the easiest sixth of conflicts, two simple rules do as well.
- Java only, and weak without the original code between the markers.
