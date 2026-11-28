#!/usr/bin/env python3
"""Build the tutorial books (C++, Rust, Zig) from Markdown.

Layout per book (see BOOKS below):
    <dir>/src/index.md          front page text (intro, how to use the book)
    <dir>/src/NN-slug.md        one chapter per file, NN = chapter number
    <dir>/src/projects.md       the project catalog for the language
    -> <dir>/book/*.html        generated, one page per chapter + index + projects + map

Authoring conventions inside chapter Markdown:
    # Chapter Title                    first line, required
    :::why / :::watch / :::tip / :::std   ...   :::     callouts (std = industry standard)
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
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

ROOT = pathlib.Path(__file__).resolve().parent

BOOKS = {
    "cpp": dict(dir="cpp-guide", title="Modern C++ for C Programmers",
                short="C++", accent=("#3b5bdb", "#91a7ff"),
                blurb="C++23 for people who learned C first. Verified with GCC 16."),
    "rust": dict(dir="rust-guide", title="Rust for C Programmers",
                 short="Rust", accent=("#b4441b", "#ff9e6b"),
                 blurb="Rust for people who learned C first. Verified with rustc 1.100 (edition 2024)."),
    "zig": dict(dir="zig-guide", title="Zig for C Programmers",
                short="Zig", accent=("#9a5f0a", "#f5b955"),
                blurb="Zig 0.17.1 for people who learned C first. Every complete example compile-verified."),
}

CALLOUT_RE = re.compile(r"^:::(why|watch|tip|std)\s*$(.*?)^:::\s*$", re.M | re.S)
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
    out = re.sub(r'(<pre(?: class="err")?>)<code class="language-([a-z0-9+]+)">(.*?)</code></pre>',
                 _highlight, out, flags=re.S)
    return out.replace("⭐ ", "").replace(" ⭐", "").replace("⭐", "")   # markers are for parsing only


_FORMATTER = HtmlFormatter(nowrap=True)


def _highlight(m):
    """Syntax-highlight one rendered code block with Pygments (short CSS classes,
    coloured by assets/guide.css)."""
    pre, lang, body = m.group(1), m.group(2), html.unescape(m.group(3))
    try:
        lexer = get_lexer_by_name({"sh": "bash", "text": "text"}.get(lang, lang), stripnl=False)
    except ClassNotFound:
        return m.group(0)
    return f'{pre}<code class="language-{lang}">{highlight(body, lexer, _FORMATTER).rstrip(chr(10))}</code></pre>'


def page(book, title, body, nav_html=""):
    light, dark = book["accent"]
    return f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>{html.escape(title)} | {html.escape(book['title'])}</title>
<link rel="stylesheet" href="../../assets/guide.css"/>
<style>:root {{ --accent:{light}; }} @media (prefers-color-scheme: dark) {{ :root {{ --accent:{dark}; }} }}</style>
</head><body class="g-page">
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


# Standalone pages rendered with the same template: (source, output, accent, title, crumb)
EXTRA_PAGES = [
    ("beej-c-guide/c-standards.md", "beej-c-guide/bgc/c-standards.html", ("#2563a8", "#79b8ff"),
     "C Standards and Conventions", "Beej's Guide to C · companion page"),
]


def build_extra():
    for src, dst, accent, title, crumb in EXTRA_PAGES:
        s = ROOT / src
        if not s.exists():
            continue
        book = dict(title=title, accent=accent)
        body = f'<p class="crumb">{html.escape(crumb)}</p>\n<h1>{html.escape(title)}</h1>\n'
        body += render_md(s.read_text().partition("\n")[2])     # first line is the '# Title'
        nav_html = ('<div class="nav"><a href="index.html">← Beej\'s Guide contents</a>'
                    '<a href="exercises-index.html">Exercise map</a><span></span></div>')
        (ROOT / dst).write_text(page(book, title, body, nav_html))
        print(f"page: {dst}")


if __name__ == "__main__":
    for k in (sys.argv[1:] or BOOKS):
        build(k)
    if not sys.argv[1:]:
        build_extra()
