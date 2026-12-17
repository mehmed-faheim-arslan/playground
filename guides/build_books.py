#!/usr/bin/env python3
"""Build the tutorial books (C++, Rust, Zig, Vim) from Markdown.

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
    :::good Rule text  ```zig-avoid ...``` ```zig-prefer ...```  why  :::   good-practice idiom
    1. Step text. *Check: how to verify*   project build steps
    ## Exercises & Projects             everything after this heading is boxed
    ### ⭐ Project: Name                 picked up by the index and the map

Run:  python3 build_books.py            (all books)
      python3 build_books.py rust       (one book)
"""
import html
import pathlib
import os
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
    "vim": dict(dir="vim-guide", title="Vim to Neovim: A Practical Guide",
                short="Vim", accent=("#1f7a3a", "#6fd48a"),
                blurb="Modal editing from first keystroke to your own Neovim config. Verified against Neovim 0.12.6."),
}

CALLOUT_RE = re.compile(r"^:::(why|watch|tip|std)\s*$(.*?)^:::\s*$", re.M | re.S)
FENCE_TAG_RE = re.compile(r"^```([a-z]+)(?:-(err|nocheck|frag|avoid|prefer))?\s*$", re.M)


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


GOOD_RE = re.compile(r"^:::good[ \t]+(.+?)\s*$(.*?)^:::\s*$", re.M | re.S)


def preprocess(md_text):
    md_text = nest_lists(md_text)
    # :::good Rule  ...  :::   ->  a good-practice block (same look as the C guide's)
    md_text = GOOD_RE.sub(
        lambda m: f'<div class="practice" markdown="1">\n<p class="practice-rule" markdown="1">{m.group(1)}</p>\n\n'
                  f'{m.group(2).strip()}\n\n</div>', md_text)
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
    out = re.sub(r'<pre><code class="language-([a-z0-9+]+)-(avoid|prefer)">(.*?)</code></pre>',
                 lambda m: (f'<div class="practice-{m.group(2)}"><span class="practice-label">{m.group(2).title()}</span>'
                            + _code_block(False, m.group(1), html.unescape(m.group(3)), number=False) + "</div>"),
                 out, flags=re.S)
    out = re.sub(r'(<pre(?: class="err")?>)<code class="language-([a-z0-9+]+)">(.*?)</code></pre>',
                 _highlight, out, flags=re.S)
    out = re.sub(r"<em>Check: (.*?)</em>", r'<br/><span class="verify">Check: \1</span>', out)
    out = re.sub(r'<pre><code>(.*?)</code></pre>',      # untagged blocks (program output etc.)
                 lambda m: _code_block(False, "text", html.unescape(m.group(1))), out, flags=re.S)
    return out.replace("⭐ ", "").replace(" ⭐", "").replace("⭐", "")   # markers are for parsing only


_BLOCK = [0]          # code-block counter, reset per page (ids cb1, cb2, ...)


def _is_program(lang, code):
    """Complete programs get line numbers, like Beej's listings."""
    if lang in ("c", "cpp"):
        return "int main" in code
    if lang == "rust":
        return "fn main" in code or "#[test]" in code
    if lang == "zig":
        return "pub fn main" in code or re.search(r"^test\s", code, re.M) is not None
    return False


def _highlight(m):
    return _code_block("err" in m.group(1), m.group(2), html.unescape(m.group(3)))


