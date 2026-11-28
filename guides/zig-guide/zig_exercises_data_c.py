# Zig 0.17.1 reference companion — sections Builtin-Functions through Style-Guide.
# Skipped sections (Vectors, Assembly, Atomics, Async-Functions, WebAssembly,
# Source-Encoding, Keyword-Reference, Appendix) get explicit skip notes where useful.

DATA = {
"Builtin-Functions": {
 "title": "Builtin Functions",
 "drills": [
  "The everyday eight: <code>@import @TypeOf @sizeOf @alignOf @intCast @as @bitCast @tagName</code> — you've met all of them; this section is their home. Skim the full list once so you know what exists (@embedFile, @src, @call, @field, @select, @shuffle…), then return to it when a problem whispers 'there must be a builtin for this'.",
  "<code>@src()</code> returns the current source location (file, line, fn) — build a one-line <code>logLoc()</code> that prints it; this is your C <code>__FILE__ __LINE__</code> macro, as data.",
  "<code>@field(struct_value, &quot;name&quot;)</code> accesses a field by comptime-known name — the seed of reflection. Pair with <code>@typeInfo</code> (returns a tagged union describing ANY type at comptime) to print a struct's fields: this is real metaprogramming; the C guide had nothing like it.",
  "<code>@embedFile(&quot;path&quot;)</code> bakes a file's contents into the binary at comptime — demo: embed a text file and print its length; note when that's legitimate (fixed data, shaders, ROMs — your CHIP-8 ROM for tests!) vs bloat.",
 ],
 "exercises": [
  "The struct-layout audit, Zig edition: for three of your structs print <code>@sizeOf</code>, <code>@alignOf</code>, and <code>@offsetOf(Struct, &quot;field&quot;)</code> per field (your C ch.41 exercise, but one loop with <code>@typeInfo</code> can automate it — try the manual version first, then the automated one, compare outputs).",
  "Write <code>fn requireUnsigned(comptime T: type) void</code> using <code>@typeInfo(T)</code> that <code>@compileError</code>s for signed/float types with a message naming the offender. Test: it compiles for u32, fails for i32 — paste the compile error into a comment (the error WILL name your call site).",
 ],
 "project": None,
},
"Optimization-Mode": {
 "title": "Optimize Mode",
 "drills": [
  "The four modes: Debug, ReleaseSafe, ReleaseFast, ReleaseSmall — safety checks on in the first two, off in the last two. You demonstrated the integer-overflow difference at Integers; now do it deliberately as a table: same program, four builds, record panic-or-silent for (a) overflow, (b) OOB slice index, (c) unreachable. This table is your mental model for 'what do the modes buy me'.",
  "Build flags: <code>zig build-exe -O ReleaseSafe x.zig</code> or through build.zig: <code>zig build -Doptimize=ReleaseSafe</code> (standardOptimizeOption wires the flag; your build.zig already exposes it).",
 ],
 "exercises": [
  "Benchmark your comptime-section sort across all four modes on a 100k-element array (<code>std.time.Timer</code>): record the four numbers in your README. The Debug-vs-ReleaseFast gap is the honest cost of safety — write one sentence on when you'd ship each mode (roadmap: 'profile before optimizing' starts here).",
 ],
 "project": None,
},
"Single-Threaded-Builds": {
 "title": "Single-Threaded Builds",
 "drills": [
  "<code>-fsingle-threaded</code>: promises one thread ⇒ no atomics/sync overhead, smaller/faster. The build graph exposes it per-target. Know it exists; reach for it for CLI tools and embedded targets.",
 ],
 "exercises": [
  "Build your word counter with and without the flag; compare binary sizes (<code>ls -l</code>). One sentence in your README on whether it matters for that tool (probably not — that's the finding).",
  "Read how the flag reaches the code: <code>@import(&quot;builtin&quot;).single_threaded</code> — write a comptime branch that picks a non-atomic counter when single-threaded and an atomic one otherwise. This 'compile-time policy switch' pattern is the section's real content.",
 ],
 "project": None,
 "optional": True,
},
"Illegal-Behavior": {
 "title": "Illegal Behavior",
 "drills": [
  "Read the list — it's the C undefined-behavior list, but with a different contract: illegal behavior is *detectable* in safe modes (panic with a message) and YOUR responsibility in unsafe modes. The categories map to C: OOB access, overflow, bad casts, use-after-free (via allocator detection), misaligned access.",
  "The safety-mode matrix you built at Optimization-Mode IS this section's practical content. Keep the table; add the Debug panic messages it produces (each names the illegal behavior — collect them like C crash messages, because you'll recognize them in the wild).",
 ],
 "exercises": [
  "Trigger three detectable illegal behaviors in test programs (integer overflow, slice OOB, unreachable reached) and archive the three panic messages with one-line explanations. In ReleaseFast, rerun one and observe — write the one-sentence warning you'd give a teammate (roadmap: 'write the ADR' applies to safety policy too).",
 ],
 "project": None,
},
"Memory": {
 "title": "Memory",
 "drills": [
  "Allocators are values: <code>std.mem.Allocator</code> is an interface (vtable + context), passed explicitly. The family: <code>std.heap.page_allocator</code> (raw pages, never frees), <code>std.heap.DebugAllocator(.{})</code> (your C malloc-with-leak-detection — in Debug it reports leaks at deinit), <code>std.heap.ArenaAllocator</code> (bump allocator, free everything at once), <code>std.testing.allocator</code> (fails tests on leaks). Match allocator to shape: arena for 'alloc a lot, free at end', GPA for long-running programs with individual frees.",
  "<code>defer _ = gpa.deinit();</code> and check the result: DebugAllocator returns <code>.ok</code>/<code>.leak</code> — a leak IS a runtime-checkable value. Contrast with C: valgrind was external; here it's a field of the allocator.",
  "Ownership convention: the ALLOCATOR travels with the API, and the docs say who frees (<code>alloc</code> in a function name = caller frees; <code>arena</code> param = arena outlives it). Read five std function signatures and identify the ownership contract of each — reading signatures is the Zig equivalent of reading C header comments.",
 ],
 "exercises": [
  "Arena demo: parse N lines from a string, allocate per-line slices AND per-word slices from one arena, print statistics — then ONE <code>arena.deinit()</code>. Count how many individual frees you wrote (zero) and note when that pattern is wrong (long-lived incremental state).",
  "Leak hunt: write a function that allocates and 'forgets' one allocation (simulate a real bug); use DebugAllocator to catch it in a test; fix it; show <code>.ok</code>. This is your C ASan/valgrind workflow, in-process.",
  "Read <code>std.ArrayList</code>'s source and answer: which allocator operations does append() perform, and what happens to the old buffer on grow? (Ownership answer belongs in your vec project's README — if you did that project, revisit it now.)",
 ],
 "project": None,
},
"Compile-Variables": {
 "title": "Compile Variables",
 "drills": [
  "<code>@import(&quot;builtin&quot;)</code>: <code>builtin.os.tag</code>, <code>builtin.cpu.arch</code>, <code>builtin.mode</code>, <code>builtin.zig_version</code> — comptime-known facts about the build. Print all four; note they're usable in <code>comptime if</code> for target-conditional code (the C <code>#ifdef</code> family, but type-checked per branch that applies).",
 ],
 "exercises": [
  "Cross-compile hello.zig for a foreign target: <code>zig build-exe -target x86_64-windows hello.zig</code> — note the .exe appears with zero toolchain setup (your C cross-compile experience required a whole sysroot; here compare in one sentence).",
  "Write <code>comptime if (builtin.os.tag == .windows)</code> branch that prints the OS at runtime via <code>@tagName(builtin.os.tag)</code> — build for two targets (<code>-target native</code> and a linux musl variant), run the native one, and note the dead branch vanished from each binary (the C <code>#ifdef</code> done with types).",
  "The build-options pattern: expose a <code>version</code> string from build.zig via <code>b.addOptions()</code> + <code>@import(&quot;build_options&quot;)</code>; print it from the program. This is how version strings get into real projects — wire it into your hexview-zig README's 'version' line.",
 ],
 "project": None,
 "optional": True,
},
"Compilation-Model": {
 "title": "Compilation Model",
 "drills": [
  "Lazy analysis: only what's reached from main/root is analyzed — dead code isn't even semantically checked (put a type error in an unreferenced function; watch it compile). Consequence: generic code is only checked when instantiated (your vec tests instantiate Vec(u8), Vec(i32)… — each is separately checked).",
  "Zig is a 'single compilation' model: no headers, no separate compilation of Zig units, no link step surprises — <code>@import</code> is textual inclusion with caching. Your C multifile chapter's Makefile/dependency work has no Zig analog; say goodbye in a comment somewhere.",
  "The cache: <code>zig build</code> caches aggressively (check <code>.zig-cache</code>); incremental builds are the default, and correctness comes from content hashing, not timestamps. Build your project twice; the second should be near-instant — that's the model working.",
 ],
 "exercises": [
  "Disassemble one of your binaries (<code>objdump -d</code> or <code>zig build-exe -femit-asm</code>) and find the function you wrote — confirm there's no hidden runtime (compare with a C binary's CRT startup). One paragraph: what 'no hidden control flow' means concretely (roadmap §3 Zig rationale).",
 ],
 "project": None,
},
"Zig-Build-System": {
 "title": "Zig Build System",
 "drills": [
  "Anatomy of build.zig (from <code>zig init</code>): <code>build(b: *std.Build)</code> declares a graph — target/optimize options, modules (<code>b.createModule(.{ .root_source_file = b.path(&quot;src/main.zig&quot;), .target, .optimize })</code>), executable (<code>b.addExecutable(.{ .name, .root_module })</code>), install (<code>b.installArtifact</code>), run steps (<code>b.addRunArtifact</code>), test steps (<code>b.addTest(.{ .root_module = ... })</code> + <code>b.step(&quot;test&quot;, ...)</code>). Nothing builds until a step is demanded; <code>zig build --help</code> lists your declared steps — run it and read your own menu.",
  "Steps compose: a run step depends on the exe artifact; a test step on the test artifact. Draw the graph for a two-file project (lib + main + tests) on paper, then implement it.",
  "Options and flags: <code>b.standardTargetOptions</code>/<code>standardOptimizeOption</code> give you <code>-Dtarget</code>/<code>-Doptimize</code> for free; <code>b.option(bool, &quot;feature&quot;, ...)</code> adds custom flags (compile them in via <code>b.addOptions()</code> + <code>@import(&quot;build_options&quot;)</code> when needed).",
 ],
 "exercises": [
  "Give your conv project a real build.zig: exe with <code>-Doptimize</code>, a <code>run</code> step (<code>zig build run -- args</code>), and a <code>test</code> step wired to your test file (<code>zig build test</code>). Delete the standalone <code>zig run</code> instructions from your README in favor of the build commands — the C Makefile's job, now declarative.",
  "Multi-artifact build: one module with shared logic, TWO executables (CLI + a test-only driver?), or an exe + a test step per file. Prove <code>zig build test</code> runs everything and <code>zig build install</code> puts binaries in <code>zig-out/bin/</code>.",
 ],
 "project": None,
},
"C": {
 "title": "C",
 "drills": [
  "Linking C into Zig: declare <code>extern fn add(a: c_int, b: c_int) c_int;</code>, compile the C file via <code>exe.root_module.addCSourceFile(.{ .file = b.path(&quot;add.c&quot;), .flags = &amp;.{} })</code> and <code>.link_libc = true</code> in the createModule options. Build, call, test. (Verified pattern — the pieces are exactly these.)",
  "Calling convention and types: C types are spelled <code>c_int c_char c_void</code>… (<code>c_void</code> ↔ <code>anyopaque</code>); <code>callconv(.c)</code> on extern callbacks. The ABI boundary is explicit — no name mangling surprises because Zig doesn't mangle.",
  "Going the other way — Zig code called FROM C (<code>export fn</code>, <code>callconv(.c)</code>): write a tiny exported function, call it from a C main via the generated header (<code>-femit-h</code>). This is the 'incremental C interop' the roadmap praises: migrate a C project file-by-file.",
 ],
 "exercises": [
  "Interop exercise: take one self-contained .c/.h pair from your C projects (a parser utility, the checksum from ch.24), compile it into a Zig build, and drive it from a Zig test — compare results against your C test binary. Write the one-paragraph ADR: what was easy, what type friction appeared (strings! <code>[:0]const u8</code> vs <code>char *</code>).",
  "Header translation preview: <code>@cImport</code> was <strong>removed in 0.17</strong>; whole C headers are now translated by the build system — <code>const tc = b.addTranslateC(.{ .root_source_file = b.path(&quot;src/thing.h&quot;), .target = target, .optimize = optimize });</code> then <code>mod.addImport(&quot;c&quot;, tc.createModule());</code> and <code>const c = @import(&quot;c&quot;);</code> in Zig (see the book's chapter 17). Prefer explicit extern for small surfaces — the extern pattern above is the important one.",
 ],
 "project": {
  "name": "hexview-zig ⭐ — the port project",
  "time": "2–4 weeks (roadmap: 2–4 weeks for the hexview/CHIP-8 port)",
  "roadmap": "Roadmap #15, Stage 4.5 — the official Zig entry point: 'fight the language, not the problem; line-by-line against your C version'.",
  "teaches": "Everything at once: slices, errors, defer, allocators, args, std.Io files, build.zig, tests — against a problem you've already solved in C.",
  "mvp": [
   "Read the filename from <code>init.minimal.args.iterate()</code>; open with <code>std.Io.Dir.cwd().openFile(init.io, path, .{})</code>, <code>defer file.close(init.io)</code>.",
   "Read in 16-byte chunks (fixed <code>var chunk: [16]u8 = undefined;</code>, <code>readStreaming(init.io, &amp;chunk)</code> loop), maintaining a u64 offset — the C chunked loop, same shape.",
   "Print offset (8-wide hex), hex bytes (2-wide, space-separated), ASCII gutter (printable 32..126 else '.') — formatting via a buffered writer (<code>std.Io.Writer.Allocating</code> or a stack buffer + <code>file.writer(init.io, &amp;buf)</code>).",
   "Errors: missing file → message + exit 1 via a <code>usageAndExit</code>-style noreturn helper; partial final row handled; empty file prints nothing, exits 0.",
   "Tests: the row-formatting function is PURE (<code>fn formatRow(offset: u64, bytes: []const u8, buf: []u8) []const u8</code>) — golden tests against captured xxd output rows. The C version couldn't test its formatter without subprocess tricks; this is the Zig testing payoff.",
  ],
  "extensions": [
    "The full flag set from your C hexview v2: <code>-c</code>/-s/-l parsing by hand over args (no getopt in std — write the tiny parser, test it).",
    "Compare performance: time Zig vs your C binary on a 1 GB file; write the paragraph (allocator choices? writer buffering? the Io interface?) — roadmap's profile-before-optimize.",
    "Stdin mode when no file given (<code>std.Io.File.stdin()</code>) — same reader interface, note how the uniform Io design pays off.",
  ],
  "done": [
   "Byte-identical output to <code>xxd</code> AND to your C hexview on: text, empty, non-multiple-of-16, and binary files (automate: shell script running all four diffs — your first Zig test harness).",
   "<code>zig build</code> produces the binary; <code>zig build test</code> runs the formatter tests; <code>zig build -Doptimize=ReleaseSafe</code> works.",
   "README: the port diary — what translated directly, what you redesigned (error handling, tests, slices), the estimate-vs-actual line. This document is Stage-4.5's real deliverable.",
  ],
 },
 "unlocked": [
  {"title": "brainfuck (Zig port)", "url": "https://codingchallenges.fyi/challenges/challenge-brainfuck",
   "time": "one evening", "roadmap": "port of C roadmap #9 — same spec",
   "spec": [
    "All 8 commands; 30,000-cell tape as a fixed array (no allocator needed — cells: [30000]u8); precomputed bracket-jump table built at startup (one scan; std.AutoHashMap(usize,usize) or a comptime-sized array).",
    "Errors: mismatched brackets → error union with position (now the error can carry data via a struct return — design it).",
    "I/O via stdin/stdout reader/writer; ',': define + document EOF behavior.",
    "Must run hello-world and ,[.,]; tests cover the jump table builder.",
   ],
   "ext": [
    "Grow tape via allocator when pointer exceeds (your dynarray pattern, one line with ArrayList).",
    "Instruction-fusing peephole (runs of +++/&gt;&gt;&gt; merge).",
   ]},
  {"title": "CHIP-8 (the other official port)", "url": "https://codingchallenges.fyi/challenges/challenge-chip8",
   "time": "2–4 weeks", "roadmap": "roadmap #15 alternative — only after the C CHIP-8 (#11) exists",
   "spec": [
    "Prerequisite: your C CHIP-8 emulator is finished and passes test ROMs — the roadmap is explicit: port finished projects, fight one battle at a time.",
    "Same spec as the C build: 35 opcodes, 4KB RAM, timers, keypad, 64×32 display; the C memory array becomes a Zig fixed array; the fetch-decode-dispatch becomes a switch on the opcode family (exhaustive — the compiler lists opcodes you forgot).",
    "zig test is your new superpower: opcode unit tests (load program bytes, step CPU, assert registers/PC) — retrofit the test-ROM habit into fast unit tests.",
    "Display: keep the C choice (raylib via C interop — you now know how) or SDL2; document the choice.",
   ],
   "ext": [
    "@embedFile a tiny ROM into the test binary for hermetic CPU tests.",
   ]},
 ],
},
"WebAssembly": {
 "title": "WebAssembly",
 "drills": [
  "Know the workflow exists: <code>zig build-exe -target wasm32-wasi</code> produces a .wasm — your Zig runs in browsers/Node with no JS toolchain. Try it once on hello world and run with <code>wasmtime</code> if installed; otherwise note the command and move on.",
 ],
 "exercises": [],
 "project": None,
 "optional": True,
 "note": "Optional detour — relevant when a project wants browser deployment. The playground's Zig projects already build via <code>zig build</code>; wasm is just another -Dtarget.",
},
"Targets": {
 "title": "Targets",
 "drills": [
  "The target triple model: <code>arch-os-abi</code> (<code>x86_64-linux-gnu</code>, <code>aarch64-macos-none</code>…). You used <code>-Dtarget</code> at Compile-Variables; this section is the full menu including freestanding/bare-metal (the embedded-Pico gap-drawer project cares).",
 ],
 "exercises": [
  "List what <code>zig targets</code> (or <code>zig build-exe --show-builtin-targets</code>-style introspection via <code>builtin.os</code>) tells you about supported platforms; find the Raspberry Pi Pico's target (thumb-freestanding/eabi family) and write one sentence on what the roadmap's embedded project would need.",
  "Triple anatomy drill: for five targets you care about (native, x86_64-windows, aarch64-macos, wasm32-wasi, an embedded one), write the <code>arch-os-abi</code> triple, the ABI choice (gnu vs musl vs none), and what the ABI affects (libc availability, syscall interface — one line each).",
  "Freestanding experiment: <code>zig build-exe -target x86_64-freestanding-none</code> on a program with no I/O — it builds? (No OS calls without more work; that void IS the embedded world, and zkern grows from exactly here.)",
 ],
 "project": None,
 "optional": True,
},
"Style-Guide": {
 "title": "Style Guide",
 "drills": [
  "Run <code>zig fmt</code> on every file you've written so far; diff the results and accept them (the style guide IS the formatter — no debates). Set format-on-save in your editor now; the C guide's 'zero warnings' rule becomes Zig's 'always fmt'd'.",
  "File names snake_case, types CamelCase, functions snake_case, variables snake_case — you've been doing it; this section just makes it official.",
 ],
 "exercises": [
  "One convention audit: pick your largest Zig file, run fmt, and read the diff line by line — anything you disagree with, look up WHY fmt chose it (the style guide rationale, not taste). Write your one-paragraph verdict as the README 'style' note.",
 ],
 "project": None,
},
"Async-Functions": {
 "title": "Async Functions",
 "drills": [
  "Read the section header note in the reference: async regressed in 0.11.0 and is being redesigned as a lower-level primitive powering I/O. In 0.17.1 there is NO <code>async fn</code> to learn — this section is a status report, not a feature.",
  "Corollary for planning: the roadmap's threading projects (thread pool, parallel grep) use OS threads (<code>std.Thread</code>), not async — check the C guide's ch.39/40 drills and std.Thread when those projects come.",
 ],
 "exercises": [],
 "project": None,
 "optional": True,
 "note": "Skip — known regressed feature in this Zig version. Revisit when the tracking issue (stackless coroutines) lands.",
},
}
