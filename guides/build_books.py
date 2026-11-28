#!/usr/bin/env python3
"""Build the tutorial books (C++, Rust, Zig) from Markdown.

Layout per book (see BOOKS below):
    <dir>/src/index.md          front page text (intro, how to use the book)
    <dir>/src/NN-slug.md        one chapter per file, NN = chapter number
    <dir>/src/projects.md       the project catalog for the language
    -> <dir>/book/*.html        generated, one page per chapter + index + projects + map

Authoring conventions inside chapter Markdown:
    # Chapter Title                    first line, required
    :::why / :::watch / :::tip   ...   :::     callouts
    ```cpp  ```rust  ```zig             code (checked by verify_books.py)
    ```cpp-err / -nocheck / -frag       intentionally failing / not checked / fragment
    ## Exercises & Projects             everything after this heading is boxed
    ### ⭐ Project: Name                 picked up by the index and the map

Run:  python3 build_books.py            (all books)
      python3 build_books.py rust       (one book)
"""
import html
import pathlib
import re
import sys

import markdown

ROOT = pathlib.Path(__file__).resolve().parent

BOOKS = {
    "cpp": dict(dir="cpp-guide", title="Modern C++ for C Programmers",
                short="C++", accent="#2f6fb3",
                blurb="C++23 for people who learned C first. Verified with GCC 16."),
    "rust": dict(dir="rust-guide", title="Rust for C Programmers",
                 short="Rust", accent="#c2410c",
                 blurb="Rust for people who learned C first. Verified with rustc 1.100 (edition 2024)."),
    "zig": dict(dir="zig-guide", title="Zig for C Programmers",
                short="Zig", accent="#b7791f",
                blurb="Zig 0.17.1 for people who learned C first. Every complete example compile-verified."),
}

CSS = """
:root { --fg:#1f2328; --muted:#656d76; --line:#e4e7eb; --code-bg:#f6f8fa; --bg:#ffffff;
        --accent:ACCENT; --warn:#b42318; }
@media (prefers-color-scheme: dark) {
  :root { --fg:#e6edf3; --muted:#8d96a0; --line:#30363d; --code-bg:#161b22; --bg:#0d1117;
          --warn:#ff7b72; }
}
* { box-sizing:border-box; }
html { background:var(--bg); color:var(--fg); }
body { margin:0 auto; max-width:46rem; padding:3rem 1.5rem 5rem;
       font:16.5px/1.7 -apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif;
       -webkit-font-smoothing:antialiased; }
h1, h2, h3 { line-height:1.25; font-weight:600; letter-spacing:-0.01em; }
h1 { font-size:2rem; margin:.4rem 0 1.5rem; }
h2 { font-size:1.35rem; margin:2.6rem 0 .8rem; }
h3 { font-size:1.08rem; margin:2rem 0 .5rem; }
p, ul, ol { margin:0 0 1rem; }
li { margin:.2rem 0; }
a { color:var(--accent); text-decoration:none; }
a:hover { text-decoration:underline; }
strong { font-weight:600; }
code { font:.86em/1.5 ui-monospace, "JetBrains Mono", "SF Mono", Menlo, Consolas, monospace;
       font-variant-ligatures:none; font-feature-settings:"liga" 0, "calt" 0;
       background:var(--code-bg); padding:.1em .35em; border-radius:4px; }
pre { background:var(--code-bg); border:1px solid var(--line); border-radius:6px;
      padding:.9rem 1.1rem; overflow-x:auto; margin:0 0 1.2rem; font-size:.84rem; line-height:1.5; }
pre code { background:none; padding:0; font-size:inherit; line-height:inherit; }
pre.err { border-left:3px solid var(--warn); }
pre.err::before { content:"Does not compile (intentional)"; display:block; margin-bottom:.5rem;
      font:600 .7rem/1 -apple-system, "Segoe UI", sans-serif; letter-spacing:.06em;
      text-transform:uppercase; color:var(--warn); }
table { border-collapse:collapse; width:100%; margin:0 0 1.4rem; font-size:.92rem; }
th, td { text-align:left; vertical-align:top; padding:.45rem .7rem .45rem 0;
         border-bottom:1px solid var(--line); }
th { font-weight:600; border-bottom-width:2px; }
blockquote { margin:0 0 1rem; padding-left:1rem; border-left:3px solid var(--line); color:var(--muted); }
.why, .watch, .tip { margin:1.4rem 0; padding:.1rem 0 .1rem 1rem; border-left:3px solid var(--line); }
.why { border-left-color:var(--accent); }
.watch { border-left-color:var(--warn); }
.why::before, .watch::before, .tip::before { display:block; margin:.1rem 0 .3rem;
      font-size:.7rem; font-weight:600; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
.why::before { content:"Why it matters"; color:var(--accent); }
.watch::before { content:"Caution"; color:var(--warn); }
.tip::before { content:"Tip"; }
.why p:last-child, .watch p:last-child, .tip p:last-child { margin-bottom:0; }
.nav { display:flex; justify-content:space-between; gap:1rem; font-size:.85rem;
       color:var(--muted); padding-bottom:1rem; border-bottom:1px solid var(--line); }
.nav a { color:var(--muted); }
.nav a:hover { color:var(--fg); }
.nav.bottom { margin-top:4rem; padding:1rem 0 0; border-bottom:none; border-top:1px solid var(--line); }
.crumb { color:var(--muted); font-size:.8rem; letter-spacing:.04em; text-transform:uppercase; margin:2rem 0 0; }
.ex { margin-top:3.5rem; padding-top:.5rem; border-top:2px solid var(--fg); }
.ex h2 { margin-top:1rem; }
.ex h3 { font-size:.8rem; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin-top:1.8rem; }
.ex h3.project { font-size:1.08rem; letter-spacing:-0.01em; text-transform:none; color:var(--fg);
                 padding-top:1.2rem; border-top:1px solid var(--line); }
.toc { padding-left:1.6rem; }
.toc li { margin:.45rem 0; }
.toc .proj { display:block; color:var(--muted); font-size:.85rem; }
.meta { color:var(--muted); font-size:.92rem; }
"""

