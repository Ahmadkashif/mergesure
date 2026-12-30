import json
import re
from pathlib import Path

import pytest

from mergesure.cli import main, settle
from mergesure.judge import judge, weights
from mergesure.markers import BadMarkers, fill, find
from mergesure.options import Conflict, join_imports, options, same, weave

ROOT = Path(__file__).parent.parent
MADE_UP = ROOT / "src/mergesure/data/made-up/OrderDesk.java"
RESULT = json.loads((ROOT / "src/mergesure/data/result.json").read_text())


def L(*lines):
    return [l + "\n" for l in lines]


def clash(ours, base, theirs):
    middle = "" if base is None else f"||||||| before\n{base}"
    return f"<<<<<<< ours\n{ours}{middle}=======\n{theirs}>>>>>>> theirs\n"


SPACING = clash("    a(b);\n", "  a(b);\n", "\ta( b );\n")
HARD = clash("int x = price * 2;\n", "int x = price;\n", "long x = cost(price, tax);\n")


# 1. Reads both conflict styles, and refuses markers that don't pair up.
def test_reads_with_and_without_the_original():
    _, places = find("top\n" + clash("a\n", "o\n", "b\n") + "mid\n" + clash("c\n", None, "") + "end")
    assert [(p.conflict.ours, p.conflict.base, p.conflict.theirs) for p in places] == [(["a\n"], ["o\n"], ["b\n"]), (["c\n"], None, [])]
    assert places[0].conflict.after == ["mid\n"] and places[1].conflict.count == 2


@pytest.mark.parametrize("text", [
    "<<<<<<< a\nx\n", "<<<<<<< a\nx\n>>>>>>> b\n", ">>>>>>> b\n",
    "<<<<<<< a\n<<<<<<< a\nx\n=======\ny\n>>>>>>> b\n", "<<<<<<< a\nx\n=======\ny\n=======\nz\n>>>>>>> b\n"])
def test_broken_markers_leave_the_file_alone(text, tmp_path, capsys):
    with pytest.raises(BadMarkers):
        find(text)
    f = tmp_path / "A.java"
    f.write_text(text)
    assert main([str(f), "--write"]) == 2 and f.read_text() == text


def test_lines_that_only_look_like_markers():
    text = "// =======\n======= \n<<<<<<<<<\n  <<<<<<< x\n" + SPACING
    assert len(find(text)[1]) == 1


# 2. --write settles only the sure ones and keeps every other byte.
def test_write_touches_only_the_sure_ones(tmp_path, capsys):
    f = tmp_path / "A.java"
    f.write_bytes(b"caf\xe9 \r\n" + SPACING.encode() + b"tail\r\n" + HARD.encode() + b"no newline")
    assert main([str(f)]) == 1
    before = f.read_bytes()
    assert HARD.encode() in before and SPACING.encode() in before      # a look changes nothing
    assert main([str(f), "--write"]) == 1
    assert f.read_bytes() == b"caf\xe9 \r\n    a(b);\ntail\r\n" + HARD.encode() + b"no newline"
    assert [p.name for p in tmp_path.iterdir()] == ["A.java"]


def test_nothing_left_gives_exit_code_0(tmp_path, capsys):
    f = tmp_path / "A.java"
    f.write_text(SPACING)
    assert main([str(f), "--write"]) == 0 and f.read_text() == "    a(b);\n"


def test_fill_with_nothing_chosen_gives_the_text_back():
    text = MADE_UP.read_text()
    lines, places = find(text)
    assert fill(lines, places, {}) == text


# 3. Every option comes from the two sides, and joins are only offered when the edits don't touch.
def test_weave_joins_edits_to_different_words():
    c = Conflict(L("boil(cups, GENTLE);", "steep(leaves);"), L("boil(cups);", "steep(leaves, 3);"), L("boil(cups);", "steep(leaves);"))
    assert "".join(weave(c)) == "boil(cups, GENTLE);\nsteep(leaves, 3);\n"


