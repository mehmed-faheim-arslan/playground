#!/usr/bin/env python3
"""Compile-check every complete code block in the books' Markdown sources.

A block is "complete" when it contains an entry point:
    cpp   -> 'int main'            g++ -std=c++23 (compiled + linked)
    rust  -> 'fn main' or #[test]  rustc --edition 2024 (type/borrow-checked)
    zig   -> 'pub fn main' / test  zig build-exe -fno-emit-bin / zig test
Tag suffixes:  -err      must FAIL to compile (the book shows it on purpose)
               -nocheck  skipped (needs external crates/hardware)
               -frag     skipped (a fragment, not a program)
Blocks without an entry point and without a tag are reported as fragments.

Usage: python3 verify_books.py [cpp|rust|zig|vim ...]
       (vim: ```lua and ```vim blocks run in `nvim --clean --headless`)
       BOOK_SRC=src-next python3 verify_books.py zig   # check a rewrite in progress
Rust is invoked through mise:  mise exec rust@1.100.1 -- rustc
"""
import concurrent.futures as cf
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
DIRS = {"cpp": "cpp-guide", "rust": "rust-guide", "zig": "zig-guide", "vim": "vim-guide"}
# block languages checked per book (default: the book key itself)
BLOCK_LANGS = {"vim": ("lua", "vim")}
# Neovim config snippets run in a clean instance: Lua with -l, Vimscript sourced in silent Ex mode
NVIM = {"lua": lambda f: ["nvim", "--clean", "--headless", "-l", str(f)],
        "vim": lambda f: ["nvim", "--clean", "--headless", "-es", "-u", "NONE", "-S", str(f), "+qa!"]}
FENCE = re.compile(r"^```([a-z]+)(?:-(err|nocheck|frag|avoid|prefer))?[ \t]*\n(.*?)^```", re.M | re.S)
RUSTC = ["mise", "exec", "rust@1.100.1", "--", "rustc"]


def entry(lang, code):
    return {"cpp": "int main" in code,
            "rust": "fn main" in code or "#[test]" in code,
            "zig": "pub fn main" in code or re.search(r'^test\s', code, re.M) is not None,
            "lua": True, "vim": True}.get(lang, False)


def check(job):
    lang, tag, code, where, tmp = job
    d = pathlib.Path(tempfile.mkdtemp(dir=tmp))
    if lang in NVIM:
        f = d / f"x.{lang}"; f.write_text(code)
        cmd = NVIM[lang](f)
    elif lang == "cpp":
        f = d / "x.cpp"; f.write_text(code)
        cmd = ["g++", "-std=c++23", "-Wall", "-Wextra", "-pthread", "-o", str(d / "x"), str(f)]
    elif lang == "rust":
        f = d / "x.rs"; f.write_text(code)
        base = RUSTC + ["--edition", "2024", "-A", "dead_code", "-A", "unused"]
        if "fn main" in code or tag == "err":
            cmd = base + ["--emit=metadata", "--out-dir", str(d), str(f)]
        else:   # test-only block: build the test harness and run it
            exe = d / "t"
            p = subprocess.run(base + ["--test", "-o", str(exe), str(f)],
                               capture_output=True, text=True, cwd=d, timeout=300)
            cmd = [str(exe), "-q"] if p.returncode == 0 else base + ["--test", str(f)]
    else:
        f = d / "x.zig"; f.write_text(code)
        libc = ["-lc"] if 'extern "c"' in code else []
        if "pub fn main" in code and tag != "err":
            cmd = ["zig", "build-exe", "-fno-emit-bin", *libc, str(f)]
        elif tag == "err":
            cmd = ["zig", "test", "--test-no-exec", "-fno-emit-bin", str(f)] if "pub fn main" not in code \
                else ["zig", "build-exe", "-fno-emit-bin", str(f)]
        else:
            cmd = ["zig", "test", str(f)]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=d, timeout=300)
    out = p.stderr or p.stdout
    ok = (p.returncode == 0) != (tag == "err")
    # an -err block that names its error code (e.g. E0382) must fail with exactly that code
    wanted = set(re.findall(r"E0\d{3}", code)) if tag == "err" else set()
    if ok and wanted and not all(w in out for w in wanted):
        ok = False
        out = f"expected {sorted(wanted)} but got:\n{out}"
    return ok, where, lang, tag, out[-1500:]


def main():
    langs = sys.argv[1:] or list(DIRS)
    tmp = tempfile.mkdtemp(prefix="verify-books-")
    jobs, frags, skipped = [], 0, 0
    for lang in langs:
        for md in sorted((ROOT / DIRS[lang] / os.environ.get("BOOK_SRC", "src")).glob("*.md")):
            text = md.read_text()
            for m in FENCE.finditer(text):
                blang, tag, code = m.group(1), m.group(2), m.group(3)
                if blang not in BLOCK_LANGS.get(lang, (lang,)):
                    continue
                line = text[:m.start()].count("\n") + 1
                where = f"{md.relative_to(ROOT)}:{line}"
                if tag in ("nocheck", "frag", "avoid", "prefer"):
                    skipped += 1
                elif tag == "err" or entry(blang, code):
                    jobs.append((blang, tag, code, where, tmp))
                else:
                    frags += 1
    bad = 0
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for ok, where, lang, tag, err in ex.map(check, jobs):
            if not ok:
                bad += 1
                what = "compiled but is tagged -err" if tag == "err" else "FAILED"
                print(f"\n✗ {where} ({lang}) {what}\n{err}")
    print(f"\nchecked {len(jobs)} blocks, {bad} problems; {frags} untagged fragments, {skipped} skipped")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