def _code_block(err, lang, body, number=True):
    """Render one code block as Pandoc-style markup (the same structure Beej's guide
    uses), highlighted by Pygments; complete programs are line-numbered."""
    _BLOCK[0] += 1
    cb = f"cb{_BLOCK[0]}"
    try:
        lexer = get_lexer_by_name({"sh": "bash", "text": "text"}.get(lang, lang), stripnl=False)
    except ClassNotFound:
        lexer = get_lexer_by_name("text")
    # Pygments only emits per-line spans when it wraps its output; unwrap its <div><pre>.
    full = highlight(body.rstrip("\n") + "\n", lexer, HtmlFormatter(linespans=cb))
    out = full[full.index("<pre>") + 5: full.rindex("</pre>")]
    out = out.removeprefix("<span></span>")
    # Pandoc puts the newline *between* line spans; Pygments puts it inside them
    out = re.sub(r'\n</span>(?=<span id="|$)', '</span>\n', out).rstrip("\n")
    out = re.sub(rf'<span id="({cb}-\d+)">', r'<span id="\1"><a href="#\1" aria-hidden="true" tabindex="-1"></a>', out)
    numbered = number and _is_program(lang, body)
    classes = ["sourceCode"] + (["numberSource"] if numbered else []) + [lang] + (["numberLines"] if numbered else []) \
        + (["err"] if err else [])
    return (f'<div class="sourceCode" id="{cb}"><pre class="{' '.join(classes)}">'
            f'<code class="sourceCode {lang}">{out}</code></pre></div>')


def _slug(text):
    s = re.sub(r"<[^>]+>", "", text)
    s = re.sub(r"[^a-z0-9]+", "-", html.unescape(s).lower()).strip("-")
    return s or "section"


def number_sections(body_html, chnum):
    """Number h2/h3 like Pandoc does for Beej (7.1, 7.1.1); return (html, [(num, id, title)])."""
    sections, h2, h3, used = [], 0, 0, set()

    def repl(m):
        nonlocal h2, h3
        level, inner = m.group(1), m.group(2)
        if level == "2":
            h2 += 1; h3 = 0; num = f"{chnum}.{h2}"
        else:
            h3 += 1; num = f"{chnum}.{h2}.{h3}"
        sid = _slug(inner)
        while sid in used:
            sid += "-x"
        used.add(sid)
        if level == "2":
            sections.append((num, sid, inner))
        return (f'<h{level} data-number="{num}" id="{sid}">'
                f'<span class="header-section-number">{num}</span> {inner}</h{level}>')

    return re.sub(r"<h([23])>(.*?)</h\1>", repl, body_html), sections


def page(book, title, body, nav_html=""):
    light, dark = book["accent"]
    return f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>{html.escape(title)} | {html.escape(book['title'])}</title>