def test_weave_refuses_edits_to_the_same_word_or_the_same_spot():
    assert weave(Conflict(L("max = 12"), L("max = 24"), L("max = 6"))) is None
    assert weave(Conflict(L("f(a, b)"), L("f(a, c)"), L("f(a)"))) is None


def test_imports_drop_what_one_side_removed():
    c = Conflict(L("import a;", "import c;"), L("import a;", "import b;", "import d;"), L("import a;", "import b;"))
    assert join_imports(c) == L("import a;", "import c;", "import d;")


def test_options_never_repeat_and_order_counts_outside_imports():
    kinds = [k for k, _ in options(Conflict(L("x();"), L("  x( );"), L("y();")))]
    assert kinds == ["ours", "ours+theirs"]
    assert same(L("import b;", "import a;"), L("import a;", "import b;")) and not same(L("b();", "a();"), L("a();", "b();"))


# 4. A chance and a reason for each, and the cut-off decides.
def test_reason_states_a_checked_fact():
    v = judge(Conflict(L("if(a){"), L("if (a || b) {"), L("if (a) {")))
    assert v.kind == "theirs" and v.reason == "Ours changed nothing here but the spacing."


def test_the_cut_off_decides(capsys):
    _, _, normal = settle(MADE_UP.read_text())
    _, _, strict = settle(MADE_UP.read_text(), 0.9)
    cut = weights()["base"]["cut"]
    assert all(v.sure == (v.chance >= cut) for v in normal)
    assert sum(v.sure for v in strict) < sum(v.sure for v in normal) < len(normal)


# 5. Without the original code, only spacing is settled.
def test_without_the_original_it_settles_only_spacing(tmp_path, capsys):
    f = tmp_path / "A.java"
    f.write_text(clash("a();\n", None, "a();\nb();\n") + clash("a();\n", None, "  a();\n"))
    main([str(f), "--at", "50", "--json"])
    assert [r["sure"] for r in json.loads(capsys.readouterr().out)] == [False, True]
    main([str(f)])
    assert "git checkout --conflict=diff3" in capsys.readouterr().out


def test_empty_sides_and_no_newline_at_the_end():
    _, places, verdicts = settle("<<<<<<< a\n||||||| o\nx\n=======\n>>>>>>> b")
    assert len(places) == 1 and verdicts[0].lines == []


# 6 and 7. The published numbers are the recorded ones, and the page stands alone.
def test_readme_numbers_match_the_record():
    text = (ROOT / "README.md").read_text()
    r = RESULT
    for n in (f"{r['conflicts']:,}", r["projects"], r["sure"]["answers"][1], r["sure"]["right"], r["two_rules"]["answers"][1], r["two_rules"]["right"],
              r["curve"]["mergesure"][5], r["curve"]["rule_ladder"][5], r["all_right"]["mergesure"], r["all_right"]["rule_ladder"], r["all_right"]["always_ours"],
              r["without_spacing_only"]["sure"]["right"], r["without_spacing_only"]["two_rules"]["right"], *r["interval95"]["sure_right"], *r["interval95"]["ahead_of_ladder_at_40"], *r["interval95"]["ahead_of_ladder_at_20"]):
        assert re.search(rf"(?<![\d.]){re.escape(str(n))}(?![\d]|\.\d)", text), n


def test_demo_page_is_self_contained_and_labelled(tmp_path, capsys):
    out = tmp_path / "index.html"
    assert main(["demo", "--out", str(out)]) == 0
    page = out.read_text()
    assert not re.search(r"(src|href)=[\"']?(https?:)?//|url\(|@import", page)
    assert "made-up" in page and "not proof" in page and "settled 18.7%" in capsys.readouterr().out


def test_names_inside_code_cannot_break_the_page(tmp_path):
    from mergesure.page import build
    page = build(clash('s = "<script>x</script>";\n', 's = "";\n', "</pre>\n"), RESULT)
    assert "<script>" not in page and "&lt;script&gt;" in page.replace('</mark>', '').replace('<mark class="o">', '')
