# Exercises/projects for Beej chapters 13-24 (core).

DATA = {
"scope.html": {
 "num": 13, "title": "Scope",
 "drills": [
  "Predict, run, explain: a block that declares <code>int x = 1;</code> inside <code>if (1) { … }</code> shadows an outer <code>x = 100;</code>. Print <code>x</code> before, inside, and after the block. Shadowing is legal and usually a bug. Name a policy for yourself (roadmap ADR #1: 'never shadow on purpose').",
  "Write <code>static int next_id(void)</code> in one file, call it from <code>main</code> 5 times. Then delete the <code>static</code> and declare the same function in a second file. Read the linker error. Restore <code>static</code>; understand that it gave the function internal linkage.",
  "A <code>static</code> local is initialized once, before <code>main</code> runs, so its initializer must be a constant. Try <code>static int start = next_id();</code> inside a function and read the error (<code>initializer element is not constant</code>); then fix it with <code>static int start = 0;</code> and set it on first use.",
 ],
 "exercises": [
  "Take your converter project and hunt every global variable. Convert each into either a parameter, a return value, or a <code>static</code> local with a written justification in a comment. Globals you can't justify must go.",
  "Two functions, <code>int dice_roll(void)</code> and <code>void dice_reset(void)</code>, in their own <code>dice.c</code>, sharing state only through a file-scope <code>static unsigned rolls;</code> that no other file can see. Discuss in a comment: why is this better/worse than passing state explicitly?",
  "Declare (don't define: C has no nested functions) the same function inside two different blocks of <code>main</code>, with the definition at file scope. Confirm it compiles, show the name is invisible outside each block, then explain why you'd never do this in real code.",
 ],
 "project": None,
 "note": "Scope is a 'rules' chapter: the payoff is that chapter 17 (multifile projects) and chapter 35 (opaque types) now make sense instead of feeling like magic.",
},
"types-ii-way-more-types.html": {
 "num": 14, "title": "Types II: Way More Types!",
 "drills": [
  "Print <code>CHAR_BIT</code>, <code>INT_MAX</code>, <code>INT_MIN</code>, <code>UINT_MAX</code>, <code>LLONG_MAX</code>, <code>DBL_DIG</code> from <code>&lt;limits.h&gt;</code>/<code>&lt;float.h&gt;</code>. Write the platform's int width in a comment.",
  "Predict, run: <code>unsigned u = 0; u--; printf(&quot;%u\\n&quot;, u);</code>: unsigned wraparound is <em>defined</em>. Then <code>int i = INT_MAX; i++; printf(&quot;%d\\n&quot;, i);</code>: signed overflow is <em>undefined</em>: build with and without <code>-fsanitize=undefined</code> and see if you can spot the difference in behavior or warnings.",
  "Demonstrate the integer promotions: <code>unsigned char a = 200, b = 200; printf(&quot;%d\\n&quot;, a + b);</code>, no overflow, because both promoted to <code>int</code> before the addition.",
 ],
 "exercises": [
  "Print the <code>sizeof</code> table: <code>char short int long longlong float double longdouble</code> (and their unsigned variants). One tidy columnar print, plus <code>_Bool</code>.",
  "Read a double and print it with <code>%f</code>, <code>%.10f</code>, <code>%e</code>, <code>%g</code>. Feed it 0.1 and explain the extra digits: binary can't represent 1/10 exactly, and honesty about representation is the lesson.",
  "Count how many times you can halve 1.0 before it becomes 0.0 in a <code>float</code> (loop: <code>x /= 2</code> while <code>x &gt; 0</code>). Repeat with <code>double</code>. The counts (150 and 1075 on IEEE-754 machines) are <code>FLT_MANT_DIG - FLT_MIN_EXP + 1</code> and the <code>DBL_</code> equivalent: the normal exponent range plus the extra halvings that subnormal numbers allow. Verify with <code>&lt;float.h&gt;</code>.",
  "Write <code>int fits_in_short(int x)</code> using only comparisons against <code>SHRT_MIN</code>/<code>SHRT_MAX</code>, no casts. Then explain why the cast version <code>(short)x == x</code> works on GCC but is not portable: converting an out-of-range value to a signed type gives an implementation-defined result (or raises a signal).",
 ],
 "project": None,
 "note": "No project, but the limits/overflow instincts here pay off in chapter 37 (fixed-width file formats) and every protocol parser you'll ever write. It's a short chapter; do all the drills.",
},
"types-iii-conversions.html": {
 "num": 15, "title": "Types III: Conversions",
 "drills": [
  "Predict, run: <code>printf(&quot;%d\\n&quot;, (int)3.9); printf(&quot;%d\\n&quot;, (int)-3.9);</code>: truncation toward zero, not rounding. Then find the one-idiom rounding-to-nearest trick with <code>+ 0.5</code> and explain where it breaks (negatives).",
  "Show <code>5 / 2</code> vs <code>5.0 / 2</code> vs <code>(double)5 / 2</code> and write the usual-arithmetic-conversions rule that explains each, in your own words, in a comment.",
  "Demonstrate <code>void *</code> converting implicitly to any object pointer, and back, with no cast, then add the cast and note the compiler stays quiet either way (the cast buys nothing but noise here).",
 ],
 "exercises": [
  "Write <code>int parse_int(const char *s, int *out)</code> using <code>strtol</code> with full error checking: leading/trailing junk, empty string, out-of-range (<code>errno == ERANGE</code>). This function replaces every <code>atoi</code> in your life; put it in a file you'll keep (<code>parse.h</code>/<code>parse.c</code>).",
  "Write <code>void fmt_size(double bytes, char *out, size_t n)</code> that prints '1.5 KiB', '640 B', '2.3 MiB': the usual human-readable size formatting. Powers of 1024, one decimal for ≥ KiB, and pick a sensible switch to <code>GiB</code>.",
  "Fahrenheit↔Celsius converter that <em>parses its input with units</em>: accept <code>98.6F</code>, <code>37C</code>, bare numbers treated as Celsius, and reject <code>98.6X</code> with a message. This is a tiny lexer: your first taste of parsing before chapter 21/23.",
  "Integer average that doesn't overflow: compute the mean of <code>INT_MAX-1</code> and <code>INT_MAX</code> correctly. Two ways: <code>a + (b - a) / 2</code> (careful with signs) and 64-bit accumulation. Write both.",
 ],
 "project": None,
 "note": "Keep <code>parse_int</code>: chapter 18's flag parsing and chapter 21's INI parser both build on it.",
},
"types-iv-qualifiers-and-specifiers.html": {
 "num": 16, "title": "Types IV: Qualifiers and Specifiers",
 "drills": [
  "Write all four: <code>const int *p</code>, <code>int *const p</code>, <code>const int *const p</code>, <code>int *p</code>. For each: can you change <code>*p</code>? Can you change <code>p</code>? One-line answer in comments. Read the declaration right-to-left.",
  "Try to compile a function that writes through a <code>const char *</code> parameter (cast away const with <code>(char *)</code>). It compiles, and crashes when the string literal lives in read-only memory. Sanitizers/segfaults teach the lesson; write it down.",
  "Make a file-scope variable <code>static</code> and show it can't be seen from another translation unit: declare it there as <code>extern int name;</code>, use it, link, and read the <code>undefined reference</code> error. (Writing plain <code>int name;</code> instead would quietly define a second, separate variable.)",
 ],
 "exercises": [
  "Const-audit your dynarray (ch. 12): which parameters become <code>const IntVec *</code>, which stay mutable? Which return <code>const int *</code>? Do the edit; the compiler is your reviewer: every place you <em>can't</em> add const tells you about a design wart.",
  "Write a <code>static</code> helper function used by two public functions in the same file. Try to call the helper from <code>main</code>. Show it fails, then explain internal linkage in a comment.",
  "Macro <code>#define ARRAY_LEN(a) (sizeof (a) / sizeof (a)[0])</code>. Apply it to a <code>const int table[]</code> lookup table and to a function parameter. Show the parameter use breaks, and why (decay). This motivates chapter 33.",
 ],
 "project": None,
 "note": "The const audit of dynarray is the real exercise here: treat it as part of the chapter-12 project, not optional.",
},
"multifile-projects.html": {
 "num": 17, "title": "Multifile Projects",
 "drills": [
  "Take a 150-line single-file program, split into <code>.h</code>/<code>.c</code> pairs mechanically. Compile: <code>cc -std=c17 -Wall -Wextra -Wpedantic -c main.c foo.c</code> then link the <code>.o</code>s. List every step the compiler+linker did.",
  "Remove the include guards from a header that defines a struct, then include it twice in the <em>same</em> <code>.c</code> file (once directly, once via another header) and read the 'redefinition' error. (Two different <code>.c</code> files each including it once is fine: each translation unit is compiled separately.) Restore guards; then do the same with <code>#pragma once</code>; note which you prefer in a comment and why (portability vs brevity).",
  "Put a non-<code>static</code> helper function in a <code>.c</code> file <em>without</em> declaring it in the header, and call it from <code>main</code> anyway (declare it by hand there). Works! Explain why that's still wrong, then fix it.",
 ],
 "exercises": [
  "Write the playground-style Makefile for a two-file project: <code>CC</code>, <code>CFLAGS = -std=c17 -Wall -Wextra -Wpedantic -g -fsanitize=address,undefined</code>, pattern rule <code>%.o: %.c</code>, and a <code>clean</code> target. Then add <code>-MMD -MP</code> and include the generated <code>.d</code> files: header changes now rebuild correctly.",
  "Circular-include puzzle: <code>a.h</code> includes <code>b.h</code>, <code>b.h</code> includes <code>a.h</code>. Make it compile with include guards and explain why the guard breaks the infinite recursion. Then make each header use a type from the other and see that guards aren't enough: one header is always seen first, so fix it with a forward declaration (<code>struct b;</code>) instead of the include.",
  "Build a tiny static library: <code>ar rcs libparse.a parse.o</code> from chapter 15's <code>parse.c</code>, link a test program against it with <code>-L. -lparse</code>. List the archive contents with <code>ar t</code>.",
 ],
 "project": {
  "name": "dynarray v2. Split into a real library",
  "time": "1 session (it's mostly mechanical; that's the point)",
  "roadmap": "Stage 2 'multifile comfort' (§4) and the §9 layout template, applied to the chapter-12 project.",
  "teaches": "Header design (what goes in <code>.h</code> vs <code>.c</code>), include guards, Makefile with automatic dependencies, linking.",
  "mvp": [
   "Layout: <code>include/vec.h</code> (types + function declarations only), <code>src/vec.c</code>, <code>src/main.c</code> (the ch. 12 test driver, unchanged), <code>Makefile</code>, <code>README.md</code>.",
   "Header has include guards and includes every header its own declarations need (<code>&lt;stddef.h&gt;</code> for <code>size_t</code>).",
   "Makefile builds a <code>libvec.a</code> and links the test binary against it. <code>make clean &amp;&amp; make</code> from scratch must work on a machine with only <code>cc</code> and <code>make</code>.",
  ],
  "extensions": [
   "Add a <code>make test</code> target that runs the binary under ASan/UBSan (the playground's <code>play test</code> does the same for C++ projects).",
   "Add <code>make install PREFIX=$HOME/.local</code> copying the header + archive: your first installable library.",
  ],
  "done": [
   "Touching <code>vec.h</code> rebuilds both <code>.c</code> files (check with <code>make -n</code> after a touch).",
   "Zero warnings; test driver still passes ASan.",
   "README documents the layout with a one-line explanation per directory/file.",
  ],
 },
 "unlocked": [
  {"title": "tar", "url": "https://codingchallenges.fyi/challenges/challenge-tar",
   "time": "1–2 weeks", "roadmap": "§13 systems branch: your first primary-source spec read (roadmap §8)",
   "spec": [
    "Create mode: write a ustar-format archive of the given files: 512-byte header blocks carrying name, mode, uid/gid, size, mtime, typeflag, and a correctly computed checksum field.",
    "List mode (<code>-t</code>): read an archive, print member names and sizes without extracting.",
    "Extract mode (<code>-x</code>): recreate files with their exact contents (permissions a bonus; contents are the requirement).",
    "Pad each file's data to a 512-byte boundary; terminate the archive with two zero blocks.",
    "Interop is the spec: the system <code>tar</code> must be able to list and extract what you create, and your tool must list/extract archives the system tar creates. Find the ustar header description and read it as the primary source.",
   ],
   "ext": [
    "Directories and nested paths inside archives.",
    "GNU long-name extension, or reject such archives with a clear message (document the choice).",
   ]},
 ],
},
"the-outside-environment.html": {
 "num": 18, "title": "The Outside Environment",
 "drills": [
  "Print <code>argc</code> and every <code>argv[i]</code> (including index 0). Run with: no args, one arg containing spaces (quoted), an empty-string arg. Understand why <code>argv[argc] == NULL</code> lets you loop without counting.",
  "Show the exit-status convention: your program returns 0/1/2 for different failures; check <code>$?</code> in the shell after each run. Then <code>return 42;</code> and see <code>$?</code>: exit codes are the program's only voice after it dies.",
  "Read and print three environment variables with <code>getenv</code>: <code>HOME</code>, <code>PATH</code>, and a made-up one. Distinguish 'set but empty' from 'unset' in your output.",
 ],
 "exercises": [
  "Write <code>mycat</code>: no args → copy stdin to stdout; otherwise concatenate each named file to stdout in order. A file that can't be opened gets an error on stderr naming it; carry on with the remaining files and exit 1 at the end (what real <code>cat</code> does), otherwise exit 0. Test: <code>./mycat</code>, <code>./mycat a.txt b.txt</code>, <code>./mycat missing.txt</code>, <code>echo hi | ./mycat</code>.",
  "Hand-rolled option parser: <code>-n 5</code> (value) and <code>-v</code> (flag) and bare operands, in any order. Reject unknown options and missing values with usage text. No <code>getopt</code>: feel the tedium once, so chapter 19's X-macro exercise and real <code>getopt</code> both make sense later.",
  "A program that prints <code>$COLUMNS</code>-wide rule lines (default 80): reads the env var once, validates it with your <code>parse_int</code>, falls back gracefully. Run <code>COLUMNS=40 ./rule</code> to prove it.",
 ],
 "project": {
  "name": "hexview v2: real CLI flags",
  "time": "2–3 sessions",
  "roadmap": "Finishes roadmap #2 to full 'clean diff against xxd' status; the codingchallenges xxd test scripts now apply directly.",
  "teaches": "argc/argv parsing done properly, usage/help text, exit-code discipline, stdin default, matching xxd flag-for-flag.",
  "mvp": [
   "Usage: <code>hexview [-c COLS] [-s SKIP] [-l LEN] [FILE]</code>; no FILE (or <code>-</code>) reads stdin.",
   "<code>-c</code> sets bytes per row (default 16, must be 1–64), <code>-s</code> skips N bytes before dumping, <code>-l</code> dumps at most N bytes.",
   "Bad flag or bad value → one-line message and usage to <b>stderr</b>, exit 2 (usage error). Missing or unreadable file → message naming the file to stderr, exit 1. Successful run exits 0. <code>-h</code> prints usage to stdout, exit 0.",
  ],
  "extensions": [
   "<code>-e little|big</code> for 16-bit unit display, like <code>xxd -e</code>? (Skip if it fights you; note it as a known gap in the README.)",
   "<code>-u</code>: upper-case hex (compare against <code>xxd -u</code>).",
   "Binary-detect mode: if the input looks like UTF-8 text, offer a warning, or don't. Decide, write the ADR paragraph (roadmap §7), and implement your decision.",
  ],
  "done": [
   "Diffs clean against <code>xxd -c8 -s100 -l256 file</code> on a binary file, for several flag combinations.",
   "All error paths exit nonzero with stderr messages (verify by redirecting stdout to <code>/dev/null</code> and watching).",
   "README updated: flag table, exit codes, self-tests vs xxd.",
  ],
 },
 "unlocked": [
  {"title": "wc", "url": "https://codingchallenges.fyi/challenges/challenge-wc",
   "time": "a few days", "roadmap": "roadmap #3, Stage 1, with ready-made test scripts",
   "spec": [
    "Default output per input: newline count, word count, byte count, and filename (no filename when reading stdin), matching the system wc's column layout exactly.",
    "Accept multiple file arguments; also read stdin when no files are given or <code>-</code> is used.",
    "Flags <code>-l</code>, <code>-w</code>, <code>-c</code>, combinable, printed in canonical order regardless of flag order on the command line.",
    "Multiple files: print a <code>total</code> line summing all counts.",
    "Counts must match the system <code>wc</code> byte-for-byte on: empty files, files with no trailing newline, files containing only whitespace, and binary files.",
   ],
   "ext": [
    "<code>-m</code>: character count (pairs with the ch. 27 UTF-8 work).",
    "<code>-L</code>: longest line length: think about what 'line' means when there's no trailing newline.",
   ]},
  {"title": "which", "url": "https://codingchallenges.fyi/challenges/challenge-which",
   "time": "½–1 session", "roadmap": "§13 Unix &amp; CLI tools",
   "spec": [
    "For each command-line argument, search the directories listed in <code>$PATH</code> (from <code>getenv</code>), in order.",
    "Print the full path of the first executable found, one per line. Not found: print nothing for that name, exit status 1 overall.",
    "Only match regular files that are executable (<code>access(path, X_OK)</code>); never match directories.",
    "Replicate the empty-PATH-entry-means-current-directory quirk of the real tool.",
   ],
   "ext": [
    "<code>-a</code>: print all matching executables in PATH, not just the first.",
    "Sensible behavior when PATH is unset (document your choice).",
   ]},
 ],
},
"the-c-preprocessor.html": {
 "num": 19, "title": "The C Preprocessor",
 "drills": [
  "Predict, run: <code>#define SQR(x) x * x</code> then <code>SQR(3+4)</code>. Expand by hand (text substitution!) and explain the wrong answer. Fix with parenthesization, and write the rule: parenthesize the macro body <em>and</em> every parameter.",
  "Use the stringize operator <code>#</code> in a <code>DEBUG_PRINT(var)</code> that prints <code>x = 42</code> for <code>DEBUG_PRINT(x)</code>. Show what <code>DEBUG_PRINT(x+1)</code> prints. Then use the paste operator <code>##</code> in a <code>GETTER(name)</code> macro that defines a function <code>get_##name</code>, and look at both with <code>cc -E</code>.",
  "Compile with <code>-DDEBUG=1</code> vs without and use <code>#ifdef</code> / <code>#if DEBUG</code> to include a diagnostics block. Show <code>#warning</code> firing when a macro is undefined. Check your code compiles with <code>-Wpedantic -Werror</code>… at least once.",
  "Run <code>cc -E file.c | less</code> on a file with macros and includes. Read the preprocessed output. This is the single best way to 'see' the preprocessor; do it now, not when something breaks.",
 ],
 "exercises": [
  "Write <code>MAX(a,b)</code> as a macro using the parenthesized ternary, then explain (comment) why it double-evaluates its arguments, and rewrite as a <code>static inline</code> function. Rule for yourself: function first, macro only for names/concatenation.",
  "Header include-guard convention: define a project-wide <code>#ifndef PROJECT_PATH_FILE_H</code> style and apply it to every header in your dynarray project (they may already have them: standardize the naming).",
  "X-macro table: define a list of your hexview flags as <code>X(c, COLS) X(s, SKIP) X(l, LEN)</code> and expand it into (a) the option-string, (b) the usage text, (c) the parse switch. Feel the power, feel the debugging pain, choose wisely in real code.",
  "Portability probe: <code>#if defined(__GNUC__)</code> vs <code>_MSC_VER</code> vs fallback. Write a tiny header that defines <code>NORETURN</code> as <code>__attribute__((noreturn))</code> (GCC/Clang), <code>__declspec(noreturn)</code> (MSVC), or nothing, and mark a <code>die()</code> function with it. (C11's <code>_Noreturn</code> and C23's <code>[[noreturn]]</code> make this particular macro unnecessary on new compilers: the exercise is learning the idiom.)",
 ],
 "project": None,
 "note": "Preprocessor mastery is mostly knowing when <em>not</em> to use it. The X-macro exercise is deliberately painful: it's the gateway to appreciating real parser code in chapter 21+.",
},
"structs-ii-more-fun-with-structs.html": {
 "num": 20, "title": "Structs II: More Fun with Structs",
 "drills": [
  "Designated initializers + anonymous/nested structs: build <code>struct window { struct { int x, y; } pos, size; };</code> and initialize <code>.size.y = 480</code> directly. Print all fields.",
  "Show <code>struct</code> assignment copying vs pointer sharing: assign <code>w2 = w1</code>, modify <code>w1.size.x</code>, print both: <code>w2</code> keeps the old value. Then take <code>struct window *p = &amp;w1;</code>, modify <code>p-&gt;size.x</code>, and show that <code>w1</code> changes (same object) while <code>w2</code> doesn't (a copy). Write the two-sentence explanation.",
  "Flexible array member: <code>struct packet { int len; char data[]; };</code> allocate <code>sizeof *p + n</code> bytes, fill, print. This is the exact pattern file formats and network protocols use: it returns in chapter 33/35.",
 ],
 "exercises": [
  "Contact book v0: array of <code>struct contact</code> (name/phone/email) with <code>add</code>, <code>list</code>, <code>search</code> (substring match, case-insensitive), <code>delete</code>. All in-memory. This is the running example for chapters 21–22.",
  "Sort contacts by name with <code>qsort</code> + a comparator: you'll write comparators in chapter 23 properly; here just make it work. Then add a second comparator (by phone) and a runtime choice between them (function-pointer sneak peek).",
  "Nested struct inventory: <code>struct item { char name[32]; struct { int qty; double price; } stock; };</code> with add/sell/restock/list, and a total-value report. Keep quantities consistent (no negative stock): the error handling is the exercise.",
 ],
 "project": None,
 "note": "Contact book v0 is the seed of the chapter-21/22 mini-project (persistent, enum-driven). If you skipped it, go back: the next two chapters assume it exists.",
},
"characters-and-strings-ii.html": {
 "num": 21, "title": "Characters and Strings II",
 "drills": [
  "Implement by hand, then compare against libc: <code>my_strncpy</code>, <code>my_strncat</code>, <code>my_strchr</code>, <code>my_strstr</code> (naive O(n·m) is fine). Write one test each against the real function on tricky inputs: empty strings, needle longer than haystack, match at the very end.",
  "Tokenize <code>&quot;one, two,,three,&quot;</code> with <code>strtok</code> using <code>&quot;,&quot;</code> and observe: consecutive delimiters collapse. Now split on spaces where empty fields matter and explain why <code>strtok</code> is the wrong tool. Write the manual splitter once, badly, then fix it.",
  "Demonstrate the <code>strn*</code> vs <code>str*</code> boundary discipline: show a buffer overflow with naive <code>strcat</code> in a fixed buffer, then the same code with <code>strncat</code> done <em>correctly</em> (<code>strncat(dst, src, sizeof dst - strlen(dst) - 1)</code>), and comment why that arithmetic is where bugs breed.",
 ],
 "exercises": [
  "INI file parser: <code>key = value</code> lines, <code>#</code> comments, <code>[section]</code> headers. Parse into an array of <code>struct entry { char section[32]; char key[32]; char value[64]; }</code>. Lookup function <code>const char *ini_get(const char *section, const char *key)</code>. Trim whitespace; reject lines over limits with line numbers. Build on ch. 15's <code>parse_int</code> later for typed gets.",
  "Word-frequency histogram from a text file: read words (letters/apostrophes only), count with a sorted array + binary-search insert (no hash table yet: that's dslab). Print top 20, aligned, with per-word counts and a text bar.",
  "CSV reader: <code>a,&quot;b,c&quot;,d</code>: quoted fields containing the delimiter. Emit fields one per line for each input line. Handle <code>&quot;&quot;</code> as an escaped quote. This exact parser is reused by the contact-book persistence mini-project below.",
 ],
 "project": {
  "name": "contact book v1: persistent",
  "time": "1–2 sessions",
  "roadmap": "Applies chapters 15/20/21 to make a <em>finished</em> small tool: the Stage-1 'finish without a tutorial' goal in tool form.",
  "teaches": "Text format design, save/load round-trip integrity, string boundaries, the 'finish' checklist (README, tests, edge cases).",
  "mvp": [
   "Extend contact book v0 with <code>save</code> (write CSV) and automatic <code>load</code> at startup.",
   "CSV format: <code>name,phone,email</code> one per line; names/emails with commas must be quoted per your ch. 21 CSV reader: reuse that code.",
   "Round-trip guarantee: add 3 contacts, save, quit, relaunch, list: identical output. Corrupt one line in the file by hand; the loader must report the line number and continue with the rest.",
  ],
  "extensions": [
   "Sort order preserved across saves (save sorted; or store an order field).",
   "Auto-save on quit if dirty (track a modified flag: your first state bit!).",
   "Search results pipe-able: <code>--search NAME</code> mode printing matches to stdout for shell pipelines (ch. 18 skills).",
  ],
  "done": [
   "Round-trip test passes; hand-corruption test passes with line-numbered diagnostics.",
   "ASan/UBSan clean; <code>-Wall -Wextra -Wpedantic</code> silent.",
   "README: the file format documented as its own section (you just wrote a spec: §7 retrofit: what breaks with 1M contacts?).",
  ],
 },
 "unlocked": [
  {"title": "cut", "url": "https://codingchallenges.fyi/challenges/challenge-cut",
   "time": "1 session", "roadmap": "roadmap #6 core-utils set",
   "spec": [
    "Read lines from files or stdin; split each line on a delimiter (<code>-d</code>, default TAB) and print only the selected fields (<code>-f</code>).",
    "Fields are 1-based, comma-separated, and support ranges: <code>-f 2</code>, <code>-f 1,3</code>, <code>-f 2-4</code>, <code>-f 3-</code> (open range).",
    "GNU quirk, must match: a line with no delimiter prints in full unless <code>-s</code> is given: the challenge tests check this.",
    "Delimiter must be exactly one character; multi-char <code>-d</code> or missing <code>-f</code> → usage error on stderr, non-zero exit.",
   ],
   "ext": [
    "<code>-s</code>: suppress lines that contain no delimiter.",
    "Byte mode (<code>-b</code>) selecting by position instead of field.",
   ]},
  {"title": "tr", "url": "https://codingchallenges.fyi/challenges/challenge-tr",
   "time": "1 session", "roadmap": "roadmap #6 core-utils set",
   "spec": [
    "Translate mode: <code>tr SET1 SET2</code> maps each character of SET1 to the corresponding character of SET2 (<code>tr 'a-z' 'A-Z'</code>), streaming stdin→stdout.",
    "Delete mode: <code>tr -d SET1</code> removes all characters in SET1.",
    "Set syntax: literals, ranges (<code>a-z</code>), escapes (<code>\\n \\t \\\\</code>).",
    "GNU behavior for set-length mismatch: if SET2 is shorter, its last character repeats. Implement and document it.",
    "Byte-oriented streaming: must not corrupt multibyte UTF-8 text (operate on unsigned char; ch. 27 explains why).",
   ],
   "ext": [
    "<code>-s</code>: squeeze repeated output characters down to one.",
    "<code>-c</code>: complement: operate on characters NOT in SET1.",
   ]},
  {"title": "uniq", "url": "https://codingchallenges.fyi/challenges/challenge-uniq",
   "time": "1 session", "roadmap": "roadmap #6 core-utils set",
   "spec": [
    "Read lines from a file or stdin; print only the first line of each run of adjacent identical lines, order preserved.",
    "Equality is byte-for-byte (<code>strcmp</code>); 'adjacent only' is the whole point: <code>a b a</code> prints all three. Put that sentence in the README so you don't 'fix' it later.",
    "<code>-c</code>: prefix each output line with its run count, right-aligned.",
   ],
   "ext": [
    "<code>-d</code> (only duplicated lines) and <code>-u</code> (only unique lines).",
    "Case-insensitive comparison mode.",
   ]},
  {"title": "grep", "url": "https://codingchallenges.fyi/challenges/challenge-grep",
   "time": "1–2 sessions", "roadmap": "§13 Unix &amp; CLI tools (substring version)",
   "spec": [
    "Print every line from the input files (or stdin) that contains the search string, prefixed with <code>filename:</code> when more than one file is searched.",
    "Exit status 0 if any line matched, 1 if none matched, so it's usable in shell conditionals.",
    "Handle the basic flags: <code>-i</code> case-insensitive, <code>-v</code> invert match, <code>-n</code> line numbers.",
    "Substring matching only for now: real regex is a Stage-3+ upgrade (after clox, a regex engine is a great project).",
   ],
   "ext": [
    "<code>-r</code>: recursive directory search.",
    "<code>-c</code>: count matches per file instead of printing lines.",
   ]},
 ],
},
"enumerated-types-enum.html": {
 "num": 22, "title": "Enumerated Types: enum",
 "drills": [
  "Declare <code>enum color { RED, GREEN, BLUE };</code> and print <code>RED</code>, <code>GREEN</code>, <code>BLUE</code> numerically. Then assign explicit values (<code>RED = 10</code>) and show <code>GREEN</code> follows. Explain why relying on the auto-follow is fragile across edits.",
  "Write a <code>const char *color_name(enum color c)</code> lookup using a parallel array (not a switch) and a compile-time assertion-style check that the array length matches the enum count (a <code>static_assert</code>-style guard, or just a comment if C11 <code>_Static_assert</code> wasn't covered; it returns in ch. 41).",
  "Show that enums are ints: assign an out-of-range value via cast (<code>(enum color)99</code>) and watch <code>color_name</code> handle or mishandle it. Decide your policy (clamp? 'unknown'?) and implement it.",
 ],
 "exercises": [
  "Refactor contact book v1: replace the menu's magic numbers (1=add, 2=list, …) with an <code>enum action</code>; add <code>INVALID</code> and make unknown input map to it. The menu dispatch becomes a switch on names, not digits.",
  "HTTP-status mini lookup: <code>enum status { OK = 200, NOT_FOUND = 404, … }</code> with <code>status_text()</code>. Sparse explicit values. Note the parallel-array lookup still works because you search, not index.",
  "State machine: a tiny download-simulation enum <code>{ IDLE, CONNECTING, DOWNLOADING, DONE, FAILED }</code> with legal-transition table (2D array of bool/enum) and a <code>transition(current, event)</code> that rejects illegal moves. This is CHIP-8 CPU design in miniature.",
 ],
 "project": None,
 "note": "Enum + transition table is the seed of every emulator CPU and every parser state machine you'll build (CHIP-8's fetch-decode-execute is exactly this shape).",
},
"pointers-iii-pointers-to-pointers-and-more.html": {
 "num": 23, "title": "Pointers III: Pointers to Pointers and More",
 "drills": [
  "Draw (on paper) the memory picture for <code>int x = 1; int *p = &amp;x; int **pp = &amp;p;</code>. Then print <code>x</code>, <code>*p</code>, <code>**pp</code>, and <code>&amp;x == *pp</code>. You must be able to draw it: every 'why is my array of strings broken' question is this picture.",
  "Implement <code>void reset(int **pp)</code> that sets the caller's pointer to <code>NULL</code>. Contrast with passing <code>int *</code> by value. This is the pattern behind <code>realloc</code>-wrappers and <code>argv</code> manipulation.",
  "Declare (no body needed) a function taking a function pointer: <code>void apply(int *arr, size_t n, int (*op)(int));</code>. Then make it a <code>typedef</code> (<code>typedef int (*unary_op)(int);</code>) and rewrite the declaration. Which is readable? Keep both in a comment.",
 ],
 "exercises": [
  "Generic <code>void swap_any(void *a, void *b, size_t size)</code> using <code>memcpy</code> through a stack buffer. Test on int, double, and a struct. Then explain in a comment why the temp buffer must be <code>unsigned char tmp[size]</code> (VLA) or fixed <code>unsigned char tmp[256]</code> with a size check, and pick one with reasons.",
  "<code>void apply(int *arr, size_t n, int (*op)(int))</code>: apply <code>double_it</code>, <code>square</code>, <code>negate</code> to the same array. Then write <code>int compose(int (*f)(int), int (*g)(int), int x)</code> = f(g(x)). This is functional programming in C: feel it.",
  "Rewrite <code>qsort</code> usage from scratch: sort an array of <code>struct contact</code> by name ascending, by name descending (reverse comparator: two lines), and by email. The comparators receive <code>const void *</code>: cast <em>inside</em>, compare, return. Three comparators, one sort call each, all correct.",
  "Array-of-function-pointers dispatch table: a 4-op calculator where <code>ops[i]</code> is <code>{&quot;+&quot;, add}</code> etc., matched by scanning the table. Extend with a new op without touching the dispatch code: that's the open/closed principle in 30 lines of C.",
 ],
 "project": None,
 "note": "This chapter is the single biggest unlock before clox (roadmap #12): lox objects, hash tables, and the VM dispatch loop are all 'pointers to pointers and function pointers' wearing costumes.",
 "unlocked": [
  {"title": "sort", "url": "https://codingchallenges.fyi/challenges/challenge-sort",
   "time": "1 week", "roadmap": "roadmap #6 core-utils set",
   "spec": [
    "Read all lines of a file (or stdin) into memory (dynamic array of line buffers) sort them, print the result.",
    "Default order: lexicographic byte order via <code>strcmp</code>.",
    "Flags, composable: <code>-r</code> (reverse), <code>-n</code> (numeric compare), <code>-u</code> (suppress duplicate output lines).",
    "<code>-n</code> must parse with <code>strtod</code> (ch. 15 skills): negatives, decimals, scientific notation; non-numeric lines sort as 0 or per GNU. Document your choice.",
    "Must survive 1,000,000 lines without dying: measure time and peak memory, write both in the README.",
   ],
   "ext": [
    "Numeric stability question: <code>qsort</code> isn't stable. Document whether yours is and whether you cared.",
    "<code>-k</code> field-key sorting (like <code>sort -k2,2n</code>): ambitious; the cut+sort composition is the real lesson.",
   ]},
  {"title": "json-parser", "url": "https://codingchallenges.fyi/challenges/challenge-json-parser",
   "time": "1–2 weeks", "roadmap": "roadmap #10, pre-Stage-3 warm-up; then read ~/_dev/reference/cJSON as the roadmap says",
   "spec": [
    "Parse a complete JSON document into a value tree: objects, arrays, strings, numbers, <code>true</code>/<code>false</code>/<code>null</code>.",
    "Strings: all escapes (<code>\\&quot; \\\\ \\/ \\b \\f \\n \\r \\t</code> and <code>\\uXXXX</code>); unterminated strings and bad escapes are errors with line/column positions.",
    "Numbers: optional minus, integer part, optional fraction, optional exponent; reject leading zeros (<code>01</code>) and bare <code>+</code>.",
    "Whitespace between tokens only; anything after the root value is an error.",
    "Value tree is a tagged union: <code>struct json_value { enum json_type type; union { double number; char *string; struct json_pair *obj; struct json_value **arr; int boolean; } u; size_t count; }</code>. Design this on paper first (roadmap ADR).",
    "<code>json_parse(const char *text, struct json_value **out)</code> plus <code>json_free(struct json_value *)</code> that recursively releases everything: leak-free under ASan on every test.",
    "Pass the challenge's test corpus: its sample valid files must parse and its invalid files must fail, exactly as labeled.",
   ],
   "ext": [
    "Serializer: tree → canonical compact JSON text, then a pretty-printer with indentation.",
    "Path lookup API: <code>json_get(root, &quot;a.b[0].c&quot;)</code>.",
    "The json-validator variant: validate without building the tree: notice how much simpler it is, and write one sentence on why.",
   ]},
 ],
},
"bitwise-operations.html": {
 "num": 24, "title": "Bitwise Operations",
 "drills": [
  "From memory, write the four idioms: set bit <code>k</code>, clear bit <code>k</code>, toggle bit <code>k</code>, test bit <code>k</code>: on <code>unsigned x</code>. Test each on <code>0</code>, one bit set, all bits set. These four lines are 90% of practical bit work.",
  "Predict, run: <code>1 &lt;&lt; 31</code> on 32-bit int (UB!); <code>1u &lt;&lt; 31</code> (defined). Explain <em>why</em> signed shift-left overflows and unsigned doesn't. Always shift unsigned. Write it as a rule in your notes.",
  "Show your machine's endianness: store <code>0x01020304</code> in an <code>unsigned int</code>, inspect its bytes via <code>unsigned char *</code>. Then do it via a <code>union</code>. Same answer both ways. Note the union version is the classic trick and the pointer version is the clearer one.",
 ],
 "exercises": [
  "Bitset library v1: <code>typedef struct { unsigned char bits[N/8]; } Bitset;</code> (fixed N=256) with <code>set/clear/toggle/test</code> built on the four idioms, plus <code>count()</code> (loop the idioms, or K&amp;R's <code>n &amp;= n-1</code> trick; implement both, time them), and <code>print()</code> as 64-char rows. Unit-test every function. This exact library is Huffman's alphabet table (roadmap #7).",
  "Packing exercise: a file-system-style flags word. Define <code>FS_RDONLY = 1&lt;&lt;0</code>, <code>FS_HIDDEN = 1&lt;&lt;1</code>, <code>FS_SYSTEM = 1&lt;&lt;2</code>, <code>FS_ARCH = 1&lt;&lt;3</code>; write <code>set_flag/clear_flag/has_flag</code>, and a <code>flag_string(flags, buf)</code> producing <code>&quot;rd,h,sys&quot;</code>-style output. Compare your design against real <code>stat</code> mode bits (<code>man 2 stat</code>).",
  "Simple checksums: implement XOR-of-all-bytes and 8-bit two's-complement additive checksum over a file; print both. Run it twice on the same file (identical results), then flip one byte and run again (both change). Then swap two bytes: the XOR and the additive sum both stay the same, which is why real formats use CRC32 instead.",
  "Bit rotation: <code>uint8_t rotl8(uint8_t x, unsigned n)</code> with correct wraparound for n &gt; 7. No loops: shifts + OR + mask. Compare against shifting by <code>n % 8</code> and explain why that's the key trick.",
 ],
 "project": None,
 "note": "The Bitset library is the deliverable: tagged as Huffman-critical in the roadmap (#7). If you build only one exercise set in this chapter, build that one properly.",
 "unlocked": [
  {"title": "huffman", "url": "https://codingchallenges.fyi/challenges/challenge-huffman",
   "time": "2–3 weeks", "roadmap": "roadmap #7, Stage 2",
   "spec": [
    "Build a byte-frequency table for the input file; construct the Huffman tree with a min-priority queue over the ≤256 byte symbols (array-based heap, or repeated-min selection, but the heap is the better lesson).",
    "Define and document YOUR file format: magic bytes, header (frequency table or serialized tree), then the bit stream. Fixed-width header fields: you're ch. 37 ready.",
    "Bit-level I/O: a bit-writer and bit-reader pair built from the ch. 24 idioms; pack codes MSB-first or LSB-first. Pick, document, be consistent.",
    "Decode: read header, rebuild tree, walk it bit-by-bit, emit bytes; output must be byte-identical to the original (<code>cmp</code> is the test).",
    "Edge cases that must work: empty file, file with a single distinct byte (degenerate tree: special-case it), large binary file.",
    "Report the compression ratio on every run; compare against <code>gzip</code> on the same files (expect to lose; write down exactly why gzip wins).",
   ],
   "ext": [
    "Compact header: store only the symbols that actually occur, with a count.",
    "Research one-pass adaptive Huffman, then decide against it and write the ADR paragraph (articulating why-not is the exercise).",
   ]},
  {"title": "duplicate-files", "url": "https://codingchallenges.fyi/challenges/challenge-duplicate-files",
   "time": "a few days", "roadmap": "roadmap #8, Stage 2 fun track",
   "spec": [
    "Recursively walk a directory tree (<code>dirent.h</code>, not covered in this guide; budget one evening with the man pages, that's a skill too).",
    "Group files by size first (cheap), then hash contents only within same-size groups using FNV-1a (your ch. 24 checksum exercise, promoted).",
    "Print groups of identical files as path lists, one group per block; no duplicates found → print nothing, exit 0.",
    "Unreadable file or directory: warning to stderr, keep walking, never crash.",
    "Symlinks: pick one policy (skip or follow), document it, justify it in the README.",
   ],
   "ext": [
    "<code>--min-size N</code> to skip small files.",
    "Detect hard links (same inode) without reading contents.",
   ]},
 ],
},
}
