# Zig 0.17.1 reference companion — sections struct through comptime.

DATA = {
"struct": {
 "title": "struct",
 "drills": [
  "Define <code>const Point = struct { x: f64, y: f64 };</code> — note: the struct is a *type value*; <code>p: Point</code> uses it like any other type. Print <code>@sizeOf(Point)</code> and <code>@alignOf(Point)</code> (your C ch.41 audit, one line each now).",
  "Struct literals: <code>Point{ .x = 1, .y = 2 }</code> and positional <code>Point{ .x, .y }</code> (0.17 shorthand inside the defining namespace; the reference shows the canonical <code>.x = 1</code> form — use that). Default values: <code>y: f64 = 0</code> in the declaration, then omit in literals.",
  "Methods: a function inside the struct with <code>self: Point</code> first param: <code>fn dist(a: Point, b: Point) f64</code> or method-call style <code>p.norm()</code>. Write <code>distTo(self: Point, other: Point)</code> and call it both ways — <code>a.distTo(b)</code> is sugar for <code>Point.distTo(a, b)</code>. No hidden <code>this</code>; it's explicit, like Python.",
  "Tuples: <code>const kv = .{ &quot;key&quot;, 42 };</code> — anonymous struct with numbered fields. Return a tuple from a function to return 'multiple values' (this is the idiomatic minmax!).",
 ],
 "exercises": [
  "Port the C contact struct: <code>const Contact = struct { name: []const u8, phone: []const u8, email: []const u8 };</code> — note the strings are SLICES, no copying, no char arrays. Build three contacts, print a table with <code>std.fmt</code> field widths. The persistence version is the ch.21-unlock project when you get there.",
  "<code>const Time = struct { hour: u8, minute: u8, second: u8 };</code> with <code>addSeconds(self: Time, s: u32) Time</code> doing carry arithmetic (23:59:59 + 2s = 00:00:01). Tests: wrap at 60s, 60m, 24h, plus the example. Compare with your C ch.8 version — same arithmetic, but the return-value style replaces C's struct-by-value gymnastics.",
  "<code>Rect</code> from two Points with <code>area</code>, <code>contains(Point)</code>. Draw two rects on paper, encode them as tests. (Direct C ch.8 port.)",
 ],
 "unlocked": [
  {"title": "cut / uniq / tr (Zig ports)", "url": "https://codingchallenges.fyi/challenges/challenge-cut",
   "time": "1 session each", "roadmap": "ports of the C guide's ch.21 cards — same specs",
   "spec": [
    "Same must-be-capable-of lists as your C versions (field selection with ranges; adjacent-run dedup with -c; translate/delete sets) — pull your own C code and port it, line-discipline by line-discipline.",
    "Everything testable: pure line-processing functions <code>fn processLine(in: []const u8, out: *std.ArrayList(u8)) !void</code> + a thin stdin/stdout main. The C version's stream logic becomes testable pure functions — that's the Zig payoff.",
   ],
   "ext": [
    "Property-test against your C binaries: run both on random inputs, diff outputs.",
   ]},
 ],
},
"enum": {
 "title": "enum",
 "drills": [
  "Declare <code>const Color = enum { red, green, blue };</code> — enum values are namespaced: <code>Color.red</code>. This alone kills C's global-namespace pollution; note it.",
  "Exhaustive switch: <code>switch (c) { .red =&gt; ..., .green =&gt; ..., .blue =&gt; ... }</code> — omit a case and the compiler errors (it *knows* you didn't handle blue). This is the ch.22 C exercise, enforced by the type system. Then add a case and watch it become the compile error you want.",
  "Explicit values and conversions: <code>enum(u8) { ok = 200, not_found = 404 }</code>; <code>@intFromEnum(s)</code> and <code>@enumFromInt</code> (the latter is unsafe for invalid values — <code>std.enums</code>? no: it has an inferred return; invalid input is illegal behavior, so validate first).",
  "<code>@tagName(c)</code> returns <code>&quot;red&quot;</code> — the C color_name parallel array, built in, and it CANNOT drift out of sync with the enum. Delete your C parallel-array habit.",
 ],
 "exercises": [
  "HTTP status enum with <code>fn text(s: Status) []const u8</code> via exhaustive switch — 200/404/500 plus three more. Tests assert the strings. Then deliberately omit a case and paste the compile error into a comment as a reminder.",
  "The menu refactor from C ch.22, Zig-style: <code>const Action = enum { add, list, search, quit };</code> and a <code>fn prompt() !Action</code> mapping user input to enum (invalid input → retry). The switch on <code>Action</code> must be exhaustive — the C 'magic numbers' problem is unrepresentable here. Reflect in one comment on what C would have allowed.",
  "State machine: <code>const State = enum { idle, connecting, downloading, done, failed };</code> with a comptime-built transition table (2D array indexed by <code>@intFromEnum</code>) and <code>fn transition(s: State, ev: Event) TransitionError!State</code> rejecting illegal moves. This is the CHIP-8 CPU dispatch shape — tag it in a comment for future-you.",
 ],
 "project": None,
},
"union": {
 "title": "union",
 "drills": [
  "Tagged union: <code>const Value = union(enum) { number: f64, text: []const u8, flag: bool };</code> — the tag is implicit (a hidden enum). Switch on it: <code>switch (v) { .number =&gt; |n| ..., .text =&gt; |t| ..., .flag =&gt; |b| ... }</code> — exhaustive, payload captured with <code>|name|</code>.",
  "Safety: accessing the wrong active field is detected in safe modes (runtime panic). Demonstrate: set <code>.number</code>, read <code>.text</code> under <code>zig test</code> (Debug) — panic, with a clear message. This is C's union footgun, defused.",
  "Untagged <code>union</code> and <code>extern union</code> exist for C-layout interop — you now know they exist and should avoid them until you're parsing binary formats with known layouts (your BMP-tool skills transfer).",
 ],
 "exercises": [
  "Build the JSON value tree from the C guide's ch.23 card, Zig-flavored: <code>const Json = union(enum) { null_v: void, bool_v: bool, num: f64, str: []const u8, arr: []Json, obj: []Pair }</code> with <code>const Pair = struct { key: []const u8, value: Json };</code>. Write <code>fn freeJson(alloc, *Json)</code> with errdefer-free recursion… actually with an allocator and slices — recursive free is the exercise. (Full parser is an unlock card at comptime.)",
  "A <code>Config</code> type where each field can be 'unset | value': <code>union(enum) { unset: void, set: u32 }</code> per field, or one optional per field — implement BOTH, write the ADR paragraph on which you'd ship (roadmap §7: trade-off articulation).",
 ],
 "project": None,
 "note": "union(enum) + exhaustive switch is how Zig does dynamic typing safely. Every interpreter value model (clox's Value, your JSON tree) is this pattern.",
},
"opaque": {
 "title": "opaque",
 "drills": [
  "<code>const Handle = opaque {};</code> — a type with unknown size: you can hold <code>*Handle</code> but never <code>Handle</code> by value. This is the C incomplete-type / opaque-struct pattern (Beej ch.35's dynarray-v3), as a first-class language feature.",
  "Sketch the API boundary: <code>extern fn thing_create() ?*Thing; extern fn thing_destroy(t: *Thing) void;</code> — opaque pointer across an ABI boundary. You don't need to build it; recognize the pattern when you meet it in C libraries (FILE*).",
 ],
 "exercises": [
  "One paragraph (comment): when would you use <code>opaque {}</code> in pure Zig vs just not exporting internals? (Answer sketch: cross-language ABI, and hiding implementation details behind a stable pointer type.)",
  "Build the mini-API: <code>const Store = opaque {};</code> with <code>extern fn store_create() ?*Store; extern fn store_put(s: *Store, k: [*:0]const u8, v: [*:0]const u8) bool; extern fn store_destroy(s: *Store) void;</code> — implemented in a small C file (your ch.18-C skills) and called from Zig via a linked build. The opaque type made the ABI boundary explicit; write the one-sentence observation.",
  "Prove the safety: try <code>var s: Store = undefined;</code> (by value) — the compile error is the entire point of the section; paste it into a comment.",
 ],
 "project": None,
 "optional": True,
},
"Blocks": {
 "title": "Blocks",
 "drills": [
  "Blocks are expressions with values: <code>const x = blk: { break :blk 42; };</code> — labeled break carries the value out. This replaces C's 'declare-then-assign-in-branches' pattern; the value is produced, not mutated.",
  "Labels work on loops too (coming at while/for): <code>outer: for (...) { ... continue :outer; }</code> — C's labeled-continue, but typed.",
 ],
 "exercises": [
  "Rewrite a two-branch C-style 'result variable mutated in if/else' as a single <code>const</code> bound to a block or if-expression. The compiler's 'never mutated' hint will push you here constantly — get ahead of it.",
 ],
 "project": None,
},
"switch": {
 "title": "switch",
 "drills": [
  "Switch as expression: <code>const name = switch (color) { .red =&gt; &quot;red&quot;, ... };</code> — exhaustive over enums, all branches one type. Multi-prong: <code>1, 2, 3 =&gt;</code>; ranges: <code>0...9 =&gt;</code>; capture with guards: <code>0...9 =&gt; |d| std.debug.print(&quot;{d}&quot;, .{d})</code>.",
  "On integers, exhaustiveness needs <code>else</code> — the compiler tells you when. On strings: NOT allowed (slices aren't switchable) — that's your signal to use enums or if-chains. Write the attempted string-switch error message down.",
  "switch prongs can't fall through (no C fallthrough bug class), and each prong is a block: <code>=&gt; blk: { ... break :blk value }</code> for multi-statement branches producing values.",
 ],
 "exercises": [
  "FizzBuzz with a switch on the pair <code>.{ i % 3 == 0, i % 5 == 0 }</code> — a 4-prong exhaustive bool-pair switch. Compare line count with your C if-chain.",
  "Roman numeral converter for 1–3999 using range prongs (thousands/hundreds/tens/ones decomposition) — pure function + table tests. The ranges <code>1000...3999</code> etc. do the heavy lifting; note in a comment how C's switch couldn't do this.",
  "Port the C grade/marks classifier using ranges; add an unreachable-sentinel discussion: what does the <code>else</code> prong do for out-of-contract input — return an error? panic? document your choice (roadmap ADR habit).",
 ],
 "project": None,
},
"while": {
 "title": "while",
 "drills": [
  "The continue-expression slot: <code>while (i &lt; 10) : (i += 1)</code> — increment in the header, body for work only. Port one of your C <code>for</code> loops to this shape and back; keep the form where the increment is hard to forget.",
  "<code>while (it.next()) |item|</code> — the optional-driven loop (iterators, args, lines). You've met it for args; now it's the canonical 'pull until null' loop everywhere in std.",
  "<code>while-else</code>: the <code>else</code> runs when the condition is false WITHOUT <code>break</code> — the 'search succeeded vs looped out' distinction C expresses with a flag variable. Write find-or-report-both-ways and keep the while-else version.",
  "<code>while (true)</code> is how you write infinite loops; <code>break</code>/<code>continue</code> as usual; labeled variants <code>break :outer</code>.",
 ],
 "exercises": [
  "Euclid's GCD — port from C ch.4 (<code>while (b != 0) : (b = a % b)</code> with a swap; write it cleanly). Tests: (48,36)→12, (17,5)→1, (0,5)→5, (n,n)→n.",
  "Collatz steps-to-1 counter for u64 — with a test at 27 (takes 111 steps) and maxInt sanity. Overflow: the 3n+1 step can overflow for huge n — use <code>u128</code> or document the input domain; the compiler will NOT let you ignore it (integer overflow panics in safe modes — that's the point).",
  "Digit-by-digit processing WITHOUT string conversion: extract digits of a u64 via <code>@rem(n, 10)</code>/<code>@divTrunc(n, 10)</code> in a while loop — this is the converter project's core loop; prototype it here with tests.",
 ],
 "project": {
  "name": "conv — number base converter (Zig)",
  "time": "1–2 sessions",
  "roadmap": "Zig twin of Beej-guide project #1 (C ch.3). If you built the C version, port it; if not, build it fresh.",
  "teaches": "while loops with continue-expressions, @divTrunc/@rem discipline, slices as buffers, std.fmt, error unions in parsing.",
  "mvp": [
   "Interactive loop: prompt, read a line from stdin (<code>std.Io.File.stdin().readerStreaming(...).interface</code>), parse as u64, print binary/octal/decimal/hex — conversions by repeated division (no std.fmt base tricks for the binary path; feel the algorithm).",
   "Hand-rolled <code>fn parseU64(s: []const u8) ParseError!u64</code> with error set <code>{Empty, InvalidDigit, Overflow}</code>; invalid input prints the error and re-prompts (never loops forever on garbage — the C lesson carries over).",
   "Output via a fixed <code>var buf: [66]u8 = undefined;</code> filled from the end; print the used slice. No allocation needed — note in a comment how C's buffer anxiety disappears when slices carry their length.",
  ],
  "extensions": [
   "Arbitrary bases 2–36 (digits 0-9A-Z), both directions.",
   "Parse from any base: <code>fn parseIntBase(s, base) !u64</code> — reuse for the input side.",
   "Read flags instead of prompts: <code>-b 2 1010</code> via <code>init.minimal.args.iterate()</code> — the hexview-v2 pattern.",
  ],
  "done": [
   "<code>zig test</code>: conversions round-trip (parse(print(n, base), base) == n) for bases 2, 8, 10, 16 over edge values 0, 1, maxInt(u64).",
   "Garbage input re-prompts; EOF exits cleanly.",
   "README: build/run, the algorithm in one paragraph, what you ported from C (if applicable) and what you redesigned.",
  ],
 },
},
"for": {
 "title": "for",
 "drills": [
  "Three forms: <code>for (slice) |item|</code>, <code>for (slice, 0..) |item, i|</code> with index, <code>for (a, b) |x, y|</code> over two slices in lockstep (lengths must match — compile-time error otherwise). No C-style <code>for(init; cond; step)</code> — that's <code>while</code>'s job now; make peace with it.",
  "<code>for</code> over arrays, slices, and ranges <code>0..n</code>; <code>for-else</code> mirrors while-else (no break ⇒ else runs).",
  "Pointer capture: <code>for (&amp;slice) |*item| item.* += 1</code> — mutate in place via pointer capture. This is how 'changing arrays in functions' works in Zig: pass the slice, capture pointers.",
 ],
 "exercises": [
  "FizzBuzz 1..=100 with <code>for (1..101)</code> — collect output into an <code>std.ArrayList(u8)</code> with <code>writer().print</code>, assert the exact full string in ONE test (golden-master test — powerful technique, note it).",
  "Vowel counter with <code>for (s) |ch|</code> + <code>switch (ch)</code> on character ranges ('a'...'z' prongs) — count vowels, consonants, digits, other, return a struct of counts. Tests from the C list.",
  "Nested for: multiplication table as a formatted string; then the 3×3 matrix sum from C ch.6, using lockstep <code>for (a, b) |x, y|</code> for element-wise add.",
 ],
 "project": None,
},
"if": {
 "title": "if",
 "drills": [
  "<code>if</code> as expression (met at Operators): both branches, same type, <code>else</code> mandatory. Optional capture: <code>if (maybe) |v| { use v } else { ... }</code> — v is the unwrapped value, non-null inside the branch. This replaces C's NULL-check-and-deref dance; the safety is structural.",
  "<code>if</code> with error capture: <code>if (maybe_error) |v| {} else |err| switch (err) {...}</code> — same shape for errors; full treatment at the Errors section.",
  "No truthiness: conditions must be bool. <code>if (x)</code> where x is a number is a compile error — you've seen it; it's the rule, not a style choice.",
 ],
 "exercises": [
  "Sign classifier returning an enum <code>const Sign = enum { neg, zero, pos };</code> — exhaustive switch on it in the caller; tests all three plus boundary 0.",
  "<code>fn maxOf(s: []const i32) ?i32</code> — empty slice returns null (honest type), tests cover empty/single/max-first/max-last. The C 'return error code + out-param' pattern is now a <code>?</code> return type.",
  "Combine: parse a line 'name = value', split on '=' with <code>std.mem.indexOfScalar</code>, return <code>?Pair</code> (null if no '='), test both branches and the empty-value edge.",
 ],
 "project": None,
},
"defer": {
 "title": "defer",
 "drills": [
  "LIFO execution: three defers in a row execute in reverse order. Prove it with prints — this single experiment explains file-close ordering, unlock-after-lock, free-after-alloc.",
  "<code>defer</code> runs at end of SCOPE, not end of function: defer inside a for-loop body runs EVERY iteration. Write the classic leak-shaped loop (acquire per iteration) with per-iteration defer and show it's correct by construction.",
  "<code>errdefer</code> runs only if the scope exits with an error — the cleanup-on-failure idiom C expresses with goto-chains (Beej ch.31). Write a function that allocates A, then B, then C, each with errdefer free; force failure at C and show A and B freed (GPA leak check confirms).",
 ],
 "exercises": [
  "A <code>withFile(path, fn (...) !T)</code>-style helper: open file, defer close, run a callback, propagate errors — errdefer guarantees no leak on the error path. Compare against your C three-resource cleanup function; count the lines.",
  "Mutex-shaped exercise: <code>var lock = false; defer lock = false;</code> around a critical section (toy, single-threaded) — the RAII shape that real Zig code uses everywhere (<code>defer mutex.unlock()</code>).",
 ],
 "project": None,
},
"unreachable": {
 "title": "unreachable",
 "drills": [
  "Meaning: 'I have proven this cannot happen' — in safe modes it's a runtime panic if you're wrong; in ReleaseFast it's literally nothing (undefined behavior if wrong). Same trust ladder as C's assert-vs-UB, but explicit.",
  "Legitimate use: after an exhaustive switch on an enum, the <code>else</code> prong may be <code>else =&gt; unreachable</code> IF the enum is closed. The compiler will help — try it on an exhaustive switch and notice you don't even need the else (the switch IS exhaustive). Find one real spot: parsing with <code>@enumFromInt</code> after a bounds check.",
 ],
 "exercises": [
  "Write the wrong-unreachable program: switch on an int with a gap, <code>else =&gt; unreachable</code>, feed the gap value, read the Debug panic. Then build ReleaseFast and observe silence/chaos — write one sentence on why <code>unreachable</code> is a proof obligation, not a comment.",
 ],
 "project": None,
},
"noreturn": {
 "title": "noreturn",
 "drills": [
  "<code>noreturn</code> is a type: functions that never come back — <code>std.process.exit</code>, <code>@panic</code>, <code>unreachable</code> branches. Declaring your own <code>fn die(msg: []const u8) noreturn</code> makes 'exit with message' a first-class call.",
  "Why it matters for the type system: after <code>if (bad) die(...)</code>, the compiler KNOWS execution continues only in the good case — no 'return -1' ceremony needed. Show a function whose post-die code type-checks only because die is noreturn.",
 ],
 "exercises": [
  "Write <code>usageAndExit(prog: []const u8) noreturn</code> printing usage to stderr and exiting 2 — then use it in a flag parser. This is your C <code>die()</code> from Beej ch.28, three lines in Zig.",
 ],
 "project": None,
},
"Functions": {
 "title": "Functions",
 "drills": [
  "Parameters are immutable (const) inside the function: try to assign to a param and read the error. If you need to mutate a copy: <code>var x = x;</code> shadow-copy — legal, idiomatic.",
  "Pass-by-value with copy elision: a struct passed by value is copied (same as C), but Result-Location Semantics (own section, skim it) means the copy is often elided — don't rely on either; design so it doesn't matter.",
  "Anytype parameters are generics: <code>fn max2(a: anytype, b: @TypeOf(a)) @TypeOf(a)</code> — comptime instantiates per type. Full generics at the comptime section; notice the pattern now.",
  "Function pointers: <code>*const fn (i32, i32) i32</code> — the C dispatch table works, though switch-on-enum is usually preferred in Zig. Port your C calculator dispatch table if you want the comparison; note which style you'd choose and why.",
 ],
 "exercises": [
  "Fibonacci three ways in one file: naive recursive, iterative, memoized-by-array — <code>std.testing</code>-timed with <code>std.time.Timer</code> in a test that only asserts correctness (the timing numbers print for you). Same exercise as every language, but now note what Zig made easier/harder vs your C version.",
  "A function returning a tuple <code>.{ min, max }</code> — destructure at the call site: <code>const lo, hi = minmax(data);</code> (0.17 supports tuple destructuring as shown in the reference; if not, <code>const r = minmax(data); r[0], r[1]</code>). Compare with your C out-param minmax — one line now.",
 ],
 "project": None,
},
"Errors": {
 "title": "Errors",
 "drills": [
  "Error sets: <code>const ParseError = error{Empty, InvalidDigit, Overflow};</code> — small, named, composable; inferred error sets (<code>!u64</code>) grow to what you actually return. Contrast with C's one <code>errno</code> for everything — this is the biggest day-to-day difference from C.",
  "The four moves: <code>try</code> (propagate), <code>catch</code> (handle), <code>if (expr) |v| {} else |err| {}</code> (branch), <code>errdefer</code> (cleanup). Write a four-function call chain where each layer uses a different one, all tested.",
  "<code>try</code> is 'return the error or unwrap the value' — two lines of C collapse into four letters. Show the expansion mentally: every <code>try</code> is an implicit early return.",
  "Error unions in types: <code>fn parse(s: []const u8) ParseError!u64</code>. The set is part of the signature — callers can see exactly what can go wrong. List the full error set of <code>std.Io.Dir.cwd().openFile</code> (jump to its definition in the std source) — reading std signatures is the skill.",
 ],
 "exercises": [
  "Port the C <code>parse_int</code> discipline properly: <code>fn parseU64(s: []const u8) ParseError!u64</code> — empty check, per-digit validation with position in the error message (<code>InvalidDigitAt</code> carrying the index? error sets can't carry data — return a struct or use the message at the call site; design it), overflow via <code>std.math.mul</code>/<code>add</code> which return error unions (no silent wrap). Tests: junk, empty, leading/trailing spaces (your policy), maxInt, maxInt+1 as string.",
  "The three-resource cleanup, fully: allocate A (errdefer free A), open B (errdefer close B), allocate C (errdefer free C), then force each failure point in tests and use <code>std.testing.allocator</code> (it fails the test on leaks) to prove cleanup. Your C ch.31 goto-chain, four lines of Zig, compiler-checked.",
  "Error-aggregation design exercise: a <code>loadConfig(path) ConfigError!Config</code> where <code>ConfigError = FileError || ParseError || OutOfMemory</code> (set merging with <code>||</code>) — enumerate what std returns from each operation and build the union deliberately. This is API design with errors as types.",
 ],
 "project": None,
 "note": "In C you learned to check every return; in Zig the compiler checks that you *handled* every error path. The habit transfers; the discipline becomes structural.",
},
"Optionals": {
 "title": "Optionals",
 "drills": [
  "<code>?T</code>, <code>null</code>, unwrap-or (<code>orelse</code>), capture (<code>if (o) |v|</code>), and the combinators: <code>o.?</code> (panic-if-null — the assert of optionals), <code>try</code> on <code>?T</code> isn't a thing (that's errors) — but <code>if (try maybeErr()) |v|</code> composes both layers. Write each form once; they're the vocabulary of everyday Zig.",
  "Optional pointers <code>?*T</code> vs optional slices <code>?[]T</code> — null means 'absent'; the length lives in the slice, the nullability in the optional. Two orthogonal questions (present? how long?), two type features. C forced both into pointer-is-NULL conventions.",
 ],
 "exercises": [
  "<code>fn firstIndexOf(s: []const u8, ch: u8) ?usize</code> — return null when absent; callers use <code>orelse</code> with a default and <code>if-capture</code> with different messages. Tests: found-first, found-last, absent, empty.",
  "Parse-then-default chains: <code>const n = parseU64(line) catch null orelse default</code> — wait, that's error-to-optional conversion (<code>catch null</code>). Write it deliberately and explain in a comment when converting errors to optionals is honest (caller truly doesn't care why) vs lazy (swallowing diagnostics).",
 ],
 "project": None,
},
"Casting": {
 "title": "Casting",
 "drills": [
  "The family, by purpose: <code>@as</code> (coerce, provably safe), <code>@intCast</code> (narrowing, runtime-checked in safe modes), <code>@intFromFloat</code>/<code>@floatFromInt</code> (cross-domain), <code>@enumFromInt</code>/<code>@intFromEnum</code>, <code>@ptrCast</code>/<code>@alignCast</code>/<code>@intFromPtr</code>/<code>@ptrFromInt</code> (pointers — the dangerous corner), <code>@truncate</code>/<code>@bitCast</code> (raw bit surgery).",
  "@bitCast is your C memcpy-into-different-type: <code>const bits: u32 = @bitCast(@as(f32, 1.5));</code> then inspect with the {x} formatter — the endianness/float-representation exercise from C ch.14, three lines.",
  "Coercion rules: safe widening happens implicitly (<code>u8 → u32</code>), narrowing never does — you must say <code>@intCast</code> and accept the check. This is C's implicit-conversion bug class, closed by default.",
 ],
 "exercises": [
  "Endianness detector, Zig edition: <code>@bitCast</code> a u32 0x01020304 to [4]u8, inspect bytes, print 'little' or 'big' with a comptime-known answer test (your machine's actual endianness — assert the test passes on this machine).",
  "Port the C ch.24 'pack two u16 into u32' with explicit shifts (<code>@as(u32, hi) &lt;&lt; 16 | lo</code>) and a @bitCast alternative via an extern struct — write the one-paragraph note on which is clearer (ADR habit).",
 ],
 "project": None,
},
"Zero-Bit-Types": {
 "title": "Zero-Bit Types",
 "drills": [
  "Types with <code>@sizeOf == 0</code>: <code>void</code>, <code>u0</code>, <code>i0</code>, empty enums/structs. They cost nothing and carry compile-time information — e.g. <code>void</code> as the 'no payload' union field (met at union).",
 ],
 "exercises": [
  "Print <code>@sizeOf(void)</code>, <code>@sizeOf(u0)</code>, <code>@sizeOf(struct {})</code> — all zero. Explain in two sentences why 'a type with one possible value' needs no bits.",
  "The compile-time dispatch demo: <code>fn logValue(x: anytype) void</code> that uses <code>if (@TypeOf(x) == void)</code> at comptime to log 'nothing' — a comptime branch that eliminates the runtime case entirely. Confirm elimination by noting the binary/string table (or just trust <code>comptime</code> and write why).",
  "Where void appears in real APIs: find three functions in std that take or return <code>void</code>-typed values (union payloads, callback signatures) — list them in a comment with the one-line reason each.",
 ],
 "project": None,
 "optional": True,
},
"Result-Location-Semantics": {
 "title": "Result Location Semantics",
 "drills": [
  "Skim: where return values are materialized, how elision works, why <code>return expr;</code> at the end is discouraged (the block's value IS the result). Practical takeaways only: avoid pointer-out-params 'for performance' — return values directly; avoid <code>var result: T = undefined; ... return result;</code> (your C-shaped habit) — produce the value in the expression.",
 ],
 "exercises": [
  "Audit one of your Zig projects for C-shaped result handling (undefined-then-mutate, out-params) and refactor to expression-style returns. Note any place the refactor genuinely hurt readability — keep that one and document why (ADR).",
  "The copy-elision experiment: write a function returning a large struct; print the address of a field inside the function and after return — same address? (Result-location semantics: often yes, no copy.) Now force a copy with <code>const c = r;</code> and compare. Write the takeaway for when 'returns are free' is safe to assume (design-level answer: almost always in Zig).",
  "Study the reference's examples (packed structs, array initialization) until you can predict the three RLS cases it lists — then write your own test for each, asserting on <code>@intFromPtr</code> equality of addresses.",
 ],
 "project": None,
 "optional": True,
},
"comptime": {
 "title": "comptime",
 "drills": [
  "comptime parameters: <code>fn Matrix(comptime n: usize) type { return struct { data: [n][n]i32, ... }; }</code> — a FUNCTION THAT RETURNS A TYPE. This is generics, reflection, and codegen in one mechanism; there is no separate template language. Work the Matrix example from the reference until the <code>type</code> return stops feeling strange.",
  "comptime blocks: <code>comptime { ... }</code> forces compile-time evaluation; <code>comptime var</code> persists within the block. Classic demo: comptime-built lookup table (<code>var table: [256]u8 = undefined; for (&amp;table, 0..) |*e, i| e.* = i * 2;</code> inside comptime) — zero runtime init cost. Compare with C's static tables.",
  "<code>@compileError</code>/<code>@compileLog</code>: errors at compile time with YOUR message. Build a <code>fn OnlyUnsigned(comptime T: type) type</code> guard that <code>@compileError</code>s for signed ints — the 'static_assert with a sentence' C never had.",
  "Type functions + anytype: <code>fn printAny(x: anytype) void</code> instantiated per call type. Note instantiation is per-type (code size) — same tradeoffs as C++ templates.",
 ],
 "exercises": [
  "comptime factorial + a <code>comptime { assert fact(10) == 3628800 }</code>-style check (via <code>std.testing.expect</code> in a normal test, but force the comptime evaluation with <code>comptime</code> on the const). Understand which computations moved to compile time.",
  "Generic <code>fn sortAsc(comptime T: type, items: []T) void</code> insertion sort + a test each for u8, i32, f64 (comptime-instantiated three times — verify with <code>zig test --verbose</code> if curious). Then compare against <code>std.mem.sort</code> — note std exists, you built the learning version.",
  "A compile-time FSM table: states and events as enums, transitions as a comptime-built 2D array, <code>@compileError</code> if any (state,event) pair is unhandled in the table builder. This is your C ch.22 state machine, promoted to compile-time verification — the CHIP-8 dispatch table wants exactly this.",
 ],
 "project": {
  "name": "vec — comptime generic vector, then meet std.ArrayList",
  "time": "2–3 sessions",
  "roadmap": "Zig twin of the C guide's dynarray (Beej ch.12/17 thread). The roadmap's 'read other people's code' habit is built into the done-criteria.",
  "teaches": "type functions, comptime generics, allocators as parameters, slices vs many-item pointers internally, errdefer in library code, reading std source.",
  "mvp": [
   "<code>pub fn Vec(comptime T: type) type { ... }</code> returning a struct with <code>items: []T, cap: usize</code> and an <code>allocator: std.mem.Allocator</code> field — the allocator is INJECTED (contrast: C malloc is global).",
   "Methods: <code>init(allocator)</code>, <code>deinit</code> (frees; test with <code>std.testing.allocator</code> proving no leaks), <code>append(item) !void</code> (grow ×2 with <code>errdefer</code>-safe realloc), <code>pop() ?T</code>, <code>get(i) T</code> with bounds-checked <code>assert</code>... or return <code>?T</code> — decide, document (ADR).",
   "No sentinel handling, no exotic allocators: just slices + allocator discipline.",
   "A test suite mirroring the C dynarray tests: 10k appends, interleaved push/pop, out-of-range access behavior, empty-vector pop.",
  ],
  "extensions": [
    "<code>insert(index, item) !void</code> / <code>remove(index) ?T</code> with <code>std.mem.copyForwards</code> shifts.",
    "<code>toOwnedSlice() ![]T</code> — hand the buffer to the caller (ownership transfer; document who frees).",
    "Iterate: <code>fn iterator(self: *Vec(T)) Iterator(T)</code> — an actual iterator struct with <code>next() ?T</code>.",
  ],
  "done": [
   "<code>std.testing.allocator</code> leak-check passes on every test.",
   "THEN the real exercise: rewrite the same driver against <code>std.ArrayList(T)</code> (read its source: <code>lib/std/array_list.zig</code>) and write the comparison: what did std do differently ( unmanaged vs managed style, growth policy, API surface) and why? Half a page, README 'Lessons' section.",
   "README: the API, one paragraph on comptime generics ('a function that returns a type'), your std.ArrayList comparison.",
  ],
 },
 "unlocked": [
  {"title": "sort + json-parser (Zig ports)", "url": "https://codingchallenges.fyi/challenges/challenge-sort",
   "time": "1 week / 1–2 weeks", "roadmap": "ports of the C guide's ch.23 cards — same specs, now with tests",
   "spec": [
    "<strong>sort</strong>: the same -r/-n/-u spec as your C version, driven by <code>std.mem.sort</code> with your comparators; lines as <code>[]const u8</code> slices; the allocator question (who owns the line buffers?) answered in your README.",
    "<strong>json-parser</strong>: the tagged-union Json type from this section's exercises becomes the real parser — recursive descent, errors with line/col, full test corpus from the challenge. Zig's error unions make the 'valid vs invalid file' dichotomy literal.",
   ],
   "ext": [
    "Run the challenge's test scripts against your Zig binaries — spec is language-neutral.",
   ]},
 ],
},
}
