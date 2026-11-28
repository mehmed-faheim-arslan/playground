#!/usr/bin/env python3
"""Inject locally-written Exercises & Projects blocks into the Zig 0.17.1
language reference (single-page index.html), one block per section, inserted
right before the NEXT <h2> so each block lands at the end of its section.

Content: zig_exercises_data_{a,b,c}.py keyed by reference section id.
Idempotent: strip_old() removes a previously injected block before re-inserting.
"""
import html, importlib.util, re, sys
from pathlib import Path

BASE = Path(__file__).parent
REF = BASE / "index.html"
MARK = "ZIG-LOCAL-EXERCISES"

def load_data():
    data = {}
    for mod in ("zig_exercises_data_a", "zig_exercises_data_b", "zig_exercises_data_c", "zig_exercises_data_d"):
        spec = importlib.util.spec_from_file_location(mod, BASE / f"{mod}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        data.update(m.DATA)
    return data

def esc(s):
    return html.escape(s, quote=False)

def render(d):
    out = []
    out.append('<div class="zig-exercises">')
    opt = ' <span class="opt-tag">(stretch section, optional)</span>' if d.get("optional") else ""
    out.append(f'<h3 id="exercises-{MARK}">Exercises &amp; Projects{opt}</h3>')
    out.append('<p><em>Locally added study companion for this section, not part of the '
               'official reference. Aligned with '
               '<a href="../../Programming%20%26%20Systems%20Roadmap%20v2.md">'
               'Programming &amp; Systems Roadmap v2</a> (map: '
               '<a href="exercises-index.html">exercises-index.html</a>). '
               'All code idioms in this block were compile-verified against Zig 0.17.1. '
               'Default loop: <code>zig test</code>.</em></p>')

    if d.get("drills"):
        out.append('<h4>Drills <small>(minutes each)</small></h4><ol>')
        for item in d["drills"]:
            out.append(f"<li>{item}</li>")
        out.append("</ol>")
    if d.get("exercises"):
        out.append('<h4>Exercises <small>(one sitting each)</small></h4><ol>')
        for item in d["exercises"]:
            out.append(f"<li>{item}</li>")
        out.append("</ol>")

    p = d.get("project")
    if p:
        out.append(f'<h4>Project: {esc(p["name"])}</h4><dl>')
        out.append(f'<dt>Time</dt><dd>{esc(p["time"])}</dd>')
        out.append(f'<dt>Roadmap link</dt><dd>{p["roadmap"]}</dd>')
        out.append(f'<dt>Teaches</dt><dd>{esc(p["teaches"])}</dd>')
        out.append("</dl>")
        out.append("<p><strong>MVP:</strong></p><ol>")
        for s in p["mvp"]:
            out.append(f"<li>{s}</li>")
        out.append("</ol>")
        out.append("<p><strong>Extensions:</strong></p><ul>")
        for s in p["extensions"]:
            out.append(f"<li>{s}</li>")
        out.append("</ul>")
        out.append("<p><strong>Done when:</strong></p><ul>")
        for s in p["done"]:
            out.append(f"<li>{s}</li>")
        out.append("</ul>")
    elif d.get("note"):
        out.append(f"<p><strong>Note:</strong> {d['note']}</p>")

    u = d.get("unlocked")
    if u:
        out.append("<h4>Unlocked: coding challenges (port cards)</h4>")
        out.append("<p>Your C guide already specced these; now port them. Same spec, "
                   "new language; the test scripts on the site are language-neutral.</p>")
        for c in u:
            out.append(f'<div class="challenge"><h5>{esc(c["title"])} '
                       f'<small>(<a href="{c["url"]}">{c["url"].removeprefix("https://")}</a>)</small></h5>')
            out.append(f'<p class="cmeta">{esc(c["time"])} · {c["roadmap"]}</p>')
            out.append("<p><strong>Must be capable of:</strong></p><ol>")
            for s in c["spec"]:
                out.append(f"<li>{s}</li>")
            out.append("</ol>")
            if c.get("ext"):
                out.append("<p><strong>Extensions:</strong></p><ul>")
                for s in c["ext"]:
                    out.append(f"<li>{s}</li>")
                out.append("</ul>")
            out.append("</div>")
    out.append("</div>")
    return "\n".join(out)

CSS = """
  div.zig-exercises { margin:2.4em 0 1.2em; padding-top:.6em; border-top:2px solid currentColor; }
  div.zig-exercises h3 { margin-top:.6em; }
  div.zig-exercises h4 { font-size:.85em; letter-spacing:.05em; text-transform:uppercase; opacity:.7; margin:1.4em 0 .3em; }
  div.zig-exercises h4 small, div.zig-exercises h5 small { font-weight:normal; text-transform:none; letter-spacing:0; }
  div.zig-exercises dt { font-weight:600; float:left; clear:left; width:8em; }
  div.zig-exercises dd { margin:0 0 .3em 8.5em; }
  .opt-tag { font-size:.7em; opacity:.7; vertical-align:middle; font-weight:normal; }
  .challenge { border-left:3px solid #d0d7de; padding:.1em 0 .1em 1em; margin:.9em 0; }
  .challenge h5 { margin:.3em 0 .1em; }
  .challenge .cmeta { margin:0 0 .4em; opacity:.7; font-size:.88em; }
"""

H2_RE = re.compile(r'<h2 id="[^"]+"')

def strip_old(text):
    # Blocks are always inserted right before an '<h2 id=' (preceded by our
    # separator), so strip from the block open div up to that separator.
    # (the separator is consumed too, so re-injection is byte-for-byte idempotent)
    pat = re.compile(r'<div class="zig-exercises">.*?\n\n\n      (?=<h2 id=")', re.S)
    while True:
        text2 = pat.sub("", text, count=1)
        if text2 == text:
            return text
        text = text2

def inject(text, section_id, block):
    h2 = f'<h2 id="{section_id}"'
    start = text.find(h2)
    if start == -1:
        return text, f"FAILED: no <h2 id={section_id}>"
    nxt = H2_RE.search(text, start + len(h2))
    pos = nxt.start() if nxt else text.find("</main>")
    if pos == -1:
        return text, "FAILED: no next h2 and no </main>"
    return text[:pos] + block + "\n\n\n      " + text[pos:], "ok"

def main():
    data = load_data()
    text = REF.read_text(encoding="utf-8")
    if "div.zig-exercises" not in text:
        text = text.replace("</head>", "<style>" + CSS + "</style>\n</head>", 1)
    else:   # refresh our injected stylesheet (CSS contains no '<')
        text = re.sub(r"<style>[^<]*div\.zig-exercises[^<]*</style>", lambda m: "<style>" + CSS + "</style>", text, count=1)
    text = strip_old(text)
    ok, fail = [], []
    for sid, d in data.items():
        text, r = inject(text, sid, render(d))
        (ok if r == "ok" else fail).append((sid, r))
    REF.write_text(text, encoding="utf-8")
    print(f"sections: {len(ok)} ok, {len(fail)} failed")
    for sid, r in fail:
        print(f"  {sid}: {r}")

if __name__ == "__main__":
    sys.exit(main())
