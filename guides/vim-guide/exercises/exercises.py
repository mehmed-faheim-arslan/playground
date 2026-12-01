# Exercise data for practice.py. Two kinds:
#
#   edit (default): id, title, task, start, target, par
#       optional: cursor (line, col), ext (sets the filetype), setup (Ex
#       commands run before you start; not counted), files ({name: (start,
#       target)} instead of start/target, for multi-file exercises)
#   config: id, title, task, check (Lua run inside your config; return true
#       to pass, or a string saying what's missing)
#
# par is the keystroke count of a reference solution that uses only what the
# book has taught up to that chapter, saving and quitting included (ZZ = 2).
# The solutions aren't in this folder.


def lines(*ls):
    return "\n".join(ls) + "\n"


EXERCISES = [

# ---------------------------------------------------------------- chapter 2
{"id": "02.1", "title": "Swap the typos", "par": 11,
 "task": "Fix 'Teh' and 'quikc'. Two characters are in the wrong order in each. "
         "Only hjkl/w to move, x and p to fix.",
 "start": lines("Teh quikc brown fox jumps over the lazy dog."),
 "target": lines("The quick brown fox jumps over the lazy dog.")},

{"id": "02.2", "title": "Delete the junk lines", "par": 10,
 "task": "Delete every DELETE ME line with dd.",
 "start": lines("apples", "DELETE ME", "bananas", "DELETE ME", "DELETE ME", "cherries"),
 "target": lines("apples", "bananas", "cherries")},

{"id": "02.3", "title": "Open a line", "par": 14, "ext": "c",
 "task": "Add `return 0;` after the printf line, indented to match. Neovim "
         "keeps the indent of the line above for you (autoindent), so don't type spaces.",
 "start": lines("int main(void) {", "    puts(\"hello\");", "}"),
 "target": lines("int main(void) {", "    puts(\"hello\");", "    return 0;", "}")},

{"id": "02.4", "title": "Both ends", "par": 14,
 "task": "Turn `world` into `hello, world!`, one insert at each end of the line.",
 "start": lines("world"),
 "target": lines("hello, world!")},

# ---------------------------------------------------------------- chapter 3
{"id": "03.1", "title": "Find and repeat", "par": 9,
 "task": "Delete the two stray `!` (after `ready` and after `start()`), keeping the "
         "`!` in `!ready`. Use f and ; to get there.",
 "start": lines("if (!ready!) { start()!; }"),
 "target": lines("if (!ready) { start(); }")},

{"id": "03.2", "title": "End of the line", "par": 7,
 "task": "The answer is 42, not 41. Change the last character.",
 "start": lines("The answer is 41"),
 "target": lines("The answer is 42")},

{"id": "03.3", "title": "Paragraph hop", "par": 10,
 "task": "Put `## ` in front of the first line of the third paragraph. Use } to get there.",
 "start": lines("First paragraph,", "two lines.", "", "Second paragraph,", "also two.",
                "", "Third paragraph", "is the one.", "", "Fourth."),
 "target": lines("First paragraph,", "two lines.", "", "Second paragraph,", "also two.",
                 "", "## Third paragraph", "is the one.", "", "Fourth.")},

{"id": "03.4", "title": "Matching brackets", "par": 12,
 "task": "Remove the outer pair of parentheses (keep the inner ones). Use % to find the partner.",
 "start": lines("x = (a * (b + c)) + d;"),
 "target": lines("x = a * (b + c) + d;")},

{"id": "03.5", "title": "Search to it", "par": 16, "ext": "conf",
 "task": "Set retries to 5. Search for it; don't count lines.",
 "start": lines("# service config", "name = api", "host = 0.0.0.0", "port = 8080",
                "workers = 4", "timeout = 30", "log_level = info", "log_file = /var/log/api.log",
                "cache = on", "cache_ttl = 600", "max_body = 1m", "retries = 3",
                "backoff = 2", "tls = off"),
 "target": lines("# service config", "name = api", "host = 0.0.0.0", "port = 8080",
                 "workers = 4", "timeout = 30", "log_level = info", "log_file = /var/log/api.log",
                 "cache = on", "cache_ttl = 600", "max_body = 1m", "retries = 5",
                 "backoff = 2", "tls = off")},

# ---------------------------------------------------------------- chapter 4
{"id": "04.1", "title": "Semicolons with dot", "par": 15, "ext": "c",
 "task": "Add `;` to the end of every line: one change, then j and . for the rest.",
 "start": lines("int a = 1", "int b = 2", "int c = a + b", "a = b * c", "b = c - a", "c = 0"),
 "target": lines("int a = 1;", "int b = 2;", "int c = a + b;", "a = b * c;", "b = c - a;", "c = 0;")},

{"id": "04.2", "title": "Delete through a character", "par": 9,
 "task": "Remove the first argument and the `, ` after it.",
 "start": lines("call(first, second, third);"),
 "target": lines("call(second, third);")},

{"id": "04.3", "title": "Swap two lines", "par": 5,
 "task": "Put the lines in order.",
 "start": lines("2. two", "1. one", "3. three"),
 "target": lines("1. one", "2. two", "3. three")},

{"id": "04.4", "title": "Rename with * and n.", "par": 22, "ext": "c",
 "task": "Rename every old_value to new_count: one cw, then n and . for the rest.",
 "start": lines("int old_value = 0;", "old_value += 1;", "print(old_value);", "return old_value;"),
 "target": lines("int new_count = 0;", "new_count += 1;", "print(new_count);", "return new_count;")},

{"id": "04.5", "title": "Duplicate and adjust", "par": 16, "ext": "c",
 "task": "Make three declarations from one: copy the line and change the name.",
 "start": lines("int x = 0;"),
 "target": lines("int x = 0;", "int y = 0;", "int z = 0;")},

{"id": "04.6", "title": "Cut the comments", "par": 14,
 "task": "Delete each trailing comment and the space before it. D leaves the cursor at the "
         "new end of line, so j alone won't line up: get back with 0 and ; before each .",
 "start": lines("a = 1; // set a", "b = 2; // set b", "c = 3; // set c"),
 "target": lines("a = 1;", "b = 2;", "c = 3;")},

# ---------------------------------------------------------------- chapter 5
{"id": "05.1", "title": "Change inside quotes", "par": 13,
 "task": "Change the message to goodbye. The cursor isn't inside the quotes; it doesn't need to be.",
 "start": lines("greet(\"hello, world\");"),
 "target": lines("greet(\"goodbye\");")},

{"id": "05.2", "title": "Empty the argument lists", "par": 9, "ext": "c",
 "task": "Delete every call's arguments, keeping the parentheses.",
 "start": lines("init(argc, argv);", "run(config, &state);", "shutdown(code);"),
 "target": lines("init();", "run();", "shutdown();")},

{"id": "05.3", "title": "A word and its space", "par": 5,
 "task": "Delete the doubled word, leaving single spaces.",
 "start": lines("the the quick fox"),
 "target": lines("the quick fox")},

{"id": "05.4", "title": "Replace a function body", "par": 20, "ext": "c",
 "task": "Replace the body with a single `return w * h;` (indented by 4).",
 "setup": ["set shiftwidth=4 expandtab"],
 "start": lines("int area(int w, int h) {", "    int r = w * h;", "    return r;", "}"),
 "target": lines("int area(int w, int h) {", "    return w * h;", "}")},

{"id": "05.5", "title": "Inside tags and attributes", "par": 22, "ext": "html",
 "task": "Point the link at /new and change its text to `New link`.",
 "start": lines("<li><a href=\"/old\">Old link</a></li>"),
 "target": lines("<li><a href=\"/new\">New link</a></li>")},

{"id": "05.6", "title": "Drop a paragraph", "par": 7,
 "task": "Delete the second paragraph and one of the blank lines around it.",
 "start": lines("Keep this.", "", "Delete this", "whole paragraph.", "", "Keep this too."),
 "target": lines("Keep this.", "", "Keep this too.")},

# ---------------------------------------------------------------- chapter 6
{"id": "06.1", "title": "Calculator", "par": 12,
 "task": "Append the value of 42 * 42 without working it out yourself.",
 "start": lines("The total is "),
 "target": lines("The total is 1764")},

{"id": "06.2", "title": "Complete the name", "par": 11, "ext": "c",
 "task": "Finish the second line as `int retry = connection_timeout_ms * 2;`. "
         "Let completion type the long name.",
 "start": lines("int connection_timeout_ms = 500;", "int retry = c"),
 "target": lines("int connection_timeout_ms = 500;", "int retry = connection_timeout_ms * 2;")},

{"id": "06.3", "title": "Paste in insert mode", "par": 11,
 "task": "Put the key from line 1 between `key=` and the closing quote on line 2, without retyping it.",
 "start": lines("API_KEY_42", "url = \"https://example.com/?key=\""),
 "target": lines("API_KEY_42", "url = \"https://example.com/?key=API_KEY_42\"")},

{"id": "06.4", "title": "A line above, indented", "par": 11, "ext": "c",
 "task": "Add the comment line above, at the same indent (C indenting does it for you).",
 "setup": ["set shiftwidth=4 expandtab"],
 "start": lines("int f(void) {", "    return 0;", "}"),
 "cursor": (2, 1),
 "target": lines("int f(void) {", "    // done", "    return 0;", "}")},

{"id": "06.5", "title": "An underline", "par": 9,
 "task": "Underline the title with exactly 40 `=`. Don't count them by hand.",
 "start": lines("Title"),
 "target": lines("Title", "=" * 40)},

# ---------------------------------------------------------------- chapter 7
{"id": "07.1", "title": "Indent a selection", "par": 6, "ext": "c",
 "task": "Indent the two calls by one level (shiftwidth is 4 here).",
 "setup": ["set shiftwidth=4 expandtab"],
 "start": lines("if (ok) {", "run();", "log();", "}"),
 "target": lines("if (ok) {", "    run();", "    log();", "}")},

{"id": "07.2", "title": "Block comment", "par": 10, "ext": "c",
 "task": "Comment out all four lines with `// ` using a block selection.",
 "start": lines("a();", "b();", "c();", "d();"),
 "target": lines("// a();", "// b();", "// c();", "// d();")},

{"id": "07.3", "title": "Ragged ends", "par": 9,
 "task": "Add a comma to the end of every line in one go. The lines have different lengths.",
 "start": lines("apple", "fig", "banana", "kiwi"),
 "target": lines("apple,", "fig,", "banana,", "kiwi,")},

{"id": "07.4", "title": "Delete a column", "par": 8,
 "task": "Remove the numbering from every line.",
 "start": lines("1. apples", "2. pears", "3. plums"),
 "target": lines("apples", "pears", "plums")},

{"id": "07.5", "title": "Shout a name", "par": 6,
 "task": "Make the constant's name upper case.",
 "start": lines("const max_size = 10;"),
 "target": lines("const MAX_SIZE = 10;")},

{"id": "07.6", "title": "Change a column", "par": 9, "ext": "rust",
 "task": "Rename the `a_` prefix to `b_` on all three lines at once.",
 "start": lines("let a_x = 1;", "let a_y = 2;", "let a_z = 3;"),
 "target": lines("let b_x = 1;", "let b_y = 2;", "let b_z = 3;")},

# ---------------------------------------------------------------- chapter 8
{"id": "08.1", "title": "Whole words only", "par": 24, "ext": "rust",
 "task": "Rename the variable `count` to `total` everywhere, but leave `counter` alone.",
 "start": lines("let count = 0;", "for x in items { count += x; }",
                "println!(\"{}\", count);", "let counter = 1;"),
 "target": lines("let total = 0;", "for x in items { total += x; }",
                 "println!(\"{}\", total);", "let counter = 1;")},

{"id": "08.2", "title": "Drop the debug lines", "par": 13,
 "task": "Delete every DEBUG line.",
 "start": lines("INFO start", "DEBUG a=1", "INFO ready", "DEBUG b=2", "ERROR disk full",
                "DEBUG c=3", "INFO stop"),
 "target": lines("INFO start", "INFO ready", "ERROR disk full", "INFO stop")},

{"id": "08.3", "title": "Only the errors", "par": 13,
 "task": "Keep only the ERROR lines.",
 "start": lines("INFO start", "ERROR no route", "WARN slow", "ERROR disk full", "INFO stop"),
 "target": lines("ERROR no route", "ERROR disk full")},

{"id": "08.4", "title": "Swap with groups", "par": 28,
 "task": "Rewrite `Last, First` as `First Last` on every line with one substitute.",
 "start": lines("Lovelace, Ada", "Hopper, Grace", "Ritchie, Dennis"),
 "target": lines("Ada Lovelace", "Grace Hopper", "Dennis Ritchie")},

{"id": "08.5", "title": "Arithmetic in the replacement", "par": 28, "ext": "css",
 "task": "Double every number on the line.",
 "start": lines("width: 10; height: 20; depth: 5;"),
 "target": lines("width: 20; height: 40; depth: 10;")},

{"id": "08.6", "title": "gn, but not every one", "par": 16,
 "task": "Change the first and last foo to qux; leave the middle one. Use cgn and .",
 "start": lines("foo bar foo baz foo"),
 "target": lines("qux bar foo baz qux")},

# ---------------------------------------------------------------- chapter 9
{"id": "09.1", "title": "Yank, change, paste the yank", "par": 12,
 "task": "Make the user alice too: yank it, change inside the quotes on line 2, and "
         "insert the yank (it's still in register 0 after the change).",
 "start": lines("name = \"alice\"", "user = \"bob\""),
 "target": lines("name = \"alice\"", "user = \"alice\"")},

{"id": "09.2", "title": "Swap two words", "par": 15,
 "task": "Swap the words using visual-mode paste twice (a visual paste puts the replaced text in the unnamed register).",
 "start": lines("left right"),
 "target": lines("right left")},

{"id": "09.3", "title": "Register 0 survives", "par": 12,
 "task": "Replace each junk line with a copy of KEEP ME. After the first replacement the "
         "unnamed register holds junk; register 0 still holds your yank.",
 "start": lines("KEEP ME", "junk 1", "junk 2"),
 "target": lines("KEEP ME", "KEEP ME", "KEEP ME")},

{"id": "09.4", "title": "Collect into a register", "par": 23,
 "task": "Copy every TODO line, in order, to the end of the file. Clear register a, append "
         "each line to it with \"A, then paste it once at the end. You'll get one blank line "
         "extra (an emptied register isn't linewise, :help quote_alpha): delete it.",
 "start": lines("x = 1", "TODO: tests", "y = 2", "TODO: docs", "z = 3"),
 "target": lines("x = 1", "TODO: tests", "y = 2", "TODO: docs", "z = 3", "TODO: tests", "TODO: docs")},

{"id": "09.5", "title": "The file name register", "par": 6,
 "task": "Append this file's name to the line. It's in the % register.",
 "start": lines("File: "),
 "target": lines("File: exercise.txt")},

# --------------------------------------------------------------- chapter 10
{"id": "10.1", "title": "Key-value to JSON", "par": 30, "ext": "json",
 "task": "Turn each line into a JSON member. Record a macro on the first line and replay it.",
 "start": lines("name=alice", "role=admin", "team=infra", "shell=zsh", "editor=nvim", "lang=zig"),
 "target": lines('"name": "alice",', '"role": "admin",', '"team": "infra",',
                 '"shell": "zsh",', '"editor": "nvim",', '"lang": "zig",')},

{"id": "10.2", "title": "Number the lines", "par": 36,
 "task": "Prefix the lines with 1. to 5. using a macro and a counter variable.",
 "start": lines("item", "item", "item", "item", "item"),
 "target": lines("1. item", "2. item", "3. item", "4. item", "5. item")},

{"id": "10.3", "title": "Recursive macro", "par": 16,
 "task": "Add `;` to every line. Don't count the lines: make the macro call itself "
         "(clear the register first) and let it stop at the end of the file.",
 "start": lines(*[f"stmt_{i}()" for i in range(1, 31)]),
 "target": lines(*[f"stmt_{i}();" for i in range(1, 31)])},

{"id": "10.4", "title": "CSV to initialisers", "par": 31, "ext": "c",
 "task": "Turn each CSV row into a C initialiser like `{ \"alice\", 30 },`.",
 "start": lines("alice,30", "bob,25", "carol,41"),
 "target": lines('{ "alice", 30 },', '{ "bob", 25 },', '{ "carol", 41 },')},

{"id": "10.5", "title": "Macro on matching lines", "par": 29, "ext": "zig",
 "task": "Make every top-level `fn` public. Record the change once, then run it with "
         ":g and :normal on the matching lines only.",
 "start": lines("fn parse() void {}", "const x = 1;", "fn eval() void {}", "// fn not_this",
                "fn print() void {}"),
 "target": lines("pub fn parse() void {}", "const x = 1;", "pub fn eval() void {}", "// fn not_this",
                 "pub fn print() void {}")},

# --------------------------------------------------------------- chapter 11
{"id": "11.1", "title": "Sort and dedupe", "par": 10,
 "task": "Sort the lines and remove the duplicates with one Ex command.",
 "start": lines("pear", "apple", "fig", "apple", "pear", "banana"),
 "target": lines("apple", "banana", "fig", "pear")},

{"id": "11.2", "title": "Move a block", "par": 9,
 "task": "Move lines 4-6 (the includes) to the top of the file with one command.",
 "ext": "c",
 "start": lines("int x;", "int y;", "", "#include <stdio.h>", "#include <stdlib.h>", "#include <string.h>"),
 "target": lines("#include <stdio.h>", "#include <stdlib.h>", "#include <string.h>", "int x;", "int y;", "")},

{"id": "11.3", "title": ":normal on every line", "par": 17,
 "task": "Wrap every line as `- [ ] ...` using :normal over the whole file.",
 "start": lines("buy milk", "call bob", "ship it"),
 "target": lines("- [ ] buy milk", "- [ ] call bob", "- [ ] ship it")},

{"id": "11.4", "title": "Filter through the shell", "par": 15, "ext": "c",
 "task": "Align the declarations into columns by filtering the file through `column -t`.",
 "start": lines("int a = 1;", "long count = 22;", "char c = 'x';"),
 "target": lines("int   a      =  1;", "long  count  =  22;", "char  c      =  'x';")},

{"id": "11.5", "title": "Delete between patterns", "par": 18,
 "task": "Delete the generated block, BEGIN and END lines included, with one :d and a pattern range.",
 "start": lines("keep 1", "# BEGIN generated", "junk", "more junk", "# END generated", "keep 2"),
 "target": lines("keep 1", "keep 2")},

{"id": "11.6", "title": "Copy a line", "par": 7, "ext": "markdown",
 "task": "Copy the title line to the end of the file with :t.",
 "start": lines("# Report", "", "Body text."),
 "target": lines("# Report", "", "Body text.", "# Report")},

# --------------------------------------------------------------- chapter 12
{"id": "12.1", "title": "Every file in the argument list", "par": 23,
 "task": "All three files are in the argument list. Change `old.h` to `new.h` in every "
         "one with :argdo, then save them all and quit.",
 "files": {
     "a.c": (lines('#include "old.h"', "int a;"), lines('#include "new.h"', "int a;")),
     "b.c": (lines('#include "old.h"', "int b;"), lines('#include "new.h"', "int b;")),
     "c.c": (lines('#include "old.h"', "int c;"), lines('#include "new.h"', "int c;")),
 }},

{"id": "12.2", "title": "Move a line between files", "par": 13,
 "task": "Move `- buy milk` from notes.txt (open now) to the end of todo.txt (next in "
         "the argument list). Save both.",
 "files": {
     "notes.txt": (lines("notes", "- buy milk", "- idea: vim book"), lines("notes", "- idea: vim book")),
     "todo.txt": (lines("todo", "- write tests"), lines("todo", "- write tests", "- buy milk")),
 }},

{"id": "12.3", "title": "Follow the include", "par": 35,
 "task": "Add `int util_twice(int x);` at the end of util.h. Get there from main.c with gf "
         "with the cursor on the file name in the include line. Save both and quit.",
 "files": {
     "main.c": (lines('#include "util.h"', "int main(void) { return util_once(1); }"),
                lines('#include "util.h"', "int main(void) { return util_once(1); }")),
     "util.h": (lines("int util_once(int x);"), lines("int util_once(int x);", "int util_twice(int x);")),
 }},

# --------------------------------------------------------------- chapter 13
{"id": "13.1", "title": "Project-wide rename", "par": 51,
 "task": "Rename legacy_init to init_v2 in every file under src/: :grep to fill the "
         "quickfix list, :cdo to change each match, then save everything and quit.",
 "files": {
     "src/main.c": (lines("int main(void) {", "    legacy_init();", "}"),
                    lines("int main(void) {", "    init_v2();", "}")),
     "src/init.c": (lines("void legacy_init(void) {}"), lines("void init_v2(void) {}")),
     "src/init.h": (lines("void legacy_init(void);"), lines("void init_v2(void);")),
 }},

{"id": "13.2", "title": "Delete to a mark", "par": 25,
 "task": "Delete from the `// cut from here` line to the `// cut to here` line (both "
         "included). Set a mark on one end, go to the other, and delete to the mark.",
 "start": lines("a();", "// cut from here", "b();", "c();", "// cut to here", "d();"),
 "target": lines("a();", "d();")},

# --------------------------------------------------------------- chapter 14
{"id": "14.1", "title": "Map it, then use it", "par": 29,
 "task": "Define a normal-mode mapping (say Q) that appends `;` and moves down, then use "
         "it on all six lines. Careful: what does a count do to it?",
 "start": lines(*[f"x{i} = {i}" for i in range(6)]),
 "target": lines(*[f"x{i} = {i};" for i in range(6)])},

{"id": "14.2", "title": "Tabs to spaces", "par": 22,
 "task": "Convert the tabs to 4 spaces per level: set the options, then :retab.",
 "start": "fn main() {\n\tif x {\n\t\ty();\n\t}\n}\n",
 "target": lines("fn main() {", "    if x {", "        y();", "    }", "}")},

# --------------------------------------------------------------- chapter 15
{"id": "15.1", "title": "Rewrap a paragraph", "par": 6, "ext": "text",
 "task": "Rewrap the paragraph to textwidth (40 here) with one operator.",
 "setup": ["set textwidth=40"],
 "start": lines("Vim is a text editor that is upwards compatible to Vi. It can be used to "
                "edit all kinds of plain text. It is especially useful for editing programs."),
 "target": lines("Vim is a text editor that is upwards", "compatible to Vi. It can be used to edit",
                 "all kinds of plain text. It is", "especially useful for editing programs.")},

{"id": "15.2", "title": "Reindent a file", "par": 6, "ext": "c",
 "task": "Fix the indentation of the whole file with one operator (shiftwidth 4, spaces).",
 "setup": ["set shiftwidth=4 expandtab"],
 "start": lines("int main(void) {", "int x = 1;", "        if (x) {", "  x++;", "}", "    return x;", "}"),
 "target": lines("int main(void) {", "    int x = 1;", "    if (x) {", "        x++;", "    }", "    return x;", "}")},

{"id": "15.3", "title": "Comment a paragraph", "par": 6, "ext": "c",
 "task": "Comment out the second block of code with gc and a text object.",
 "start": lines("a();", "", "b();", "c();", "", "d();"),
 "cursor": (3, 1),
 "target": lines("a();", "", "// b();", "// c();", "", "d();")},

{"id": "15.4", "title": "Join lines", "par": 4,
 "task": "Join the sentence onto one line (the spaces should come out right).",
 "start": lines("This sentence", "    was split", "    across lines."),
 "target": lines("This sentence was split across lines.")},

# ------------------------------------------------------- Part II: your config
{"id": "16.1", "title": "A separate practice config", "kind": "config",
 "task": "Chapter 16's project: ~/.config/nvim-mine exists, and NVIM_APPNAME=nvim-mine "
         "loads it instead of your LazyVim config.",
 "check": """
if not vim.fn.stdpath("config"):match("nvim%-mine$") then
  return "stdpath('config') is " .. vim.fn.stdpath("config") .. ", not nvim-mine"
end
if package.loaded["lazy"] then return "lazy.nvim is loaded: this is your LazyVim config" end
return true
"""},

{"id": "17.1", "title": "Options", "kind": "config",
 "task": "Chapter 17, project step 2: leader is Space; undofile, ignorecase+smartcase, "
         "scrolloff, signcolumn, splitright/splitbelow and list are set.",
 "check": """
local missing = {}
if vim.g.mapleader ~= " " then table.insert(missing, "mapleader = ' '") end
for _, o in ipairs({ "undofile", "ignorecase", "smartcase", "splitright", "splitbelow", "list" }) do
  if not vim.o[o] then table.insert(missing, o) end
end
if vim.o.scrolloff == 0 then table.insert(missing, "scrolloff > 0") end
if vim.o.signcolumn == "auto" then table.insert(missing, "signcolumn (not 'auto')") end
return #missing == 0 or ("not set: " .. table.concat(missing, ", "))
"""},

{"id": "17.2", "title": "Keymaps with descriptions", "kind": "config",
 "task": "Chapter 17, project step 3: <C-h/j/k/l> window navigation and <leader>w save, "
         "and every leader mapping has a desc.",
 "check": """
local maps = {}
for _, m in ipairs(vim.api.nvim_get_keymap("n")) do maps[m.lhs] = m end
local missing = {}
for _, k in ipairs({ "<C-H>", "<C-J>", "<C-K>", "<C-L>", " w" }) do
  if not maps[k] then table.insert(missing, k) end
end
if #missing > 0 then return ("no mapping for: " .. table.concat(missing, ", ")):gsub(" w$", "<leader>w") end
for lhs, m in pairs(maps) do
  if lhs:sub(1, 1) == " " and not m.desc then return "leader mapping without desc: " .. lhs end
end
return true
"""},

{"id": "17.3", "title": "Autocommands in a group", "kind": "config",
 "task": "Chapter 17, project step 4: highlight on yank and restore the cursor position, "
         "both in your own augroup.",
 "check": """
for _, ev in ipairs({ "TextYankPost", "BufReadPost" }) do
  local found = false
  for _, a in ipairs(vim.api.nvim_get_autocmds({ event = ev })) do
    if a.group_name and not a.group_name:match("^nvim") then found = true end
  end
  if not found then return "no " .. ev .. " autocommand in your own augroup" end
end
return true
"""},

{"id": "17.4", "title": "Modules and ftplugins", "kind": "config",
 "task": "Chapter 17, project steps 1 and 5: init.lua requires modules from lua/, and "
         "after/ftplugin/c.lua sets C indent options.",
 "check": """
local cfg = vim.fn.stdpath("config")
local path = cfg .. "/lua/?.lua;" .. cfg .. "/lua/?/init.lua"
local mine = 0
for name in pairs(package.loaded) do
  if package.searchpath(name, path) then mine = mine + 1 end
end
if mine == 0 then return "no module from " .. cfg .. "/lua is loaded" end
if vim.fn.filereadable(cfg .. "/after/ftplugin/c.lua") == 0 then return "no after/ftplugin/c.lua" end
local sw = vim.o.shiftwidth
vim.cmd("enew | setfiletype c")
if vim.bo.shiftwidth == sw and vim.bo.expandtab == vim.o.expandtab then
  return "after/ftplugin/c.lua didn't change shiftwidth or expandtab for C"
end
return true
"""},

{"id": "18.1", "title": "Plugins with vim.pack", "kind": "config",
 "task": "Chapter 18, project steps 1 and 4: plugins installed with vim.pack, all active, "
         "and nvim-pack-lock.json exists.",
 "check": """
local ps = vim.pack.get()
if #ps == 0 then return "vim.pack.get() is empty" end
for _, p in ipairs(ps) do
  if not p.active then return p.spec.name .. " is installed but not added (active = false)" end
end
if vim.fn.filereadable(vim.fn.stdpath("config") .. "/nvim-pack-lock.json") == 0 then
  return "no nvim-pack-lock.json"
end
return true
"""},

{"id": "18.2", "title": "Picker and hunk keys", "kind": "config",
 "task": "Chapter 18, project steps 2 and 3: a <leader>f… picker mapping, ]h/[h hunk "
         "navigation and <leader>hs/<leader>hr.",
 "check": """
local maps = {}
for _, m in ipairs(vim.api.nvim_get_keymap("n")) do maps[m.lhs] = true end
local picker = false
for lhs in pairs(maps) do if lhs:match("^ f") then picker = true end end
if not picker then return "no <leader>f... mapping" end
for _, k in ipairs({ "]h", "[h", " hs", " hr" }) do
  if not maps[k] then return "no mapping for " .. k:gsub(" ", "<leader>") end
end
return true
"""},

{"id": "19.1", "title": "Four language servers", "kind": "config",
 "task": "Chapter 19, project step 1: clangd, zls, rust_analyzer and lua_ls are configured "
         "with lsp/*.lua and enabled.",
 "check": """
for _, name in ipairs({ "clangd", "zls", "rust_analyzer", "lua_ls" }) do
  if not vim.lsp.is_enabled(name) then return name .. " isn't enabled" end
  local c = vim.lsp.config[name]
  if not (c and c.cmd and c.filetypes) then return name .. " has no cmd/filetypes (lsp/" .. name .. ".lua?)" end
end
return true
"""},

{"id": "19.2", "title": "zls attaches", "kind": "config",
 "task": "Chapter 19: opening a .zig file inside a project starts zls and attaches it.",
 "check": """
local dir = vim.fn.tempname()
vim.fn.mkdir(dir, "p")
vim.fn.writefile({}, dir .. "/build.zig")
vim.fn.writefile({ "pub fn main() void {}" }, dir .. "/main.zig")
vim.cmd.edit(dir .. "/main.zig")
local ok = vim.wait(10000, function() return #vim.lsp.get_clients({ bufnr = 0, name = "zls" }) > 0 end)
return ok or "zls didn't attach within 10 s (:checkhealth vim.lsp)"
"""},

{"id": "19.3", "title": "LspAttach and diagnostics", "kind": "config",
 "task": "Chapter 19, project steps 3 and 4: an LspAttach autocommand of your own and "
         "<leader>q for diagnostics to quickfix.",
 "check": """
local found = false
for _, a in ipairs(vim.api.nvim_get_autocmds({ event = "LspAttach" })) do
  if a.group_name and not a.group_name:match("^nvim") then found = true end
end
if not found then return "no LspAttach autocommand in your own augroup" end
for _, m in ipairs(vim.api.nvim_get_keymap("n")) do
  if m.lhs == " q" then return true end
end
return "no <leader>q mapping"
"""},

{"id": "20.1", "title": "Tree-sitter and folds", "kind": "config",
 "task": "Chapter 20, project steps 1 and 2: a Rust buffer gets a tree-sitter highlighter "
         "and tree-sitter folding.",
 "check": """
vim.cmd("enew | setfiletype rust")
vim.api.nvim_buf_set_lines(0, 0, -1, false, { "fn main() {", "}" })
if not vim.treesitter.highlighter.active[vim.api.nvim_get_current_buf()] then
  return "no tree-sitter highlighting in a rust buffer (parser installed? vim.treesitter.start()?)"
end
if not vim.wo.foldexpr:match("treesitter") then return "foldexpr isn't tree-sitter's" end
return true
"""},

{"id": "20.2", "title": "Completion options", "kind": "config",
 "task": "Chapter 20, project step 3: autocomplete on, completeopt has menuone and noselect "
         "(or fuzzy).",
 "check": """
if not vim.o.autocomplete then return "autocomplete is off" end
local co = vim.opt.completeopt:get()
if not vim.tbl_contains(co, "menuone") then return "completeopt lacks menuone" end
return true
"""},

{"id": "21.1", "title": "Compilers per filetype", "kind": "config",
 "task": "Chapter 21, project step 1: opening C, Zig and Rust buffers sets a compiler "
         "(makeprg differs from the default make).",
 "check": """
for _, ft in ipairs({ "zig", "rust" }) do
  vim.cmd("enew | setfiletype " .. ft)
  if vim.bo.makeprg == "" and vim.o.makeprg == "make" then
    return ft .. " buffers still use plain make (:compiler in after/ftplugin/" .. ft .. ".lua?)"
  end
end
return true
"""},

{"id": "21.2", "title": "Async :Make and terminal keys", "kind": "config",
 "task": "Chapter 21, project steps 2 and 3: a :Make command, <leader>m, and a TermOpen "
         "autocommand of your own.",
 "check": """
if not vim.api.nvim_get_commands({})["Make"] then return "no :Make command" end
local m = false
for _, k in ipairs(vim.api.nvim_get_keymap("n")) do if k.lhs == " m" then m = true end end
if not m then return "no <leader>m mapping" end
for _, a in ipairs(vim.api.nvim_get_autocmds({ event = "TermOpen" })) do
  if a.group_name and not a.group_name:match("^nvim") then return true end
end
return "no TermOpen autocommand in your own augroup"
"""},

]
