# Zig 0.17.1 reference companion — sections Hello-World through Slices.
# Every code idiom below was compile-verified against zig 0.17.1.
# Section ids are the reference's own h2 ids (index.html#<id> links work).

DATA = {
"Hello-World": {
 "title": "Hello World",
 "drills": [
  "Build and run the hello program three different ways: <code>zig run hello.zig</code>, <code>zig build-exe hello.zig &amp;&amp; ./hello</code>, and <code>zig build-exe -O ReleaseSafe hello.zig</code>. Note the difference in binary size and in where the outputs land.",
  "Add a semicolon after the <code>try</code> line and read the compile error. Zig errors point at the *semantic* problem, not just the syntax — read the whole message, note the suggested fix.",
  "Change the greeting, then print it twice: once with <code>std.Io.File.stdout().writeStreamingAll(init.io, ...)</code> and once with <code>std.debug.print(&quot;{s}\\n&quot;, .{...})</code>. Both exist; learn when each is appropriate (debug.print for quick debugging, Io.File for real programs).",
  "Print every command-line argument, one per line: loop over <code>init.minimal.args.iterate()</code> with <code>while (it.next()) |arg|</code>. Run with <code>zig run hello.zig -- a b c</code> — note the <code>--</code> separator.",
 ],
 "exercises": [
  "Print a small ASCII-art box around <code>Hello, World!</code>.",
  "Print the program's own name (<code>std.fs.path.basename</code>… no, keep it simple: it's the first argument the iterator yields or not — check empirically and write the answer in a comment).",
  "Print the compile-time Zig version from <code>@import(&quot;builtin&quot;)</code>: <code>builtin.zig_version</code>. Compare with <code>zig version</code> on the command line.",
 ],
 "project": None,
 "note": "No project yet — the toolchain loop (edit → zig run → read error → fix) is the skill. The first project arrives at the Operators section.",
},
"Comments": {
 "title": "Comments",
 "drills": [
  "Comment every line of your hello program: <code>//</code> for line comments. Then convert the function-level explanation to a <code>///</code> doc comment and confirm your editor highlights it differently.",
  "Zig comments NEST: write <code>/* outer /* inner */ still outer */</code> and show it compiles. In C the first <code>*/</code> ends the comment — write the equivalent broken C version in a comment and note the difference. This kills a whole class of C bugs.",
 ],
 "exercises": [
  "Take your worst-commented earlier program and rewrite every comment to say *why*, not what. Delete any comment that just narrates the code. Compare readability before/after.",
  "Write a doc comment for a function documenting its parameters, return value, and error conditions — in the style you'll want on every public function from now on.",
 ],
 "project": None,
},
"Namespace": {
 "title": "Namespace",
 "drills": [
  "Everything at file scope is accessed through its name: <code>const std = @import(&quot;std&quot;);</code> then <code>std.Io.File.stdout()</code>. Trace each level: std → Io → File → stdout — open the std library source at <code>lib/std/Io.zig</code> (find it under your zig install) and find the <code>pub const File</code> declaration.",
  "Shadowing rules differ from C: a local variable may not shadow another local in the same scope, and container-level names are visible everywhere below. Write the three shadowing attempts from the reference, read each error, and keep the error messages — they return when you least expect them.",
 ],
 "exercises": [
  "Split a program into two files: <code>math_utils.zig</code> with <code>pub fn</code> declarations, imported via <code>@import(&quot;math_utils.zig&quot;)</code>. Prove that non-<code>pub</code> declarations are invisible from the importer (read the error). This is header/source separation, but the compiler enforces it.",
  "Write <code>const pi = 3.14159;</code> at file scope and use it inside a function — then rename the use to <code>namespace.pi</code> and read the error. Explain file-scope lookup in one comment.",
 ],
 "project": None,
},
"Identifiers": {
 "title": "Identifiers",
 "drills": [
  "List five identifiers that are legal in C but illegal in Zig (starting with a digit, containing <code>$</code>, double underscores, uppercase-with-underscores…) and let the compiler confirm each.",
  "Zig convention is load-bearing: <code>snake_case</code> for variables/functions/files, <code>CamelCase</code> for types. Rename one of your programs to full convention and feel how <code>std.Io.Writer.Allocating</code> reads once you know the rule.",
 ],
 "exercises": [
  "Take the contact-book struct names from your C project (snake_case structs like <code>struct contact</code>) and rename them idiomatically for Zig (<code>Contact</code>). Keep the rename list — you'll port this project later.",
 ],
 "project": None,
},
"Values": {
 "title": "Values",
 "drills": [
  "Print <code>@TypeOf</code> (via std.debug.print with <code>{s}</code> on <code>@tagName(@TypeOf(x))</code> won't always work — use <code>comptime</code> assignment or just compare types) of: <code>42</code>, <code>4.2</code>, <code>'c'</code>, <code>&quot;hello&quot;</code>, <code>true</code>, <code>null</code>. Note which are comptime-known.",
  "Integer literals in four bases: <code>0b1010</code>, <code>0o12</code>, <code>10</code>, <code>0xA</code> — print all four and show they compare equal. Add digit separators <code>1_000_000</code> and print.",
  "A string literal's type is <code>*const [5:0]u8</code> (pointer to null-terminated array). Show <code>@TypeOf(&quot;hello&quot;).len</code> vs slicing it: <code>&quot;hello&quot;[1..4]</code> gives <code>ello</code> of type <code>*const [3]u8</code> — coerces to slice. Play until this feels normal; it's the basis of chapter 'Slices'.",
 ],
 "exercises": [
  "Write <code>const answer = 42;</code> — then try <code>answer = 43;</code> and read the error. Top-level constants are comptime-known forever; <code>var</code> at top level is a global. Demonstrate one of each and explain the difference in a comment.",
  "Port the C exercise 'print sizes of all types': <code>@sizeOf(u8)</code>, <code>u16</code>, <code>u32</code>, <code>u64</code>, <code>usize</code>, <code>i32</code>, <code>f32</code>, <code>f64</code>, <code>bool</code>, <code>*u8</code>. Compare against your C table from the Beej guide ch. 14 — same numbers?",
 ],
 "project": None,
},
"Zig-Test": {
 "title": "Zig Test",
 "drills": [
  "Create <code>math_test.zig</code> with <code>const std = @import(&quot;std&quot;); test &quot;basic&quot; { try std.testing.expectEqual(4, 2 + 2); }</code> and run <code>zig test math_test.zig</code>. Now make it fail and read the output — the panic trace shows exact values; learn to read it.",
  "Use <code>std.testing.expectEqual(expected, actual)</code> (note argument order — error messages read 'expected X found Y'), <code>expectEqualStrings</code>, <code>expectError</code>, <code>expectApproxEqAbs</code> for floats. Write one passing test per helper.",
  "Test-only blocks: a <code>test</code> declaration compiles into the test binary but never into your real program. Prove it: put a syntax error inside a test block, run <code>zig build-exe</code> on the file — succeeds; <code>zig test</code> — fails. Conclusion in a comment.",
 ],
 "exercises": [
  "TDD warmup: write a failing test for <code>fn absDiff(a: u32, b: u32) u32</code>, run it (red), implement, run (green). This red-green loop is the Zig default workflow — from now on, every exercise in this bundle starts as a test.",
  "Write tests for boundary values that bit you in C: 0, 1, <code>std.math.maxInt(u32)</code>, empty string, single element. The C guide called these 'the tests that matter' — same list applies.",
 ],
 "project": None,
 "note": "Zig Test is where this bundle diverges from the C guide's habits: in C, tests were a finishing-pass activity. In Zig they come first — get used to <code>zig test</code> being your primary run command for the next several sections.",
},
"Variables": {
 "title": "Variables",
 "drills": [
  "Declare <code>var x: i32 = 5;</code>, mutate it, print. Then remove the mutation and read the compiler error: 'local variable is never mutated' — the compiler *demotes* var to const for you. This is Zig's way of making mutability explicit; appreciate it.",
  "<code>undefined</code>: <code>var y: i32 = undefined;</code> then set it before use. Show that using it before assignment is detected in Debug/ReleaseSafe (and explain why that's 'illegal behavior', not UB-of-the-C-kind).",
  "Copy semantics: assign <code>var b = a;</code> for an integer — value copy, same as C. Keep this in mind for slices and structs later; the rules differ per type and the reference will walk them.",
 ],
 "exercises": [
  "Fahrenheit→Celsius with variables and a conversion function — but write the conversion as a pure function and the loop/table as the caller, with one <code>zig test</code> per known value pair (0°F = -17.78°C, 100°F = 37.78°C, 212°F = 100°C).",
  "A running-sum program over a comptime-known array <code>const data = [_]i32{3, 1, 4, 1, 5};</code> — but the point is the tests: assert sum, count, and mean (as f64) separately.",
 ],
 "project": None,
},
"Integers": {
 "title": "Integers",
 "drills": [
  "Overflow: <code>var x: u8 = 255; x += 1;</code> — run in Debug, read the panic ('integer overflow'). Now build with <code>-O ReleaseFast</code> and observe silence — this is the C signed-overflow situation, but Zig makes you *choose* your safety level explicitly. Write the rule down.",
  "Explicit wrapping when you want it: <code>x +%= 1</code> wraps to 0 silently and safely. Write the four wrapping ops (<code>+% -% *% +%=</code>) and one test each showing the wrap. Compare against C's <code>unsigned</code> wraparound — same result, but opt-in per operation.",
  "<code>@intCast</code> vs <code>@as</code>: <code>@as(u64, x)</code> is a coercion that can't fail; <code>@intCast</code> asserts the value fits (panics in safe modes if not). Write both for <code>u8 → u64</code> (coercion is fine) and <code>u64 → u8</code> (cast, then test the panic case).",
  "Print in bases: <code>std.debug.print(&quot;{b} {o} {x} {d}&quot;, .{n, n, n, n})</code> — binary, octal, hex, decimal in one line. This is the formatter you'll use for the converter project.",
 ],
 "exercises": [
  "Port your C digit-sum exercise: <code>fn digitSum(n: u32) u32</code> using <code>%</code> and <code>/</code>, with tests: 0, 7, 1204 → 7, single digits, <code>maxInt(u32)</code>.",
  "Minutes→hours:minutes formatter (<code>754 → &quot;12h 34m&quot;</code>) using <code>@divTrunc</code> and <code>@rem</code> — note Zig has no C-style implicit truncation; division of ints is exact, and the compiler forces you to say which rounding you want (<code>@divTrunc/@divFloor/@divExact</code>, <code>@rem/@mod</code>).",
  "Hamming weight (population count): count set bits by looping (<code>n &amp;= n - 1</code> trick from the C guide ch. 24 works identically). Tests: 0 → 0, 7 → 3, 0xFF → 8.",
 ],
 "project": None,
},
"Floats": {
 "title": "Floats",
 "drills": [
  "Types: <code>f16 f32 f64 f80 f128</code> via <code>@sizeOf</code>. Default float literal is <code>comptime_float</code> — coerce with <code>@as(f64, 3.14)</code> or a typed const.",
  "Conversions: <code>@floatFromInt</code> and <code>@intFromFloat</code> — the latter truncates toward zero (same rule as C's cast). Show <code>@intFromFloat(@as(f64, 3.9)) == 3</code> and the negative case.",
  "Precision honesty: print <code>0.1 + 0.2</code> with <code>{d}</code> (full precision) — the extra digits appear, same as C. Then use <code>{d:.2}</code> rounding for display. Never compare floats with <code>==</code>; use <code>std.math.approxEqAbs</code> — test both the wrong and right way.",
 ],
 "exercises": [
  "Quadratic solver with <code>std.math.sqrt</code>: pure function returning both roots (handle the a=0 degenerate case with an error union — preview of the Errors section, or return optionals). Tests: x²-5x+6 (roots 2, 3), x²+1 (no real roots — what's the honest return type?).",
  "Compound interest: <code>fn balance(principal: f64, rate: f64, years: u32) f64</code> — tests at 0 years, 1 year by hand-computed value, 10 years with <code>approxEqAbs</code>.",
  "Halving loop: how many halvings of 1.0 until a f32 hits 0 vs an f64 (loop <code>x /= 2</code> while <code>x &gt; 0</code>) — the count difference should be ~29 (f32 has 23 mantissa bits, f64 52). Verify and explain in a comment.",
 ],
 "project": None,
},
"Operators": {
 "title": "Operators",
 "drills": [
  "Equality: integers compare with <code>==</code>; slices/strings must use <code>std.mem.eql(u8, a, b)</code>. Write both the wrong way (read the compile error — Zig refuses to compare slices with ==) and the right way.",
  "Logical <code>and/or</code> are keywords, short-circuiting, and take bools only — no truthiness. Try <code>if (1)</code> and read the error; then write the explicit <code>if (x != 0)</code>. This is Zig refusing C's whole class of <code>=</code>-vs-<code>==</code> and truthiness bugs.",
  "The ternary is <code>if</code> as an expression: <code>const abs = if (x &lt; 0) -x else x;</code> — both branches required, type must match. Port your C ternary drills to this form.",
  "Null-coalescing family (preview): <code>orelse</code> for optionals and <code>catch</code> for errors return here formally in the Optionals/Errors sections — note them now.",
 ],
 "exercises": [
  "Write and fully test: <code>clamp(x, lo, hi)</code>, <code>isLeapYear(y)</code> (the &amp;&amp; || chain from C becomes <code>and/or</code> keywords), <code>signOf(x) i8</code> returning -1/0/1 via if-expression.",
  "Port your C 'integer average without overflow' exercise: <code>fn avg(a: i64, b: i64) i64</code> using <code>a + @divTrunc(b - a, 2)</code> — plus a second version accumulating in i128 and casting down with <code>@intCast</code>. Property test: for random-ish edge pairs (maxInt-1, maxInt), both versions agree.",
 ],
 "project": {
  "name": "calc — tested math toolkit",
  "time": "1–2 sessions",
  "roadmap": "Zig track warmup; the C twin is Beej-ch.3-era exercises, now test-first.",
  "teaches": "Pure functions, zig test as the default loop, doc comments, float discipline, std.math.",
  "mvp": [
   "A <code>calc.zig</code> library (no main) with doc-commented pure functions: <code>fToC/cToF</code>, <code>quadraticRoots</code> (returning an error union — errors section comes later, so a <code>QuadraticError</code> set with <code>Linear</code>/<code>NoRealRoots</code> is acceptable early), <code>digitSum</code>, <code>compoundInterest</code>, <code>isLeapYear</code>, <code>clamp</code>.",
   "A test block per function: typical value, boundary, and error/edge cases — minimum 15 tests, all via <code>zig test calc.zig</code>.",
   "No <code>std.debug.print</code> anywhere — the library is consumed only by tests. (A one-line <code>main.zig</code> demo binary may call into it.)",
  ],
  "extensions": [
   "Add <code>fn formatSize(bytes: u64, buf: []u8) []const u8</code> (the '1.5 KiB' formatter) using <code>std.fmt.bufPrint</code> — tests assert exact strings.",
   "Add <code>fn parseU32(s: []const u8) !u32</code> — hand-rolled, no std.fmt.parseInt — with an error set <code>{Empty, InvalidChar, Overflow}</code>.",
  ],
  "done": [
   "<code>zig test calc.zig</code> green; <code>zig build-exe -O ReleaseSafe</code> on the demo main clean.",
   "Doc comment on every pub fn: one line what, one line edge cases.",
   "README.md: build/test instructions, the API table, lessons learned (what did the compiler catch?).",
  ],
 },
},
"Arrays": {
 "title": "Arrays",
 "drills": [
  "Fixed arrays: <code>var a = [_]i32{1, 2, 3};</code> — length is comptime-known (<code>a.len</code> is a comptime_int), bounds are checked in safe modes. Trigger the bounds panic on purpose (<code>a[10]</code>) and read it; then compile <code>-O ReleaseFast</code> and discuss what 'no checks' means. The C OOB lesson, but opt-in.",
  "Init patterns: <code>const a: [10]i32 = @splat(0);</code> (fill: the old <code>[_]i32{0} ** 10</code> repetition operator was removed in 0.17), <code>undefined</code>, <code>.{}</code> empty. Show <code>var buf: [16]u8 = @splat(0);</code> is the Zig idiom for C's <code>char buf[16] = {0}</code>.",
  "Multidimensional: <code>var m = [_][3]i32{.{1,2,3}, .{4,5,6}};</code> — rectangular only (arrays of arrays). Index <code>m[r][c]</code> like C; row count via <code>m.len</code>, column count via <code>m[0].len</code>.",
 ],
 "exercises": [
  "Matrix add with comptime-known sizes (<code>fn addMat(comptime n: usize, a: [n][n]i32, b: [n][n]i32) [n][n]i32</code> — generics already, via comptime params; full treatment in the comptime section). Tests with 2×2 and 3×3.",
  "Reverse in place with two indices (<code>while (lo &lt; hi) : ({ lo += 1; hi -= 1; })</code> — the continue-expression slot is the Zig loop idiom; practice it here). Tests: even length, odd length, length 0, length 1.",
  "Dice histogram without randomness yet: count occurrences in a fixed array of 'rolls', print a text bar per face. The random version arrives at the Memory section.",
 ],
 "project": None,
},
"Pointers": {
 "title": "Pointers",
 "drills": [
  "<code>&amp;</code> and <code>.*</code> work as in C for single items: write <code>swap</code> on <code>*i32</code> and port your C swap proof side by side. Then the differences: no pointer arithmetic on single-item pointers (<code>p + 1</code> is a compile error), and <code>*T</code> must be aligned and non-null.",
  "Many-item pointers <code>[*]u8</code> DO support <code>ptr + i</code> and <code>ptr[i]</code> — this is the C-pointer-arithmetic escape hatch, used with raw buffers and C interop. Write a loop over a <code>[*]const u8</code> with an explicit end pointer, C-style, and note how rarely you'll want this once slices exist.",
  "The C <code>void *</code> is <code>*anyopaque</code> (and <code>?*anyopaque</code> for nullable). Declare one, pass a <code>*u32</code> into it, cast back with <code>@ptrCast</code>/<code>@alignCast</code>, and read the alignment rules in the reference — @alignCast is a promise, breaking it is illegal behavior.",
  "Optional pointers: <code>?*T</code> is a nullable pointer — the C <code>NULL</code>, but type-checked. <code>if (p) |ptr|</code> pattern; <code>null</code> default. Zig's biggest gift over C, used everywhere.",
 ],
 "exercises": [
  "Port your C ch.5 pointer exercises that still make sense: swap via pointer, minmax via out-parameters — then rewrite minmax to RETURN a struct <code>MinMax{min, max}</code> instead of out-params (Zig style: return values beat out-params; multiple return values via tuples/structs). Write both versions and compare call sites.",
  "A tiny 'arena of nodes': allocate an array of 16 <code>Node</code> structs, link some with <code>*Node</code> next pointers, walk the chain counting nodes. Fixed storage, raw pointers, no allocator — the CHIP-8 memory array is exactly this shape.",
 ],
 "project": None,
 "note": "For a C learner the headline is: single-item pointers have no arithmetic, nullability is a type (<code>?*T</code>), and slices (next section) replace 90% of what you used raw pointers for in C.",
},
"Slices": {
 "title": "Slices",
 "drills": [
  "A slice is a fat pointer: <code>[]const u8</code> = {ptr, len}. Slice an array: <code>data[1..4]</code>; full slice: <code>data[0..]</code>; open ranges <code>data[2..]</code>, <code>data[..3]</code>. Bounds-checked at runtime in safe modes — trigger the panic once, deliberately.",
  "String slices: <code>const s: []const u8 = &quot;hello&quot;;</code> then <code>s.len</code>, <code>s[0]</code> is <code>h</code>. Iterate with <code>for (s) |ch|</code> and with index <code>for (s, 0..) |ch, i|</code>. No NUL terminator visible, no strlen — the length travels with the slice.",
  "Sentinel-terminated slices <code>[:0]const u8</code> exist for C interop (guaranteed trailing 0). Convert <code>[:0]const u8 ↔ []const u8</code> and note when you need the sentinel (calling C).",
  "<code>std.mem</code> is your string/utility belt: <code>std.mem.eql</code>, <code>std.mem.indexOfScalar</code>, <code>std.mem.splitScalar</code>, <code>std.mem.trim</code>, <code>std.ascii.toUpper</code>. Rewrite your C <code>my_strcmp</code> as a three-line <code>std.mem.eql</code> wrapper and reflect (in the README habit) on when hand-rolling is worth it.",
 ],
 "exercises": [
  "Port word-reversal: <code>fn reverseWords(buf: []u8) void</code> reversing word order in place ('the quick brown fox' → 'fox brown quick the'). Two-pointer reversals from the C guide ch. 11 translate directly — do it, then add tests (empty, single word, multiple spaces? document your contract).",
  "Palindrome checker over a slice: <code>fn isPalindrome(s: []const u8) bool</code> ignoring case and spaces. Tests from the C list: 'racecar', 'Was it a car or a cat I saw', 'abc', ''.",
  "Line splitter: use <code>std.mem.splitScalar(u8, data, '\\n')</code> to count lines, words (split on whitespace via <code>std.mem.tokenizeAny</code>), and bytes of a string constant — the word-count core, in 15 lines, fully testable.",
 ],
 "unlocked": [
  {"title": "cat (Zig port)", "url": "https://codingchallenges.fyi/challenges/challenge-cat",
   "time": "1 session", "roadmap": "port of the C guide's ch.9 unlock card — same spec, new language",
   "spec": [
    "No arguments: stream stdin to stdout. One or more file arguments: print each file in order, concatenated.",
    "Open files with <code>std.Io.Dir.cwd().openFile(init.io, path, .{})</code>; unreadable file → stderr message naming it, continue, exit 1 at the end (<code>std.process.exit(1)</code> — noreturn section).",
    "Read via <code>file.readerStreaming(init.io, &amp;buf).interface</code> and write via <code>std.Io.File.stdout().writeStreamingAll</code>, in chunks — don't read whole files into memory for a copy tool.",
    "Byte-identical: <code>cmp &lt;(./zcat f) f</code> for text, empty, and binary files.",
   ],
   "ext": [
    "Compare line counts and runtime against your C cat on a 1 GB file (roadmap: profile before optimizing).",
   ]},
  {"title": "head (Zig port)", "url": "https://codingchallenges.fyi/challenges/challenge-head",
   "time": "1 session", "roadmap": "port of the C guide's ch.9 card",
   "spec": [
    "Default first 10 lines of file or stdin; <code>-n N</code> overrides (N=0 → nothing; N &gt; file → whole file).",
    "Stream line-by-line: read into a fixed buffer with the Reader interface, emit until N lines or EOF.",
    "Missing file: stderr message, exit 1.",
   ],
   "ext": [
    "<code>-c N</code> byte mode; multiple files with <code>==&gt; name &lt;==</code> headers.",
   ]},
 ],
},
}
