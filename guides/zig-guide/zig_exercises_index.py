#!/usr/bin/env python3
"""Generate exercises-index.html for the Zig reference companion:
one row per reference section with drills/exercises/projects, plus the
port-ladder summary. Mirrors the C bundle's index page."""
import html, importlib.util, re
from pathlib import Path

BASE = Path(__file__).parent
REF = BASE / "index.html"

SECTION_ORDER = [
 "Hello-World","Comments","Namespace","Identifiers","Values","Zig-Test","Variables",
 "Integers","Floats","Operators","Arrays","Vectors","Pointers","Slices","struct","enum","union",
 "opaque","Blocks","switch","while","for","if","defer","unreachable","noreturn",
 "Functions","Errors","Optionals","Casting","Zero-Bit-Types","Result-Location-Semantics",
 "comptime","Assembly","Atomics","Async-Functions","Builtin-Functions","Optimization-Mode",
 "Single-Threaded-Builds","Illegal-Behavior","Memory","Compile-Variables",
 "Compilation-Model","Zig-Build-System","C","WebAssembly","Targets","Style-Guide",
 "Source-Encoding","Keyword-Reference","Appendix",
]

def load_data():
    data = {}
    for mod in ("zig_exercises_data_a", "zig_exercises_data_b", "zig_exercises_data_c", "zig_exercises_data_d"):
        spec = importlib.util.spec_from_file_location(mod, BASE / f"{mod}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        data.update(m.DATA)
    return data

def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s)

def main():
    data = load_data()
    rows = []
    covered = 0
    for sid in SECTION_ORDER:
        d = data.get(sid)
        title = sid.replace("-", " ")
        if d:
            covered += 1
            parts = []
            if d.get("project"):
                parts.append(f'Project: <strong>{html.escape(d["project"]["name"])}</strong>')
            for c in d.get("unlocked", []):
                parts.append(f'Challenge: <a href="{c["url"]}">{html.escape(c["title"])}</a>')
            if d.get("optional") and not d.get("project"):
                parts.append('<em>stretch / optional</em>')
            if not parts:
                parts.append("exercises only")
            kind = "<br/>".join(parts)
            n = f'{len(d.get("drills", []))} drills · {len(d.get("exercises", []))} exercises'
            time = html.escape(d["project"]["time"]) if d.get("project") else \
                   " · ".join(html.escape(c["time"]) for c in d.get("unlocked", [])) or "none"
        else:
            kind = '<span style="color:#999">reference section, no companion</span>'
            n, time = "", "n/a"
        opt = ' <span class="opt">optional</span>' if d and d.get("optional") else ""
        rows.append(f"""<tr>
<td><a href="index.html#{sid}">{html.escape(title)}</a>{opt}<br/><span class="counts">{n}</span></td>
<td class="proj">{kind}</td><td class="time">{time}</td></tr>""")

    page = f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>Exercises &amp; Projects Index | Zig 0.17.1 Language Reference (local companion)</title>
<style>
:root {{ --fg:#1f2328; --muted:#656d76; --line:#e4e7eb; --code-bg:#f6f8fa; --bg:#fff; --accent:#b7791f; --warn:#b42318; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --fg:#e6edf3; --muted:#8d96a0; --line:#30363d; --code-bg:#161b22; --bg:#0d1117; --warn:#ff7b72; }}
}}
html {{ background:var(--bg); color:var(--fg); }}
body {{ margin:0 auto; max-width:62rem; padding:3rem 1.5rem 5rem;
       font:16.5px/1.7 -apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif; }}
h1, h2, h3, h4 {{ line-height:1.25; font-weight:600; }}
h1 {{ font-size:2rem; margin:.4rem 0 1.2rem; letter-spacing:-0.01em; }}
h2 {{ font-size:1.35rem; margin:2.6rem 0 .8rem; }}
h3 {{ font-size:1.1rem; margin:1.8rem 0 .4rem; }}
h4 {{ font-size:.8rem; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin:1.4rem 0 .4rem; }}
a {{ color:var(--accent); text-decoration:none; }}
a:hover {{ text-decoration:underline; }}
code {{ font:.86em/1.5 ui-monospace, "JetBrains Mono", Menlo, Consolas, monospace; background:var(--code-bg);
       padding:.1em .35em; border-radius:4px; font-variant-ligatures:none; }}
