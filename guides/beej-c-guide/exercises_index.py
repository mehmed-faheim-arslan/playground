#!/usr/bin/env python3
"""Generate bgc/exercises-index.html: a one-page map of every chapter's
exercises/projects, sorted by chapter number, with roadmap cross-references."""
import importlib.util, html, re
from pathlib import Path

BASE = Path(__file__).parent
BGC = BASE / "bgc"

def load_data():
    data = {}
    for mod in ("exercises_data_a", "exercises_data_b", "exercises_data_c"):
        spec = importlib.util.spec_from_file_location(mod, BASE / f"{mod}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        data.update(m.DATA)
    return data

def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s)

CHAP_TITLES = {}  # filled from chapter files' first <h1>

def chapter_title(slug):
    text = (BGC / slug).read_text(encoding="utf-8")
    m = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
    return strip_tags(m.group(1)).strip() if m else slug

def main():
    data = load_data()
    rows = []
    for slug, d in sorted(data.items(), key=lambda kv: kv[1]["num"]):
        slug = slug.strip()
        n_drills = len(d.get("drills", []))
        n_ex = len(d.get("exercises", []))
        p = d.get("project")
        parts = []
        if p:
            parts.append(f'⭐ <strong>{html.escape(p["name"])}</strong>')
        u = d.get("unlocked", [])
        if u:
            names = ", ".join(f'<a href="{c["url"]}">{html.escape(c["title"])}</a>' for c in u)
            parts.append(f'🔓 {names}')
        if d.get("optional") and not p:
            parts.append('<em>stretch / optional</em>')
        if not parts:
            parts.append("exercises only")
        kind = "<br/>".join(parts)
        if p:
            time = html.escape(p["time"])
            road = strip_tags(p["roadmap"])
        elif u:
            time = " · ".join(html.escape(c["time"]) for c in u)
            road = " · ".join(strip_tags(c["roadmap"]) for c in u)
        else:
            time, road = "—", ""
        title = chapter_title(slug)
        opt = ' <span class="opt">optional</span>' if d.get("optional") else ""
        rows.append(f"""<tr>
<td class="num">{d['num']}</td>
<td><a href="{slug}">{html.escape(title)}</a>{opt}<br/>
<span class="counts">{n_drills} drills · {n_ex} exercises</span></td>
<td class="proj">{kind}</td>
<td class="time">{time}</td>
<td class="road">{html.escape(road)}</td>
</tr>""")

    page = f"""<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Exercises &amp; Projects Index — Beej's Guide to C (local companion)</title>
  <style>
    html {{ color: #1a1a1a; background-color: #fdfdfd; }}
    body {{ margin: 0 auto; max-width: 60em; padding: 50px; line-height: 1.45; }}
    h1 {{ border-bottom: 3px solid #b0a48e; padding-bottom: .2em; }}
    table {{ border-collapse: collapse; width: 100%; font-size: .92em; }}
    th, td {{ border: 1px solid #d8cfc0; padding: .45em .6em; vertical-align: top; text-align: left; }}
    th {{ background: #f6f3ee; }}
    tr:nth-child(even) td {{ background: #faf8f4; }}
    .num {{ text-align: right; width: 2.5em; }}
    .counts {{ color: #777; font-size: .85em; }}
    .opt {{ font-size: .75em; color: #8a6d3b; }}
    .time {{ white-space: nowrap; }}
    .road {{ font-size: .85em; color: #555; }}
    .box {{ background: #f6f3ee; border: 1px solid #d8cfc0; border-radius: 6px;
           padding: .8em 1.2em; margin: 1.2em 0; }}
    code {{ background: #eee; padding: 0 .3em; border-radius: 3px; }}
    pre {{ background: #eee; padding: .8em; overflow-x: auto; border-radius: 4px; }}
  </style>
</head>
<body>
<h1>Exercises &amp; Projects Index</h1>
<p><strong>A locally added companion to <a href="index.html">Beej's Guide to C Programming</a>.</strong>
Each chapter page has an <em>“Exercises &amp; Projects”</em> section at the bottom:
short drills, one-sitting exercises, and — for key chapters — a ⭐ project with MVP,
extensions, and done-when criteria. Content follows
<a href="../../../Programming%20%26%20Systems%20Roadmap%20v2.md">Programming &amp; Systems Roadmap v2</a>
(the project-loop rules: MVP first, estimate every project, “compiles” ≠ finished,
README + tests + lessons learned, strict flags for the finishing pass).</p>

<div class="box">
<strong>Standard build line (roadmap §3):</strong>
<pre>cc -std=c17 -Wall -Wextra -Wpedantic -g -fsanitize=address,undefined -o program src/main.c</pre>
<strong>Playground workflow</strong> (roadmap §9): daily tries live in <code>~/_dev/playground</code> —
<code>make new PROJECT=name</code>, <code>make run PROJECT=name</code>, <code>make test PROJECT=name</code>.
Stage projects that outgrow a try graduate to their own repo under <code>~/_dev/c/</code>.
</div>

<p>Chapters marked <span class="opt">optional</span> are stretch material — do the drills,
skip the rest until a project needs them. Chapters 2–24 are the core path.</p>

<table>
<thead><tr><th>Ch</th><th>Chapter</th><th>Exercises / Project</th><th>Time</th><th>Roadmap</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>

<hr/>
<p style="color:#777;font-size:.85em">Generated by exercises_index.py from exercises_data_{{a,b,c}}.py.
Re-run after editing the data files: <code>python3 exercises_index.py</code> (the chapter sections
themselves are injected by <code>inject_exercises.py</code>). Original guide © Beej — content used
per his distribution terms; all exercise content is locally written.</p>
</body>
</html>"""
    (BGC / "exercises-index.html").write_text(page, encoding="utf-8")
    print(f"wrote {BGC / 'exercises-index.html'} ({len(rows)} chapters)")

if __name__ == "__main__":
    main()
