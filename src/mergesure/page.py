"""The demo: one page with a made-up file, and the recorded result on real conflicts."""
import argparse
import json
from difflib import SequenceMatcher
from html import escape
from importlib.resources import files
from pathlib import Path

from .cli import DO, settle
from .options import TOKEN

CSS = """
:root{--o:#b4460f;--t:#0b6a78;--ink:#22262b;--dim:#5d666f;--line:#d9dcd6;--bg:#f3f4ef;--ob:#fbe3d3;--tb:#d3ecee}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}
main{max-width:1020px;margin:auto;padding:36px 20px 60px}h1{font-size:44px;line-height:1.05;margin:0;letter-spacing:-.02em}
h1 b{color:var(--o)}h1 i{color:var(--t);font-style:normal}.lead{font-size:19px;max-width:660px;margin:12px 0 26px}
h2{font-size:23px;margin:46px 0 6px}p{margin:6px 0 14px;max-width:720px}.dim{color:var(--dim);font-size:14px}
.tally{display:flex;gap:4px;margin:0 0 8px}.tally a{flex:1;height:34px;border-radius:4px;display:grid;place-items:center;font-size:14px;font-weight:600;text-decoration:none;color:var(--ink);background:#fff;border:2px dashed #9aa29c}
.tally a.s{background:var(--ink);color:#fff;border:2px solid var(--ink)}
.clash{margin:26px 0 0;scroll-margin-top:12px}.lanes{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.lane{border-top:5px solid var(--o);background:#fff;min-width:0}.lane.t{border-color:var(--t)}
.lab{font-size:13px;font-weight:600;padding:6px 12px 0;color:var(--o)}.t .lab{color:var(--t)}
pre{margin:0;padding:6px 12px 12px;font:13px/1.5 ui-monospace,Menlo,Consolas,monospace;overflow-x:auto;white-space:pre;tab-size:4}
mark{background:var(--ob);color:inherit;border-radius:2px}.t mark,mark.t{background:var(--tb)}
.road{display:block;width:100%;height:34px}.out{width:min(100%,680px);margin:auto;background:#fff;border:2px solid var(--ink)}
.out.no{border:2px dashed #8b938d;background:transparent}.say{display:flex;gap:12px;align-items:baseline;padding:9px 12px;flex-wrap:wrap}
.say b{font-size:17px}.say span{color:var(--dim);font-size:14px}.why{padding:0 12px 9px;font-size:15px}.out pre{border-top:1px solid var(--line)}
.chart{background:#fff;padding:14px 12px 6px;border:1px solid var(--line);max-width:760px}.chart svg{width:100%;height:auto;display:block;font:13px system-ui,sans-serif}
table{border-collapse:collapse;background:#fff;font-size:15px;margin:10px 0}td,th{padding:7px 14px;border-bottom:1px solid var(--line);text-align:right}td:first-child,th:first-child{text-align:left}
@media(max-width:640px){h1{font-size:36px}.lanes{grid-template-columns:1fr;gap:8px}.road{height:22px}td,th{padding:7px 8px}.tally a{font-size:12px}}
"""


def paint(side, base, name):
    """Escape a side and mark the words it changed."""
    text = "".join(side)
    if not base:
        return f'<mark class="{name}">{escape(text)}</mark>' if text else '<span class="dim">(nothing)</span>'
    a, b = TOKEN.findall("".join(base)), TOKEN.findall(text)
    out = ""
    for tag, _, _, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        piece = escape("".join(b[k:l]))
        out += piece if tag == "equal" or not piece.strip() else f'<mark class="{name}">{piece}</mark>'
    return out


def road(v):
    """Two lanes that join when the tool is sure, and stop short when it is not."""
    if v.sure:
        both = v.kind not in ("ours", "theirs")
        o = "M250 0C250 22 490 8 490 34" if both or v.kind == "ours" else "M250 0V12"
        t = "M750 0C750 22 510 8 510 34" if both or v.kind == "theirs" else "M750 0V12"
    else:
        o, t = "M250 0C250 14 400 12 440 16", "M750 0C750 14 600 12 560 16"
    return ('<svg class="road" viewBox="0 0 1000 34" preserveAspectRatio="none" aria-hidden="true" fill="none" stroke-width="5">'
            f'<path d="{o}" stroke="#b4460f" vector-effect="non-scaling-stroke"/><path d="{t}" stroke="#0b6a78" vector-effect="non-scaling-stroke"/></svg>')


def clash(n, p, v):
    c, chance = p.conflict, round(100 * v.chance)
    if v.sure:
        out = (f'<div class="out"><div class="say"><b>Settled: {DO[v.kind]}</b><span>{chance}% sure</span></div><div class="why">{escape(v.reason)}</div>'
               f'<pre>{escape("".join(v.lines))}</pre></div>')
    else:
        out = (f'<div class="out no"><div class="say"><b>You decide</b><span>best guess: {DO[v.kind]}, {chance}%</span></div>'
               f'<div class="why">{escape(v.reason)}</div></div>')
    return (f'<section class="clash" id="c{n}"><h3>Clash {n}, line {p.start + 1}</h3><div class="lanes"><div class="lane"><div class="lab">Ours</div><pre>{paint(c.ours, c.base, "o")}</pre></div>'
            f'<div class="lane t"><div class="lab">Theirs</div><pre>{paint(c.theirs, c.base, "t")}</pre></div></div>{road(v)}{out}</section>')


