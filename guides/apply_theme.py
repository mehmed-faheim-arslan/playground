#!/usr/bin/env python3
"""Put every guide page on the shared stylesheet (assets/guide.css).

* Our own static pages (hub, Zig tutorial, Zig project catalog): their inline <style>
  is replaced by the shared stylesheet; <body class="g-page"> gives the reading layout.
* Third-party pages (Beej's chapters, the official Zig reference): the stylesheet is
  linked after their own CSS between marker comments, and <body> gets a class so the
  theme's typography and colours apply while their layout stays.
* The book pages and the two exercise maps link the stylesheet themselves
  (build_books.py, exercises_index.py, zig_exercises_index.py).

Idempotent: re-running replaces the marked block. Run after re-extracting bgc.zip or
updating the Zig reference:  python3 apply_theme.py
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
ACCENTS = {"c": ("#2563a8", "#79b8ff"), "zig": ("#9a5f0a", "#f5b955"), "hub": ("#2563a8", "#79b8ff")}
START, END = "<!-- guide-theme:start -->", "<!-- guide-theme:end -->"


def head_block(css_href, accent):
    light, dark = ACCENTS[accent]
    reader = '<script defer src="../../assets/reader.js" data-book="C"></script>\n' if accent == "c" else ""
    if accent == "zig":
        reader = '<script defer src="../assets/reader.js" data-book="Zig"></script>\n'
    return (f'{START}\n{reader}<link rel="stylesheet" href="{css_href}"/>\n'
            f'<style>:root {{ --accent:{light}; }} '
            f'@media (prefers-color-scheme: dark) {{ :root {{ --accent:{dark}; }} }}</style>\n{END}\n')


def set_body_class(text, cls):
    def repl(m):
        attrs = m.group(1)
        attrs = re.sub(r'\s*class="[^"]*"', "", attrs)
        return f'<body class="{cls}"{attrs}>'
    return re.sub(r"<body([^>]*)>", repl, text, count=1)


def theme_upstream(path, css_href, accent, body_cls):
    t = path.read_text(encoding="utf-8")
    t = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n?", "", t, flags=re.S)
    t = t.replace("</head>", head_block(css_href, accent) + "</head>", 1)
    t = set_body_class(t, body_cls)
    path.write_text(t, encoding="utf-8")


def theme_own(path, css_href, accent):
    """Replace a page's inline stylesheet with the shared one."""
    t = path.read_text(encoding="utf-8")
    t = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n?", "", t, flags=re.S)
    t = re.sub(r"<style>.*?</style>", "", t, count=1, flags=re.S)
    # Page-specific styles must follow the shared defaults on every rebuild.
    offset = t.find('<link rel="stylesheet"')
    if offset == -1:
        offset = t.index("</head>")
    t = t[:offset] + head_block(css_href, accent) + t[offset:]
    t = set_body_class(t, "g-page")
    path.write_text(t, encoding="utf-8")


def main():
    theme_own(ROOT / "index.html", "assets/guide.css", "hub")
    theme_own(ROOT / "zig-guide/tutorial.html", "../assets/guide.css", "zig")
    theme_own(ROOT / "zig-guide/projects.html", "../assets/guide.css", "zig")
    n = 0
    for f in sorted((ROOT / "beej-c-guide/bgc").glob("*.html")):
        if f.name in ("exercises-index.html", "c-standards.html"):   # generated; link the theme themselves
            continue
        theme_upstream(f, "../../assets/guide.css", "c", "g-page g-beej")
        n += 1
    theme_upstream(ROOT / "zig-guide/index.html", "../assets/guide.css", "zig", "g-ref")
    print(f"themed: hub, zig tutorial, zig catalog, {n} Beej pages, Zig reference")


if __name__ == "__main__":
    main()
