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
    # real chapter headings carry data-number="N"; a CSS comment in Beej's page mentions
    # "<h1 data-number>" in prose, which a looser pattern would match first
    m = re.search(r'<h1 data-number="[^"]*"[^>]*>(.*?)</h1>', text, re.S) or \
        re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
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
            parts.append(f'Project: <strong>{html.escape(p["name"])}</strong>')
        u = d.get("unlocked", [])
        if u:
            names = ", ".join(f'<a href="{c["url"]}">{html.escape(c["title"])}</a>' for c in u)
            parts.append(f'Challenges: {names}')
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
            time, road = "n/a", ""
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
  <title>Exercises &amp; Projects Index | Beej's Guide to C (local companion)</title>
  <style>
:root {{ --fg:#1f2328; --muted:#656d76; --line:#e4e7eb; --code-bg:#f6f8fa; --bg:#fff; --accent:#2f6fb3; --warn:#b42318; }}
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
</style>
</head>
<body>
<h1>Exercises &amp; Projects Index</h1>
<p><strong>A locally added companion to <a href="index.html">Beej's Guide to C Programming</a>.</strong>
Each chapter page has an <em>“Exercises &amp; Projects”</em> section at the bottom:
short drills, one-sitting exercises, and (for key chapters) a project with MVP,
extensions, and done-when criteria. Content follows
<a href="../../../Programming%20%26%20Systems%20Roadmap%20v2.md">Programming &amp; Systems Roadmap v2</a>
(the project-loop rules: MVP first, estimate every project, “compiles” ≠ finished,
README + tests + lessons learned, strict flags for the finishing pass).</p>

<div class="box">
<strong>Standard build line (roadmap §3):</strong>
<pre>cc -std=c17 -Wall -Wextra -Wpedantic -g -fsanitize=address,undefined -o program src/main.c</pre>
<strong>Playground workflow</strong> (roadmap §9): daily tries live in <code>~/_dev/playground</code>:
<code>make new PROJECT=name</code>, <code>make run PROJECT=name</code>, <code>make test PROJECT=name</code>.
Stage projects that outgrow a try graduate to their own repo under <code>~/_dev/c/</code>.
</div>

<p>Chapters marked <span class="opt">optional</span> are stretch material; do the drills,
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
themselves are injected by <code>inject_exercises.py</code>). Original guide © Beej; content used
per his distribution terms; all exercise content is locally written.</p>
</body>
</html>"""
    (BGC / "exercises-index.html").write_text(page, encoding="utf-8")
    print(f"wrote {BGC / 'exercises-index.html'} ({len(rows)} chapters)")

if __name__ == "__main__":
    main()