CALLOUT_RE = re.compile(r"^:::(why|watch|tip)\s*$(.*?)^:::\s*$", re.M | re.S)
FENCE_TAG_RE = re.compile(r"^```([a-z]+)(?:-(err|nocheck|frag))?\s*$", re.M)


def inline(title):
    """Escape a title and render `code` spans (titles are one-line Markdown)."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(title))


def plain(title):
    return title.replace("`", "")


def nest_lists(md_text):
    """Python-Markdown needs 4-space indentation for nested lists; the sources use 2.
    Double the indentation of indented list items outside fenced code blocks."""
    out, in_fence = [], False
    for line in md_text.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            m = re.match(r"^( +)([-*]|\d+\.) ", line)
            if m:
                line = " " * (len(m.group(1)) * 2) + line[len(m.group(1)):]
        out.append(line)
    return "\n".join(out)


def preprocess(md_text):
    md_text = nest_lists(md_text)
    md_text = CALLOUT_RE.sub(
        lambda m: f'<div class="{m.group(1)}" markdown="1">\n{m.group(2).strip()}\n\n</div>', md_text)
    # ```cpp-err -> ```cpp-err stays as language class "cpp-err"; fenced_code keeps it.
    return md_text


def render_md(md_text):
    md = markdown.Markdown(extensions=["fenced_code", "tables", "md_in_html", "sane_lists"])
    out = md.convert(preprocess(md_text))
    # mark intentionally-failing code blocks
    out = re.sub(r'<pre><code class="language-([a-z]+)-err">',
                 r'<pre class="err"><code class="language-\1">', out)
    out = re.sub(r'<code class="language-([a-z]+)-(?:nocheck|frag)">',
                 r'<code class="language-\1">', out)
    out = re.sub(r"<h3>⭐ (Project:[^<]*)</h3>", r'<h3 class="project">\1</h3>', out)
    return out.replace("⭐ ", "").replace(" ⭐", "").replace("⭐", "")   # markers are for parsing only


def page(book, title, body, nav_html=""):
    css = CSS.replace("ACCENT", book["accent"])
    return f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>{html.escape(title)} | {html.escape(book['title'])}</title>
<style>{css}</style></head><body>
{nav_html}
{body}
{nav_html.replace('class="nav"', 'class="nav bottom"')}
</body></html>
"""


def short(label):
    """'7. RAII: ...' -> 'Chapter 7'; other labels unchanged."""
    num = label.split(".", 1)[0]
    return f"Chapter {num}" if num.isdigit() else label


def nav(prev, nxt):
    left = (f'<a href="{prev[0]}" title="{html.escape(prev[1])}">← {html.escape(short(prev[1]))}</a>'
            if prev else "<span></span>")
    right = (f'<a href="{nxt[0]}" title="{html.escape(nxt[1])}">{html.escape(short(nxt[1]))} →</a>'
             if nxt else "<span></span>")
    return f'<div class="nav">{left}<a href="index.html">Contents</a>{right}</div>'


