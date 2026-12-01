#!/usr/bin/env python3
"""Hands-on exercises for "Vim to Neovim: A Practical Guide".

    python3 practice.py              list every exercise
    python3 practice.py 04           list chapter 4's exercises
    python3 practice.py 04.2         do exercise 4.2

Edit exercises (Part I) open a scratch copy of the start text in
`nvim --clean`, with the target in a read-only split on the right. Edit the
left window until it matches, then save and quit (ZZ or :wq). The runner
compares the file with the target and counts your keystrokes, saving and
quitting included, against par: the length of a reference solution that uses
only what the book has taught up to that chapter.

Config exercises (Part II) check your own config: they start
`NVIM_APPNAME=nvim-mine nvim --headless` (chapter 16's practice config; use
--app NAME for another) and run a small Lua test against it.

Nothing is written outside a temporary directory. There are no solutions in
this folder (the book's rule 1): if you're stuck, re-read the chapter.

    --replay FILE   feed raw keys from FILE instead of the keyboard (nvim -s),
                    for checking that exercises are solvable
"""
import argparse
import difflib
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True  # keep __pycache__ out of the guide folder
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from exercises import EXERCISES  # noqa: E402

BY_ID = {e["id"]: e for e in EXERCISES}


def count_keys(raw: bytes) -> int:
    """Keys in an `nvim -W` log. Special keys (arrows, <S-Tab>, mouse) are
    stored as 0x80 plus two bytes and count as one key."""
    n = i = 0
    while i < len(raw):
        i += 3 if raw[i] == 0x80 else 1
        n += 1
    return n


def chapter_of(ex_id):
    return ex_id.split(".")[0]


def list_exercises(chapter=None):
    last = None
    for e in EXERCISES:
        ch = chapter_of(e["id"])
        if chapter and ch != chapter:
            continue
        if ch != last:
            print(f"\nChapter {int(ch)}")
            last = ch
        kind = f"par {e['par']}" if e.get("kind", "edit") == "edit" else "config"
        print(f"  {e['id']:<6} {e['title']:<46} {kind}")
    print("\nRun one with: python3 practice.py <id>")


def files_of(e):
    """{name: (start, target)} for an edit exercise."""
    if "files" in e:
        return e["files"]
    return {f"exercise.{e.get('ext', 'txt')}": (e["start"], e["target"])}


def run_edit(e, replay=None):
    files = files_of(e)
    with tempfile.TemporaryDirectory(prefix="vimpractice-") as d:
        d = pathlib.Path(d)
        for name, (start, target) in files.items():
            (d / name).parent.mkdir(parents=True, exist_ok=True)
            (d / name).write_text(start)
        log = d.parent / (d.name + ".keys")
        line, col = e.get("cursor", (1, 1))
        cmd = ["nvim", "--clean", "-n", "-i", "NONE", "-W", str(log)]
        if replay:
            cmd += ["-s", str(replay)]
        cmd += list(files)
        setup = list(e.get("setup", []))
        if len(files) == 1:
            # Show the target read-only on the right; leaving the exercise
            # window closes it too, so ZZ and :wq still exit in one go.
            tgt = d / ".target"
            tgt.write_text(next(iter(files.values()))[1])
            ft = "setfiletype " + e["ext"] if "ext" in e else ""
            setup.append(f"rightbelow vsplit {tgt} | setlocal nomodifiable readonly nonumber | {ft}")
            setup.append("wincmd p | autocmd QuitPre <buffer> silent! only")
        setup.append(f"call cursor({line}, {col})")
        for c in setup:
            cmd += ["-c", c]
        subprocess.run(cmd, cwd=d)
        keys = count_keys(log.read_bytes()) if log.exists() else 0
        log.unlink(missing_ok=True)

        ok = True
        for name, (start, target) in files.items():
            got = (d / name).read_text() if (d / name).exists() else ""
            if got.rstrip("\n") != target.rstrip("\n"):
                ok = False
                print(f"\n✗ {name} doesn't match the target:")
                sys.stdout.writelines(difflib.unified_diff(
                    target.splitlines(True), got.splitlines(True), "target", "yours"))
    if not ok:
        print(f"\nNot yet. Try again: python3 practice.py {e['id']}")
        return False
    par = e["par"]
    verdict = "under par!" if keys < par else "par" if keys == par else f"{keys - par} over par"
    print(f"\n✓ {e['id']} {e['title']}: {keys} keys (par {par}, {verdict})")
    return True


CHECK_WRAPPER = r"""
local ok, res = pcall(dofile, %(check)r)
local f = io.open(%(out)r, "w")
if ok and res == true then f:write("PASS") else f:write(tostring(res)) end
f:close()
vim.cmd("qa!")
"""


def run_config(e, app):
    cfg = pathlib.Path(os.environ.get("XDG_CONFIG_HOME", pathlib.Path.home() / ".config")) / app
    if not (cfg / "init.lua").exists() and not (cfg / "init.vim").exists():
        print(f"No config at {cfg}. Chapter 16 sets one up; or pass --app NAME.")
        return False
    with tempfile.TemporaryDirectory(prefix="vimpractice-") as d:
        d = pathlib.Path(d)
        check, out, wrap = d / "check.lua", d / "result", d / "wrap.lua"
        check.write_text(e["check"])
        wrap.write_text(CHECK_WRAPPER % {"check": str(check), "out": str(out)})
        env = dict(os.environ, NVIM_APPNAME=app)
        p = subprocess.run(["nvim", "--headless", "-c", f"luafile {wrap}"],
                           env=env, cwd=d, capture_output=True, text=True, timeout=60)
        result = out.read_text() if out.exists() else "your config didn't finish loading"
    if result == "PASS":
        print(f"✓ {e['id']} {e['title']}")
        return True
    print(f"✗ {e['id']} {e['title']}: {result}")
    if p.stderr.strip():
        print("\nnvim said:\n" + p.stderr.strip())
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("id", nargs="?", help="chapter (04) or exercise (04.2)")
    ap.add_argument("--app", default="nvim-mine", help="NVIM_APPNAME for config exercises")
    ap.add_argument("--replay", type=pathlib.Path, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if not shutil.which("nvim"):
        sys.exit("nvim isn't on PATH")
    if a.id is None or "." not in a.id:
        ch = a.id.zfill(2) if a.id else None
        if ch and not any(chapter_of(x) == ch for x in BY_ID):
            sys.exit(f"no exercises for chapter {a.id}")
        list_exercises(ch)
        return
    ch, n = a.id.split(".", 1)
    e = BY_ID.get(f"{ch.zfill(2)}.{n}")
    if not e:
        sys.exit(f"no exercise {a.id} (python3 practice.py lists them)")
    print(f"\n{e['id']} {e['title']}\n\n{e['task'].strip()}\n")
    if e.get("kind", "edit") == "config":
        ok = run_config(e, a.app)
    else:
        if not a.replay:
            input("Press Enter to start (save and quit when the left side matches the right) ")
        ok = run_edit(e, a.replay)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
