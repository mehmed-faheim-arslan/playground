#!/usr/bin/env python3
"""Inject locally-written Exercises & Projects sections into Beej's Guide to C
chapter HTML files, and generate exercises-index.html.

Content lives in exercises_data_{a,b,c}.py (chapter slug -> drills/exercises/project).
Idempotent: skips files already containing the INJECT_MARK comment.
"""
import html, importlib.util, re, sys
from pathlib import Path

BASE = Path(__file__).parent
BGC = BASE / "bgc"
MARK = "<!-- LOCAL-EXERCISES-INJECTED -->"

def load_data():
    data = {}
    for mod in ("exercises_data_a", "exercises_data_b", "exercises_data_c"):
        spec = importlib.util.spec_from_file_location(mod, BASE / f"{mod}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        data.update(m.DATA)
    return data

def esc(s):
    return html.escape(s, quote=False)

def render_chapter(slug, d):
    """Render one chapter's exercises section as HTML."""
    out = []
    out.append('<section class="local-exercises">')
    out.append(f"{MARK}")
    opt = ' <span class="opt-tag">(stretch chapter, optional)</span>' if d.get("optional") else ""
    out.append(f'<h2 data-number="x" id="exercises-projects">Exercises &amp; Projects{opt}</h2>')
    out.append('<p><em>Locally added study companion for this chapter, not part of '
               'Beej’s guide. Aligned with '
               '<a href="../../../Programming%20%26%20Systems%20Roadmap%20v2.md">'
               'Programming &amp; Systems Roadmap v2</a> (see <a href="exercises-index.html">the index</a>). '
               'Standard build line for everything below:</em></p>')
    out.append('<pre class="sourceCode bash"><code class="sourceCode bash">'
               'cc -std=c17 -Wall -Wextra -Wpedantic -g -fsanitize=address,undefined '
               '-o program src/main.c</code></pre>')

    if d.get("drills"):
        out.append('<h3 data-number="x.1" id="drills">Drills <small>(minutes each)</small></h3>')
        out.append("<ol>")
        for item in d["drills"]:
            out.append(f"<li>{item}</li>")
        out.append("</ol>")

    if d.get("exercises"):
        out.append('<h3 data-number="x.2" id="exercises">Exercises <small>(one sitting each)</small></h3>')
        out.append("<ol>")
        for item in d["exercises"]:
            out.append(f"<li>{item}</li>")
        out.append("</ol>")

    p = d.get("project")
    if p:
        out.append(f'<h3 data-number="x.3" id="project">Project: {esc(p["name"])}</h3>')
        out.append("<dl>")
        out.append(f'<dt>Time</dt><dd>{esc(p["time"])}</dd>')
        out.append(f'<dt>Roadmap link</dt><dd>{p["roadmap"]}</dd>')
        out.append(f'<dt>Teaches</dt><dd>{esc(p["teaches"])}</dd>')
        out.append("</dl>")
        out.append("<p><strong>MVP:</strong></p><ol>")
        for s in p["mvp"]:
            out.append(f"<li>{s}</li>")
        out.append("</ol>")
        out.append("<p><strong>Extensions (pick one or more after the MVP works):</strong></p><ul>")
        for s in p["extensions"]:
            out.append(f"<li>{s}</li>")
        out.append("</ul>")
        out.append("<p><strong>Done when:</strong></p><ul>")
        for s in p["done"]:
            out.append(f"<li>{s}</li>")
        out.append("</ul>")
    elif d.get("note"):
        out.append(f'<h3 data-number="x.3">Note</h3><p>{d["note"]}</p>')
    else:
        out.append("<p>No project in this chapter; the exercises above are the focus.</p>")

    u = d.get("unlocked")
    if u:
        out.append('<h3 data-number="x.4" id="unlocked-challenges">Unlocked: coding challenges</h3>')
        out.append('<p>These <a href="https://codingchallenges.fyi">codingchallenges.fyi</a> projects are now '
                   'within reach: the same skills as this chapter, with ready-made test scripts on the site. '
                   'Full spec at each link; must-be-capable-of summarized below. The roadmap rule applies: '
                   '<strong>pull a challenge when its stage arrives. Treat the list as a menu, not a checklist.</strong></p>')
        for c in u:
            out.append(f'<div class="challenge"><h4>{esc(c["title"])} '
                       f'<small>(<a href="{c["url"]}">{c["url"].removeprefix("https://")}</a>)</small></h4>')
            out.append(f'<p class="cmeta">{esc(c["time"])} · {c["roadmap"]}</p>')
            out.append('<p><strong>Must be capable of:</strong></p><ol>')
            for s in c["spec"]:
                out.append(f"<li>{s}</li>")
            out.append("</ol>")
            if c.get("ext"):
                out.append('<p><strong>Extensions:</strong></p><ul>')
                for s in c["ext"]:
                    out.append(f"<li>{s}</li>")
                out.append("</ul>")
            out.append("</div>")

    out.append("</section>")
    return "\n".join(out)

CSS = """
  /* local-exercises:start */
  section.local-exercises { margin:2.4em 0; padding-top:.6em; border-top:2px solid currentColor; }
  section.local-exercises h3 { font-size:.95em; letter-spacing:.04em; text-transform:uppercase; opacity:.75; }
  section.local-exercises h3#project { font-size:1.1em; letter-spacing:0; text-transform:none; opacity:1;
      padding-top:.8em; border-top:1px solid #d0d7de; }
  section.local-exercises h3 small { font-weight:normal; text-transform:none; letter-spacing:0; }
  section.local-exercises dt { font-weight:600; float:left; clear:left; width:8em; }
  section.local-exercises dd { margin:0 0 .3em 8.5em; }
  .opt-tag { font-size:.6em; opacity:.7; vertical-align:middle; font-weight:normal; }
  .challenge { border-left:3px solid #d0d7de; padding:.1em 0 .1em 1em; margin:1em 0; }
  .challenge h4 { margin:.3em 0 .1em; }
  .challenge h4 small { font-weight:normal; font-size:.75em; }
  .challenge .cmeta { margin:0 0 .5em; opacity:.7; font-size:.9em; }
  /* local-exercises:end */
"""

def strip_old(text):
    """Remove a previously injected section (it sits right before the footer)."""
    start = text.find('<section class="local-exercises">')
    if start == -1:
        return text, False
    end = text.find("</section>", start)
    if end == -1:
        return text, False
    # also drop the trailing newline we added after </section>
    tail = text[end + len("</section>"):]
    if tail.startswith("\n"):
        tail = tail[1:]
    return text[:start] + tail, True

def inject(slug, section_html):
    path = BGC / slug
    text = path.read_text(encoding="utf-8")
    text, stripped = strip_old(text)
    # Add CSS to the head (before first </style>)
    if "local-exercises:start" in text:      # refresh our marked stylesheet
        text = re.sub(r"\n  /\* local-exercises:start \*/.*?/\* local-exercises:end \*/\n",
                      lambda m: CSS, text, count=1, flags=re.S)
    elif "\n  section.local-exercises {" in text:   # first restyle: our old block runs to </style>
        i = text.find("\n  section.local-exercises {")
        text = text[:i] + CSS + text[text.find("</style>", i):]
    elif "section.local-exercises" not in text:
        text = text.replace("</style>", CSS + "</style>", 1)
    # Insert before the footer nav: the BG_NEW_CHAPTER comment + <hr><div ...center...
    anchor = '<hr><div style="text-align:center">'
    idx = text.rfind(anchor)
    if idx == -1:
        return "FAILED: footer anchor not found"
    text = text[:idx] + section_html + "\n" + text[idx:]
    path.write_text(text, encoding="utf-8")
    return "replaced old section" if stripped else "injected"

def main():
    data = load_data()
    ok, fail = [], []
    for slug, d in sorted(data.items(), key=lambda kv: kv[1]["num"]):
        slug = slug.strip()
        if not (BGC / slug).exists():
            fail.append((slug, "file not found")); continue
        r = inject(slug, render_chapter(slug, d))
        (ok if not r.startswith("FAILED") else fail).append((slug, r))
    print(f"injected: {len(ok)}, problems: {len(fail)}")
    for slug, r in fail:
        print(f"  {slug}: {r}")

if __name__ == "__main__":
    sys.exit(main())