<link rel="stylesheet" href="../../assets/guide.css"/>
<script defer src="../../assets/reader.js" data-book="{book.get('short', 'C')}"></script>
<style>:root {{ --accent:{light}; }} @media (prefers-color-scheme: dark) {{ :root {{ --accent:{dark}; }} }}</style>
</head><body class="g-page">
{nav_html}<hr/>
{body}
<hr/>{nav_html}
</body></html>
"""


def short(label):
    """'7. RAII: ...' -> 'Chapter 7'; other labels unchanged."""
    num = label.split(".", 1)[0]
    return f"Chapter {num}" if num.isdigit() else label


def nav(prev, nxt):
    """Beej's navigation bar: Prev | Contents | Next, centered."""
    left = (f'<span><a href="{prev[0]}" rel="prev" title="{html.escape(prev[1])}">Prev</a> | </span>'
            if prev else "")
    right = (f'<span> | <a href="{nxt[0]}" rel="next" title="{html.escape(nxt[1])}">Next</a></span>'
             if nxt else "")
    return f'<div style="text-align:center">{left}<a href="index.html">Contents</a>{right}</div>'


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
    # BOOK_SRC / BOOK_OUT (directory names inside the guide) build a rewrite in progress
    src, out = base / os.environ.get("BOOK_SRC", "src"), base / os.environ.get("BOOK_OUT", "book")
    out.mkdir(exist_ok=True)
    chapters = load_chapters(src)

    for i, ch in enumerate(chapters):
        prev = (chapters[i - 1]["slug"], f"{chapters[i-1]['num']}. {plain(chapters[i-1]['title'])}") if i else None
        nxt = (chapters[i + 1]["slug"], f"{chapters[i+1]['num']}. {plain(chapters[i+1]['title'])}") \
            if i + 1 < len(chapters) else ("projects.html", "Project catalog")
        _BLOCK[0] = 0
        numbered, ch["sections"] = number_sections(render_md(ch["body"]), ch["num"])
        body = (f'<h1 data-number="{ch["num"]}" id="{_slug(ch["title"])}">'
                f'<span class="header-section-number">{ch["num"]}</span> {inline(ch["title"])}</h1>\n') + numbered
        if ch["ex"]:
            ex_html = render_md(ch["ex"]).replace("<h2>Exercises &amp; Projects</h2>",
                                                  '<h2 id="exercises-projects">Exercises &amp; Projects</h2>', 1)
            body += '\n<section class="ex">\n' + ex_html + "\n</section>\n"
        (out / ch["slug"]).write_text(page(book, f"{ch['num']}. {plain(ch['title'])}", body, nav(prev, nxt)))

    # index / table of contents
    intro = (src / "index.md").read_text() if (src / "index.md").exists() else ""
    toc = ['<nav id="TOC"><ul>']
    for ch in chapters:
        toc.append(f'<li><a href="{ch["slug"]}"><span class="toc-section-number">{ch["num"]}</span> '
                   f'{inline(ch["title"])}</a><ul>')
        for num, sid, title in ch.get("sections", []):
            toc.append(f'<li><a href="{ch["slug"]}#{sid}"><span class="toc-section-number">{num}</span> {title}</a></li>')
        if ch["projects"]:
            toc.append(f'<li class="toc-project"><a href="{ch["slug"]}#exercises-projects">Project: '
                       + "; ".join(html.escape(p) for p in ch["projects"]) + "</a></li>")
        toc.append("</ul></li>")
    toc.append("</ul></nav>")
    body = f"<h1>{html.escape(book['title'])}</h1>\n<p class='meta'>{html.escape(book['blurb'])} " \
           f"<a href='../../index.html'>All guides</a> · " \
           f"<a href='../../roadmap.html'>Roadmap</a></p>\n"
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
        _BLOCK[0] = 0
        body = f'<p class="crumb">{html.escape(crumb)}</p>\n<h1>{html.escape(title)}</h1>\n'
        body += render_md(s.read_text().partition("\n")[2])     # first line is the '# Title'
        nav_html = ('<div style="text-align:center"><a href="index.html">Contents</a>'
                    '<span> | <a href="exercises-index.html">Exercise map</a></span></div>')
        (ROOT / dst).write_text(page(book, title, body, nav_html))
        print(f"page: {dst}")


def build_roadmap():
    source = ROOT.parent / "Programming & Systems Roadmap v2.md"
    _, _, text = source.read_text().partition("\n")
    # Use the section numbers in the document as permanent links.
    def section_id(title, separator):
        number = re.match(r"^(\d+)\. ", title)
        return "section-" + number[1] if number else _slug(title)

    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists", "toc"],
                           extension_configs={"toc": {"slugify": section_id, "toc_depth": 2}})
    body = md.convert(text)
    # Replace the source's two-column contents table with the linked outline.
    start = body.index("<table>")
    end = body.index("</table>", start) + len("</table>")
    body = body[:start] + '<nav id="sections" aria-label="Roadmap sections">' + md.toc + '</nav>' + body[end:]
    (ROOT / "roadmap.html").write_text(f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Study roadmap · Systems Library</title>
<link rel="stylesheet" href="assets/guide.css">
<link rel="stylesheet" href="assets/roadmap.css">
</head><body class="g-page roadmap">
<nav class="book-menu"><a href="index.html">← Library</a><a href="#sections">Sections ↓</a>
<a href="../Programming%20%26%20Systems%20Roadmap%20v2.md">Markdown source</a></nav>
<header><p>Programming &amp; Systems Engineering</p>
<h1>Study <em>roadmap</em></h1>
<div class="book-actions"><a href="#section-11">Start the path →</a>
<a href="#section-14">Project playbooks</a></div></header>
<main>{body}</main>
</body></html>
""")


if __name__ == "__main__":
    for k in (sys.argv[1:] or BOOKS):
        build(k)
    if not sys.argv[1:]:
        build_extra()
        build_roadmap()