def chart(r):
    x = lambda s: 52 + s * 610
    y = lambda v: 20 + (100 - v) * 3.6
    line = lambda k: " ".join(f"{x(s):.0f},{y(v):.0f}" for s, v in zip(r["levels"], r["curve"][k]))
    grid = "".join(f'<path d="M52 {y(v):.0f}H662" stroke="#e4e6e1"/><text x="44" y="{y(v) + 4:.0f}" text-anchor="end" fill="#5d666f">{v}%</text>' for v in (40, 60, 80, 100))
    ticks = "".join(f'<text x="{x(s):.0f}" y="256" text-anchor="middle" fill="#5d666f">{round(100 * s)}%</text>' for s in (0.05, 0.2, 0.4, 0.75, 1))
    cut = r["sure"]["answers"][1] / 100
    m, l = r["curve"]["mergesure"], r["curve"]["rule_ladder"]
    return (f'<div class="chart"><svg viewBox="0 0 690 284" role="img" aria-label="Share right against share of conflicts answered">{grid}{ticks}'
            f'<path d="M{x(cut):.0f} 20V238" stroke="#22262b" stroke-dasharray="4 4"/><text x="{x(cut) + 7:.0f}" y="230" fill="#22262b">settles up to here</text>'
            f'<polyline points="{line("rule_ladder")}" fill="none" stroke="#8b938d" stroke-width="3"/><polyline points="{line("mergesure")}" fill="none" stroke="#22262b" stroke-width="4"/>'
            f'<text x="{x(.5):.0f}" y="{y(m[6]) - 12:.0f}" fill="#22262b" font-weight="600">mergesure</text><text x="{x(.5):.0f}" y="{y(l[6]) + 24:.0f}" fill="#5d666f">simple rules</text>'
            '<text x="357" y="278" text-anchor="middle" fill="#5d666f">share of conflicts answered, surest first</text></svg></div>')


def build(text, r):
    _, places, verdicts = settle(text)
    n = sum(v.sure for v in verdicts)
    tally = "".join(f'<a class="{"s" if v.sure else ""}" href="#c{i}">{i}</a>' for i, v in enumerate(verdicts, 1))
    cards = "".join(clash(i, p, v) for i, (p, v) in enumerate(zip(places, verdicts), 1))
    s, two, everything, real, near = r["sure"], r["two_rules"], r["all_right"], r["without_spacing_only"], r["interval95"]
    bands = "".join(f"<tr><td>{round(100 * lo)} to {round(100 * hi)}%</td><td>{found}%</td><td>{k:,}</td></tr>" for lo, hi, k, _, found in r["said_and_found"])
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>mergesure</title><style>{CSS}</style></head><body><main>
<h1><b>merge</b><i>sure</i></h1>
<p class="lead">When two people change the same lines, git stops and asks you. mergesure settles the clashes it is fairly sure about and leaves the rest to you. About five in six it settled matched what the developer did.</p>
<div class="tally">{tally}</div><p class="dim">A made-up Java file with {len(places)} clashes. Dark: settled ({n}). Dashed: left for you ({len(places) - n}). The real code it was measured on is not shown.</p>
{cards}
<h2>How often does it do what the developer did?</h2>
<p>Measured on {r["conflicts"]:,} real conflicts from {r["projects"]} Java projects it had never seen. It settled {s["answers"][1]}% of them, and {s["right"]}% of those matched what the developer committed. So about one settled clash in six did not match. Look before you commit.</p>
{chart(r)}
<p>Two simple rules answer {two["answers"][1]}% of the conflicts and match {two["right"]}%, so for the easiest clashes they are about as good. mergesure pulls ahead after that. At 40% answered it matches {r["curve"]["mergesure"][5]}%, against {r["curve"]["rule_ladder"][5]}% for the best chain of simple rules I could write.</p>
<h2>Does its percentage mean anything?</h2>
<p>This is what it said on those projects, and how often it matched.</p>
<table><tr><th>It said</th><th>It matched</th><th>Clashes</th></tr>{bands}</table>
<p class="dim">A developer's choice is not proof of a correct merge. "Matched" ignores spacing, and the order of lines in a block of imports. No language model is used.</p>
</main></body></html>"""


def demo(argv=()):
    ap = argparse.ArgumentParser(prog="mergesure demo")
    ap.add_argument("--out", default="demo/index.html")
    a = ap.parse_args(argv)
    data = files("mergesure").joinpath("data")
    text = data.joinpath("made-up/OrderDesk.java").read_text()
    r = json.loads(data.joinpath("result.json").read_text())
    _, places, verdicts = settle(text)
    print("Made-up file OrderDesk.java")
    for p, v in zip(places, verdicts):
        head = f"SETTLED     {DO[v.kind]}" if v.sure else f"YOU DECIDE  best guess: {DO[v.kind]}"
        print(f"  line {p.start + 1:<4} {head}, {round(100 * v.chance)}%\n             {v.reason}")
    print(f"\nRecorded on {r['conflicts']:,} real conflicts from {r['projects']} unseen projects:")
    print(f"  mergesure settled {r['sure']['answers'][1]}%, and {r['sure']['right']}% of those match the developer")
    print(f"  two simple rules  {r['two_rules']['answers'][1]}%, {r['two_rules']['right']}% match")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(text, r))
    print(f"\nPage: {out}")
    return 0