def load_chapters(src):
    chapters = []
    for f in sorted(src.glob("[0-9][0-9]-*.md")):
        text = f.read_text()
        first, _, rest = text.partition("\n")
        assert first.startswith("# "), f"{f}: first line must be '# Title'"
        num = int(f.name[:2])
        title = first[2:].strip()
        body, sep, ex = rest.partition("\n## Exercises & Projects")
        projects = re.findall(r"^### ⭐ Project:\s*(.+)$", ex, re.M)
        chapters.append(dict(num=num, title=title, slug=f.stem + ".html", body=body,
                             ex=("## Exercises & Projects" + ex) if sep else "",
                             projects=projects, file=f))
    return chapters


def build(key):
    book = BOOKS[key]
    base = ROOT / book["dir"]
    src, out = base / "src", base / "book"
    out.mkdir(exist_ok=True)
    chapters = load_chapters(src)

    for i, ch in enumerate(chapters):
        prev = (chapters[i - 1]["slug"], f"{chapters[i-1]['num']}. {plain(chapters[i-1]['title'])}") if i else None
        nxt = (chapters[i + 1]["slug"], f"{chapters[i+1]['num']}. {plain(chapters[i+1]['title'])}") \
            if i + 1 < len(chapters) else ("projects.html", "Project catalog")
        body = f'<p class="crumb">{html.escape(book["title"])} · Chapter {ch["num"]}</p>\n'
        body += f"<h1>{ch['num']}. {inline(ch['title'])}</h1>\n" + render_md(ch["body"])
        if ch["ex"]:
            body += '\n<section class="ex">\n' + render_md(ch["ex"]) + "\n</section>\n"
        (out / ch["slug"]).write_text(page(book, f"{ch['num']}. {plain(ch['title'])}", body, nav(prev, nxt)))

    # index / table of contents
    intro = (src / "index.md").read_text() if (src / "index.md").exists() else ""
    toc = ['<ol class="toc" start="%d">' % chapters[0]["num"]] if chapters else ["<ol>"]
    for ch in chapters:
        proj = ""
        if ch["projects"]:
            proj = ' <span class="proj">Project: ' + "; ".join(html.escape(p) for p in ch["projects"]) + "</span>"
        toc.append(f'<li><a href="{ch["slug"]}">{inline(ch["title"])}</a>{proj}</li>')
    toc.append("</ol>")
    body = f"<h1>{html.escape(book['title'])}</h1>\n<p class='meta'>{html.escape(book['blurb'])} " \
           f"<a href='../../index.html'>All guides</a> · " \
           f"<a href='../../../Programming%20%26%20Systems%20Roadmap%20v2.md'>Roadmap</a></p>\n"
    body += render_md(intro)
    body += "\n<h2>Contents</h2>\n" + "\n".join(toc)
    body += '\n<p class="meta">After the last chapter: <a href="projects.html">Project catalog</a> ' \
            '· <a href="map.html">Exercise map</a></p>'
    first = (chapters[0]["slug"], f"{chapters[0]['num']}. {chapters[0]['title']}") if chapters else None
    (out / "index.html").write_text(page(book, "Contents", body, nav(None, first)))

    # projects catalog
    if (src / "projects.md").exists():
        last = (chapters[-1]["slug"], f"{chapters[-1]['num']}. {chapters[-1]['title']}")
        body = render_md((src / "projects.md").read_text())
        (out / "projects.html").write_text(page(book, "Project catalog", body, nav(last, ("map.html", "Exercise map"))))

    # one-page map
    rows = ["<table><tr><th>#</th><th>Chapter</th><th>Drills</th><th>Exercises</th><th>Project</th></tr>"]
    for ch in chapters:
        ex = ch["ex"]
        d = len(re.findall(r"^\s*[-*] ", ex.split("### Exercises")[0].split("### Drills")[-1], re.M)) if "### Drills" in ex else 0
        e_part = ex.split("### Exercises")[1].split("### ⭐")[0] if "### Exercises" in ex else ""
        e = len(re.findall(r"^\s*\d+\. ", e_part, re.M))
        rows.append(f'<tr><td>{ch["num"]}</td><td><a href="{ch["slug"]}">{inline(ch["title"])}</a></td>'
                    f'<td>{d}</td><td>{e}</td><td>{html.escape("; ".join(ch["projects"])) or "none"}</td></tr>')
    rows.append("</table>")
    body = f"<h1>Exercise map: {book['short']}</h1>\n<p class='meta'>Every chapter, how many drills and " \
           "exercises it carries, and the project it ends with. Drills take minutes; exercises take a " \
           "sitting; projects take days and get a README.</p>\n" + "\n".join(rows)
    (out / "map.html").write_text(page(book, "Exercise map", body, nav(("projects.html", "Project catalog"), None)))
    print(f"{key}: {len(chapters)} chapters -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    for k in (sys.argv[1:] or BOOKS):
        build(k)
