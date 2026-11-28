#!/usr/bin/env python3
"""Build the Beej-style tutorial books (C++, Rust, Zig) from Markdown.

Layout per book (see BOOKS below):
    <dir>/src/index.md          front page text (intro, how to use the book)
    <dir>/src/NN-slug.md        one chapter per file, NN = chapter number
    <dir>/src/projects.md       the project catalog for the language
    -> <dir>/book/*.html        generated, one page per chapter + index + projects + map

Authoring conventions inside chapter Markdown:
    # Chapter Title                    first line, required
    :::why / :::watch / :::tip / :::beej   ...   :::     callout boxes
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
    "cpp": dict(dir="cpp-guide", title="Beej-Style Guide to Modern C++",
                short="C++", accent="#00599c", tint="#e8f0f8",
                blurb="C++23 for people who learned C first. Verified with GCC 16."),
    "rust": dict(dir="rust-guide", title="Beej-Style Guide to Rust",
                 short="Rust", accent="#b7410e", tint="#f8ece6",
                 blurb="Rust for people who learned C first. Verified with rustc 1.100 (edition 2024)."),
    "zig": dict(dir="zig-guide", title="Beej-Style Guide to Zig",
                short="Zig", accent="#f7a41d", tint="#fdf3e3",
                blurb="Zig 0.17.1 for people who learned C first. Every complete example compile-verified."),
}

CSS = """
html { color:#1a1a1a; background:#fdfdfd; }
body { margin:0 auto; max-width:46em; padding:40px 50px 80px; line-height:1.55;
       font-family: Georgia, 'Times New Roman', serif; font-size:17px; }
h1 { border-bottom:3px solid ACCENT; padding-bottom:.2em; line-height:1.2; }
h2 { margin-top:2em; border-bottom:1px solid #ddd; padding-bottom:.15em; }
h3 { margin-top:1.6em; }
code { background:#f2efe8; padding:0 .3em; border-radius:3px;
       font-family: ui-monospace, 'JetBrains Mono', monospace; font-size:.88em; }
pre { background:#272822; color:#ece9df; padding:.9em 1em; overflow-x:auto;
      border-radius:6px; font-size:.86em; line-height:1.42; }
pre code { background:none; color:inherit; padding:0; font-size:1em; }
pre.err { border-left:6px solid #c0392b; }
pre.err::before { content:"✗ does not compile — on purpose"; display:block;
      color:#ff9b8f; font-size:.85em; margin-bottom:.4em; font-family:sans-serif; }
table { border-collapse:collapse; margin:1em 0; font-size:.93em; }
th, td { border:1px solid #ccc; padding:.3em .6em; vertical-align:top; }
th { background:#f0f0f0; }
a { color:#a0522d; }
blockquote { border-left:4px solid #ccc; margin:1em 0; padding:.1em 1em; color:#444; }
.why, .watch, .tip, .beej { padding:.5em 1em; margin:1.1em 0; border-radius:0 6px 6px 0; }
.why { background:TINT; border-left:4px solid ACCENT; }
.watch { background:#fdeaea; border-left:4px solid #c0392b; }
.tip { background:#eef7ee; border-left:4px solid #2e8b57; }
.beej { background:#f3f0fa; border-left:4px solid #7a5cc0; font-style:italic; }
.why::before { content:"Why it matters — "; font-weight:bold; font-style:normal; }
.watch::before { content:"Watch out — "; font-weight:bold; color:#a02c1f; }
.tip::before { content:"Tip — "; font-weight:bold; color:#22693f; }
.why > p:first-child, .watch > p:first-child, .tip > p:first-child, .beej > p:first-child { display:inline; }
.nav { display:flex; justify-content:space-between; font-size:.9em; font-family:sans-serif;
       border-bottom:1px solid #eee; padding-bottom:.5em; margin-bottom:1em; }
.nav.bottom { border-top:1px solid #eee; border-bottom:none; padding-top:.6em; margin-top:3em; }
.nav a { text-decoration:none; }
.crumb { color:#777; font-family:sans-serif; font-size:.85em; }
.ex { border:2px solid ACCENT; border-radius:8px; padding:.2em 1.3em 1em; margin-top:3em;
      background:linear-gradient(TINT, #fff 6em); }
.ex h2 { border-bottom:2px solid ACCENT; margin-top:.8em; }
.ex h3 { margin-bottom:.3em; }
.ex h3.project { background:ACCENT; color:#fff; padding:.25em .6em; border-radius:4px; }
.ex li { margin:.25em 0; }
.toc li { margin:.35em 0; }
.toc .proj { color:#555; font-size:.9em; font-family:sans-serif; }
.meta { color:#666; font-size:.9em; }
"""

CALLOUT_RE = re.compile(r"^:::(why|watch|tip|beej)\s*$(.*?)^:::\s*$", re.M | re.S)
FENCE_TAG_RE = re.compile(r"^```([a-z]+)(?:-(err|nocheck|frag))?\s*$", re.M)


def inline(title):
    """Escape a title and render `code` spans (titles are one-line Markdown)."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(title))


def plain(title):
    return title.replace("`", "")


def preprocess(md_text):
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
    out = re.sub(r"<h3>(⭐ Project:[^<]*)</h3>", r'<h3 class="project">\1</h3>', out)
    return out


def page(book, title, body, nav_html=""):
    css = CSS.replace("ACCENT", book["accent"]).replace("TINT", book["tint"])
    return f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>{html.escape(title)} — {html.escape(book['title'])}</title>
<style>{css}</style></head><body>
{nav_html}
{body}
{nav_html.replace('class="nav"', 'class="nav bottom"')}
</body></html>
"""


def nav(prev, nxt):
    left = f'<a href="{prev[0]}">← {html.escape(prev[1])}</a>' if prev else "<span></span>"
    right = f'<a href="{nxt[0]}">{html.escape(nxt[1])} →</a>' if nxt else "<span></span>"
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
            proj = ' <span class="proj">— ⭐ ' + "; ".join(html.escape(p) for p in ch["projects"]) + "</span>"
        toc.append(f'<li><a href="{ch["slug"]}">{inline(ch["title"])}</a>{proj}</li>')
    toc.append("</ol>")
    body = f"<h1>{html.escape(book['title'])}</h1>\n<p class='meta'>{html.escape(book['blurb'])} " \
           f"Part of <a href='../../index.html'>the guides hub</a> · " \
           f"<a href='../../../Programming%20%26%20Systems%20Roadmap%20v2.md'>the roadmap</a>.</p>\n"
    body += render_md(intro)
    body += "\n<h2>Contents</h2>\n" + "\n".join(toc)
    body += '\n<p><strong>After the last chapter:</strong> <a href="projects.html">the project catalog</a> ' \
            '· <a href="map.html">one-page exercise map</a></p>'
    first = (chapters[0]["slug"], f"{chapters[0]['num']}. {chapters[0]['title']}") if chapters else None
    (out / "index.html").write_text(page(book, "Contents", body, nav(None, first)))

    # projects catalog
    if (src / "projects.md").exists():
        last = (chapters[-1]["slug"], f"{chapters[-1]['num']}. {chapters[-1]['title']}")
        body = render_md((src / "projects.md").read_text())
        (out / "projects.html").write_text(page(book, "Project catalog", body, nav(last, ("map.html", "Exercise map"))))

    # one-page map
    rows = ["<table><tr><th>#</th><th>Chapter</th><th>Drills</th><th>Exercises</th><th>⭐ Project</th></tr>"]
    for ch in chapters:
        ex = ch["ex"]
        d = len(re.findall(r"^\s*[-*] ", ex.split("### Exercises")[0].split("### Drills")[-1], re.M)) if "### Drills" in ex else 0
        e_part = ex.split("### Exercises")[1].split("### ⭐")[0] if "### Exercises" in ex else ""
        e = len(re.findall(r"^\s*\d+\. ", e_part, re.M))
        rows.append(f'<tr><td>{ch["num"]}</td><td><a href="{ch["slug"]}">{inline(ch["title"])}</a></td>'
                    f'<td>{d}</td><td>{e}</td><td>{html.escape("; ".join(ch["projects"])) or "—"}</td></tr>')
    rows.append("</table>")
    body = f"<h1>Exercise map — {book['short']}</h1>\n<p class='meta'>Every chapter, how many drills and " \
           "exercises it carries, and the ⭐ project it ends with. Drills take minutes; exercises take a " \
           "sitting; projects take days and get a README.</p>\n" + "\n".join(rows)
    (out / "map.html").write_text(page(book, "Exercise map", body, nav(("projects.html", "Project catalog"), None)))
    print(f"{key}: {len(chapters)} chapters -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    for k in (sys.argv[1:] or BOOKS):
        build(k)