pre {{ background:var(--code-bg); border:1px solid var(--line); border-radius:6px; padding:.9rem 1.1rem;
      overflow-x:auto; font-size:.84rem; line-height:1.5; }}
pre code {{ background:none; padding:0; font-size:inherit; line-height:inherit; }}
table {{ border-collapse:collapse; width:100%; font-size:.92rem; margin:0 0 1.4rem; }}
th, td {{ text-align:left; vertical-align:top; padding:.45rem .7rem .45rem 0; border-bottom:1px solid var(--line); }}
th {{ font-weight:600; border-bottom-width:2px; }}
.nav, .meta, .tier, .counts {{ color:var(--muted); font-size:.88rem; }}

.box {{ margin:1.2rem 0; padding-left:1rem; border-left:3px solid var(--line); }}
.opt {{ font-size:.75rem; color:var(--muted); }}
.time {{ white-space:nowrap; }}
.num {{ color:var(--muted); }}
</style></head><body>
<h1>Zig 0.17.1 Reference: Exercises &amp; Projects Index</h1>
<p><strong>A locally added companion to the official
<a href="index.html">Zig Language Reference</a></strong> (offline copy of
<a href="https://ziglang.org/documentation/0.17.1/">ziglang.org/documentation/0.17.1</a>).
Each covered section ends with an <em>“Exercises &amp; Projects”</em> block: drills,
one-sitting exercises, and (at milestone sections) a project with MVP, extensions,
and done-when criteria. Content follows
<a href="../../Programming%20%26%20Systems%20Roadmap%20v2.md">Programming &amp; Systems Roadmap v2</a>
(MVP first, estimate everything, “compiles” ≠ finished, README per project).</p>
<p><strong>Reading order:</strong> start with the <a href="tutorial.html">friendly tutorial</a>
(Beej-style prose for C programmers: motivation before every concept, confusions anticipated),
keep this reference for the full rules, and pick builds from the
<a href="projects.html">project catalog</a> (distinctive Tier-1 projects + big phased capstones).</p>
<p><strong>Verified:</strong> every code idiom in the companion blocks was compiled/tested against
<code>zig 0.17.1</code> (the version this reference documents). If you upgrade Zig, re-verify:
Zig's std library moves fast (0.17's <code>std.Io</code> rework changed all file I/O).</p>

<div class="box">
<strong>Core loop:</strong> <code>zig test file.zig</code> is the default run command; every
exercise starts life as a test. Programs: <code>zig run file.zig -- args</code>.
Projects: <code>zig init</code> → <code>zig build</code> / <code>zig build test</code> / <code>zig build run</code>.
<strong>Playground:</strong> tries can live in <code>~/_dev/playground</code>
(<code>make new PROJECT=name KIND=zig</code>); the hexview port graduates to its own repo
under <code>~/_dev/zig/</code> per roadmap §9/§12.5.
</div>

<p>The project ladder (same shape as the C guide's, designed for porting):
<strong>calc</strong> (Operators) → <strong>conv</strong> (while) → <strong>vec</strong> (comptime) →
build.zig packaging (Zig-Build-System) → <strong>hexview-zig</strong> (C section, the roadmap's
official Stage-4.5 port project) → brainfuck/CHIP-8 port cards.</p>

<table>
<thead><tr><th>Reference section</th><th>Companion content</th><th>Time</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody></table>
<p style="color:#777;font-size:.85em">{covered} of {len(SECTION_ORDER)} listed sections carry a companion
block. Assembly/Atomics/Vectors/Source-Encoding/Keyword-Reference/Appendix are reference-only here.
Regenerate after editing data files: <code>python3 inject_zig_exercises.py &amp;&amp; python3 zig_exercises_index.py</code>.</p>
</body></html>"""
    (BASE / "exercises-index.html").write_text(page, encoding="utf-8")
    print(f"wrote exercises-index.html ({covered} companion sections)")

if __name__ == "__main__":
    main()
