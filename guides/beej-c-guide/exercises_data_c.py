# Exercises/projects for Beej chapters 25-41 (advanced / stretch).
# Lighter treatment: drills + a few exercises, most chapters marked optional.

DATA = {
"variadic-functions.html": {
 "num": 25, "title": "Variadic Functions",
 "optional": True,
 "drills": [
  "Write <code>double average(int n, ...)</code> that takes a count then <code>n</code> doubles. Predict what garbage you get if the caller passes ints instead, then actually do it (in a throwaway file) and see. The va_arg type must match exactly what was passed: the rule.",
  "Show that <code>va_arg</code> can't detect the end of the list: call <code>average(5, 1.0, 2.0)</code> (fewer than promised) under ASan and read whatever happens. This is why every real variadic API has a format string or a count.",
 ],
 "exercises": [
  "Write <code>int my_printf(const char *fmt, ...)</code> supporting <code>%d %s %c %%</code> and nothing else: dispatch on the format char with a switch inside the va loop. Compare against real printf on your test cases. (The full version of this idea (arbitrary specifiers) is why chapter 21's manual string code matters.)",
  "Write <code>void logmsg(int level, const char *fmt, ...)</code> with levels DEBUG/INFO/WARN/ERROR filtered by a global threshold set from an env var (<code>LOGLEVEL</code>, ch. 18). Timestamps with <code>time()</code> (ch. 38 preview). Your projects get real logging from here on.",
  "Implement <code>vlogmsg(int level, const char *fmt, va_list ap)</code> and reimplement <code>logmsg</code> as a one-liner wrapper: this va_list pass-through pattern is how real logging layers are built (and why <code>va_start/va_end</code> belong only in the outermost function).",
 ],
 "project": None,
 "note": "Stretch chapter. Return when a real project wants logging. The logmsg exercise is the keeper.",
},
"locale-and-internationalization.html": {
 "num": 26, "title": "Locale and Internationalization",
 "optional": True,
 "drills": [
  "Print <code>setlocale(LC_ALL, &quot;&quot;)</code>'s result, then the decimal-point character from <code>localeconv()</code> before and after <code>setlocale(LC_NUMERIC, &quot;de_DE.UTF-8&quot;)</code> (if that locale exists on your machine: <code>locale -a</code> to check).",
 ],
 "exercises": [
  "Explain (comment) why programs that parse files should <em>pin</em> <code>setlocale(LC_NUMERIC, &quot;C&quot;)</code>: a CSV parser breaking because the user's locale uses commas as decimal separators is a classic production bug.",
  "Use <code>strftime</code> with <code>%x %X</code> under two locales and observe the date/order differences. Note which parts of your hexview/contact-book output would change under a different locale (ideally: none).",
 ],
 "project": None,
 "note": "Skim-and-know-it-exists chapter for now. The one habit to keep: never let locale leak into file formats.",
},
"unicode-wide-characters-and-all-that.html": {
 "num": 27, "title": "Unicode, Wide Characters, and All That",
 "optional": True,
 "drills": [
  "Print the byte sequence of <code>&quot;é&quot;</code> as an array of unsigned char (UTF-8: two bytes 0xC3 0xA9). Then print its <code>strlen</code> vs the number of <em>characters</em>: 2 vs 1. That gap is the whole chapter.",
  "Iterate a UTF-8 string code-point by code-point (decode the leading byte's length, mask the continuation bytes). Print each code point in <code>U+XXXX</code> form. No libraries: 30 lines, and it's the same decoding logic every JSON parser contains.",
 ],
 "exercises": [
  "Write <code>size_t utf8_count(const char *s)</code> (count code points, validate continuation bytes, return <code>SIZE_MAX</code> on malformed input: 0 would be indistinguishable from the empty string) and <code>int utf8_encode(char *out, unsigned cp)</code> (encode one code point, 1–4 bytes). Round-trip test: encode then count, for U+0041, U+00E9, U+4E2D, U+1F600.",
  "Take your word-frequency histogram (ch. 21) and make it UTF-8-aware: treat multibyte sequences as single characters (use the decoder from the drill). Feed it a file with emoji and CJK and compare before/after counts.",
  "Document (README paragraph, roadmap §7 style): exactly where your contact book breaks with non-ASCII names: byte-based fgets limits, char-by-char ctype calls, fixed byte buffers. Deciding 'known limitation, documented' is a legitimate engineering decision; write the ADR.",
 ],
 "project": None,
 "note": "Stretch chapter: the utf8_count/utf8_encode pair is the only must-do, and it's small. Everything else is reference for when i18n actually matters to a project.",
},
"exiting-a-program.html": {
 "num": 28, "title": "Exiting a Program",
 "optional": True,
 "drills": [
  "Register three <code>atexit</code> handlers and print their order of execution. Then exit from the middle of a nested function with <code>exit(3)</code> and show all three still run: that's the point of atexit.",
  "Demonstrate <code>exit</code> vs <code>_Exit</code>: register an atexit handler that prints, call each, observe. Which one skips atexit and why would you ever want that? (Signal handlers, fork children.)",
 ],
 "exercises": [
  "Add atexit-based cleanup to dynarray: a debug build registers a handler that reports any IntVec still allocated at exit (track live allocations in a static counter: now you have a leak detector for your own library).",
  "Write <code>die(const char *fmt, ...)</code> (variadic, ch. 25) that prints to stderr with the program name prefixed and exits 1. Refactor one existing project's error paths to use it. Count the deleted lines.",
 ],
 "project": None,
 "note": "Quick chapter. The die() exercise permanently cleans up every future project's error handling.",
},
"signal-handling.html": {
 "num": 29, "title": "Signal Handling",
 "optional": True,
 "drills": [
  "Install a SIGINT handler that only sets a <code>volatile sig_atomic_t</code> flag. Main loops printing a counter every second; on the flag it prints 'shutting down' and exits cleanly. Verify with Ctrl-C. This flag pattern is <em>the</em> correct signal-handler shape: internalize it.",
  "Show why printf-in-handler is unsafe: handler that calls printf, main that prints in a loop, spam Ctrl-C and watch output interleave/garble. (Or trust the textbook and note it.) The flag pattern from the first drill exists because of this.",
 ],
 "exercises": [
  "Add SIGINT handling to your word-frequency tool: on first Ctrl-C print 'interrupted, partial results:' and dump what it had; second Ctrl-C exits immediately (count the signals in the handler).",
  "Input timeout: POSIX <code>alarm(5)</code> plus a SIGALRM handler that only sets a flag; when the flag is set, the read loop reports 'input timed out'. Install the handler with <code>sigaction</code> and <em>without</em> <code>SA_RESTART</code>, so the blocked <code>fgets</code> returns early (<code>errno == EINTR</code>); with glibc's <code>signal()</code> the read is silently restarted and the timeout never fires. Try both. (This previews every 'should I keep waiting?' problem in network code.)",
 ],
 "project": None,
 "note": "Stretch chapter. Do the volatile-flag drill, keep the rest for when a project actually needs signals (CHIP-8 sound timers, the shell's job control).",
},
"variable-length-arrays-vlas.html": {
 "num": 30, "title": "Variable-Length Arrays (VLAs)",
 "optional": True,
 "drills": [
  "Write <code>void print_matrix(size_t rows, size_t cols, int m[rows][cols])</code> (a 2D VLA parameter) and call it with three different-sized stack matrices from main. This is the one place VLAs genuinely shine.",
  "Show the danger: a VLA of size read from user input (enter 1000000000). Stack overflow, ugly crash, no sanitizer catches it reliably. Write the rule: never size a VLA from untrusted input.",
 ],
 "exercises": [
  "Revisit <code>swap_any</code> (ch. 23) with a VLA temp: <code>unsigned char tmp[size];</code>. Note the elegance and the risk, then pick the fixed-buffer version with a size cap and document why (roadmap ADR: one paragraph).",
  "Matrix multiply with VLA parameters (<code>a[m][n] × b[n][p] → c[m][p]</code>), sizes from argv, validated against a sane cap (say 512). Check the multiply's index arithmetic on paper first: this is ch. 6's exercise at adult scale.",
 ],
 "project": None,
 "note": "Optional chapter. VLA matrix parameters are worth an hour; unbounded VLAs are worth avoiding forever.",
},
"goto.html": {
 "num": 31, "title": "goto",
 "optional": True,
 "drills": [
  "Write the one legitimate goto pattern: a function with three resources (two mallocs + one fopen), where any failure jumps to a cleanup label that frees only what was acquired: a chain of labels <code>cleanup_b</code>, <code>cleanup_a</code>. Compare the line count against nested-if version: the goto wins.",
  "Write the same cleanup with C's other option: nest the bodies, or use a status variable. Keep both files; write a comment on when you'd choose which (team style guides usually ban goto; Linux kernels are full of it: know both dialects).",
 ],
 "exercises": [
  "Find the one spot in your contact book where a retry loop ('invalid input, try again') could use goto-to-retry, and deliberately DON'T. Implement it with a do-while. Note in a comment that you considered it. (Recognizing the <em>temptation</em> is the lesson.)",
  "Read a real goto-heavy function: pick one from the Linux kernel (<code>kernel/sched/core.c</code> or similar) or sqlite source in your reference folder. Map each goto to its target. Most should be forward jumps to cleanup labels; note any backward <code>retry:</code>-style jumps you find and why the author accepted them.",
 ],
 "project": None,
 "note": "45-minute chapter. The cleanup-goto pattern is the only thing to keep; the exercise reading real kernel code doubles as the roadmap's 'read other people's code' habit.",
},
"types-part-v-compound-literals-and-generic-selections.html": {
 "num": 32, "title": "Types Part V: Compound Literals and Generic Selections",
 "optional": True,
 "drills": [
  "Pass a compound literal to a function: <code>print_point(&amp;(struct point){.x=3, .y=4});</code>. Note the temporary's lifetime is the enclosing block. Explain why returning a pointer to it would dangle.",
  "Write a <code>_Generic</code> macro <code>type_name(x)</code> returning <code>&quot;int&quot;</code>/<code>&quot;double&quot;</code>/<code>&quot;long&quot;</code>/<code>&quot;other&quot;</code>. Test on each type. Feel the <code>typeof</code>-lite power, note C11-era clunkiness.",
 ],
 "exercises": [
  "Refactor your INI parser's default-value handling: pass defaults as compound literals instead of named temporaries. Count the removed lines and decide (comment) whether it got clearer or just shorter.",
  "Design exercise only: could <code>_Generic</code> make your <code>swap_any</code> (ch. 23) type-safe with per-type implementations? Sketch the macro; then note (comment) why you'd still prefer the void*-and-size version for a library. Trade-off articulation: roadmap §7 'X given constraints Y and Z'.",
 ],
 "project": None,
 "note": "Optional sugar chapter. Compound literals appear constantly in modern C code; _Generic is niche until you write macros for real.",
},
"arrays-part-ii.html": {
 "num": 33, "title": "Arrays Part II",
 "optional": True,
 "drills": [
  "Const-qualify array parameters three ways: <code>const int *a</code>, <code>int *const a</code>, <code>const int *const a</code>, for each, which errors when the function body tries <code>a[i] = 5</code>? Which errors when it tries <code>a++</code>? (From ch. 16; now in the parameter context where it actually bites.)",
  "Take <code>ARRAY_LEN</code> (ch. 16) and write a version that refuses to compile on a pointer. The check: <code>&amp;(a)</code> has type pointer-to-<code>typeof(&amp;(a)[0])</code> only when <code>a</code> is a pointer, so with C23 <code>typeof</code> and ch. 32's <code>_Generic</code>: <code>(sizeof (a) / sizeof (a)[0] + 0 * sizeof (struct { int dummy; static_assert(!_Generic(&amp;(a), typeof(&amp;(a)[0]) *: 1, default: 0), &quot;not an array&quot;); }))</code> (build with <code>-std=c23</code>). Test it on an array and a pointer. The Linux kernel's <code>__must_be_array</code> does the same with GCC's <code>__builtin_types_compatible_p</code>.",
 ],
 "exercises": [
  "Static-array-parameter exercise: <code>void sum(int a[static 10])</code>: compiler may assume ≥10 elements. Show the optimization hint (read the generated <code>-O2</code> code with <code>objdump -d</code> if curious), then note why you still validate sizes in library code (the caller can lie; the promise isn't checked).",
  "Design a 2D grid ADT over a flat <code>int *cells</code> with <code>cell_at(grid, x, y)</code> doing the <code>cells[y*w + x]</code> arithmetic in ONE function. Reimplement your Game-of-Life (ch. 6 note) on it: the flat-array lesson here is exactly how CHIP-8's 64×32 display is stored (roadmap #11, early tie-in).",
 ],
 "project": None,
 "note": "Optional. The flat-2D-array exercise directly prepares the CHIP-8 framebuffer: worth doing if the emulator is next on your roadmap.",
},
"setjmp-longjmp.html": {
 "num": 34, "title": "Long Jumps with setjmp, longjmp",
 "optional": True,
 "drills": [
  "The canonical demo: <code>setjmp(buf)</code> returns 0 first, then again with the value passed to <code>longjmp</code>. Build the if/switch dispatch around the two returns and trace it by hand. Understand why locals modified between setjmp and longjmp are indeterminate unless <code>volatile</code>.",
 ],
 "exercises": [
  "Implement a tiny 'exception' system for your INI parser: <code>struct parser { jmp_buf on_error; };</code>, parse functions <code>longjmp</code> to the handler with an error code instead of threading error returns through four levels. Write a comment on exactly why this is fine for a parser and dangerous for general control flow (skips destructors… C doesn't have those: skips your <em>cleanup</em>).",
  "Show the cleanup-skip hazard: longjmp out of the middle of the three-resource function from ch. 31's goto drill. What leaks? Fix it by establishing the cleanup before setjmp. This is why real C error frameworks pair setjmp with resource-acquisition discipline.",
 ],
 "project": None,
 "note": "Optional chapter. Do the drill, skim the rest. You'll meet this again in Lua's implementation (Crafting Interpreters' C cousin) and any 'exceptions in C' library.",
},
"incomplete-types.html": {
 "num": 35, "title": "Incomplete Types",
 "optional": True,
 "drills": [
  "Forward-declare <code>struct int_vec;</code> in a header with only function declarations: the type is incomplete there and complete in the <code>.c</code>. Show <code>sizeof(struct int_vec)</code> fails in client code but works inside <code>vec.c</code>. This is your dynarray's final form: true information hiding.",
  "Self-referential struct: <code>struct node { int data; struct node *next; };</code>. Explain why the pointer is legal while an embedded struct node would be infinite-size. Build a 3-node list by hand, print it, free it in a loop.",
 ],
 "exercises": [
  "dynarray v3: the opaque upgrade: move <code>struct int_vec</code> entirely into <code>vec.c</code>, leaving only <code>typedef struct int_vec IntVec;</code> + function declarations in the header. Client code can no longer touch <code>len</code>/<code>cap</code> directly. Try, watch it fail to compile, and appreciate the API boundary. All ch. 17 tests must still pass unchanged.",
  "Write the linked-list version of the same idea: <code>list.h</code> exposes <code>list_new/push_head/pop_head/free</code> over an opaque <code>struct list</code>. Two implementations exercise: (a) with a dummy head node, (b) without. Keep the one you can explain, note the trade-off in the README.",
 ],
 "project": None,
 "note": "Opaque structs are how stdio's FILE* and every good C library work. The dynarray-v3 upgrade is the exercise that makes the pattern permanent.",
},
"complex-numbers.html": {
 "num": 36, "title": "Complex Numbers",
 "optional": True,
 "drills": [
  "With <code>&lt;complex.h&gt;</code>: <code>double _Complex z = 1.0 + 2.0*I;</code>. Print real/imag parts, magnitude (<code>cabs</code>), conjugate. Verify <code>z * conj(z) == cabs(z)²</code> numerically.",
 ],
 "exercises": [
  "Quadratic solver: read <code>a</code>, <code>b</code>, <code>c</code> and compute both roots of ax²+bx+c=0 with <code>csqrt</code> of the discriminant, so negative discriminants need no special case. Output both roots in <code>a+bi</code> form; test x²+1=0 (roots ±i) and the real-root cases.",
  "Mandelbrot escape-time renderer (text!): for each point c in a 60×24 grid of [-2.5,1]×[-1,1], iterate z=z²+c up to 60 times, print '#' if |z|≤2 survived. This is roadmap-interest graphics with zero dependencies, and the z² iteration is complex arithmetic in its purest form.",
 ],
 "project": None,
 "note": "Optional candy chapter: the Mandelbrot text plot is genuinely worth an evening (it's also your first taste of the graphics branch).",
},
"fixed-width-integer-types.html": {
 "num": 37, "title": "Fixed Width Integer Types",
 "optional": True,
 "drills": [
  "Print <code>uint32_t</code>/<code>int64_t</code> etc. with <code>PRId64 PRIu32 PRIx8</code> macros from <code>&lt;inttypes.h&gt;</code>, no casting to <code>long</code>, which lies on Windows. Write the rule: these types exist for formats/protocols; use the macros.",
  "Read a <code>uint32_t</code> from raw bytes little-endian vs big-endian by assembling bytes with shifts: <code>(uint32_t)b0 | (uint32_t)b1 &lt;&lt; 8 | …</code>. Keep the casts: a <code>uint8_t</code> promotes to <code>int</code>, so <code>b3 &lt;&lt; 24</code> overflows a 32-bit <code>int</code> (undefined behavior) whenever <code>b3 &gt;= 0x80</code>. Show both results for bytes <code>01 02 03 04</code> (0x04030201 LE vs 0x01020304 BE). This is every binary-format parser's inner loop.",
 ],
 "exercises": [
  "BMP info tool: parse a real BMP file's headers (BITMAPFILEHEADER + BITMAPINFOHEADER: <code>uint16</code> magic 'BM', <code>uint32</code> file size, pixel dimensions at known offsets). Print a readable summary. Validate magic bytes, reject truncation, and dump the first 54 bytes with… your hexview (ch. 9!). Cross-check tool output against header field values.",
  "A portable binary record writer/reader: <code>struct record { uint32_t id; uint16_t kind; uint8_t flags[4]; }</code> serialized explicitly byte-by-byte in a defined (LE) order with the shift-idioms: proving the format is identical on any machine. Note (comment) why dumping the struct with fwrite is not a format.",
 ],
 "project": None,
 "note": "The BMP tool is the keeper: it closes the loop with hexview and is the exact skill set for CHIP-8 ROM loading and every file-format project after that.",
},
"date-and-time-functionality.html": {
 "num": 38, "title": "Date and Time Functionality",
 "optional": True,
 "drills": [
  "Print now as Unix time (<code>time()</code>), broken-down UTC (<code>gmtime</code>) and local (<code>localtime</code>), then formatted with <code>strftime</code> as ISO-8601 (<code>%Y-%m-%dT%H:%M:%S</code>). Note <code>gmtime</code>/<code>localtime</code> return pointers to static storage: the reentrancy footgun.",
  "Measure your prime sieve (ch. 6) with <code>clock()</code> (CPU time) and with a monotonic wall clock: POSIX <code>clock_gettime(CLOCK_MONOTONIC, &amp;ts)</code>, or C23's <code>timespec_get(&amp;ts, TIME_MONOTONIC)</code> with <code>-std=c23</code> (C11's <code>TIME_UTC</code> works too but can jump when the clock is set); compare wall vs CPU time and explain the difference (I/O wait shows in wall only). This is the roadmap's 'profile before optimizing' in its minimal form.",
 ],
 "exercises": [
  "File age lister: for each argv file, print name + mtime (from POSIX <code>stat()</code> in <code>&lt;sys/stat.h&gt;</code>: not in Beej, see <code>man 2 stat</code>) + age in days, sorted oldest-first (reuse your qsort comparators, ch. 23). Handle unreadable files gracefully.",
  "Stopwatch: <code>sw_start/sw_split/sw_stop</code> over <code>clock_gettime(CLOCK_MONOTONIC, …)</code> (or <code>timespec_get(…, TIME_MONOTONIC)</code> in C23), printing splits as <code>mm:ss.mmm</code>. Then use it: instrument your word-frequency tool and report where the time actually goes: first profiling experience, write the surprise down.",
 ],
 "project": None,
 "note": "Quick practical chapter: the timing-instrumentation habit is the real takeaway (roadmap §8 performance).",
},
"multithreading.html": {
 "num": 39, "title": "Multithreading",
 "optional": True,
 "drills": [
  "Create two threads that each increment a shared counter 1,000,000 times. Run 10 times: results vary: that's the data race. Show the assembly-level reason (load/increment/store is not atomic) by inspection or faith; then fix with a <code>mtx_t</code> around the increment and show stable 2,000,000.",
  "Show the cost: time the locked vs an atomic (<code>&lt;stdatomic.h&gt;</code>, one chapter ahead) vs single-threaded counter for 10M increments. Contended locks are not free. Note the numbers in your README habit.",
 ],
 "exercises": [
  "Parallel word count: one reader thread feeds lines through a bounded queue (fixed array + condition variables: <code>cnd_t</code>) to 2–4 worker threads that count into per-worker tables merged at join. Measure vs single-threaded on a big file. This is the roadmap's 'Threads: parallel grep' gap-drawer project in miniature.",
  "Thread-safe wrapper exercise: make your logmsg (ch. 25) safe for concurrent use. If <code>logmsg</code> writes one message with several calls (timestamp, then level, then message), two threads interleave mid-line: show it. A single <code>fprintf</code> is already locked per <code>FILE</code> by POSIX stdio, so fix it either with a mutex around the whole message or by formatting into one buffer and writing it with one call.",
 ],
 "project": None,
 "note": "Stretch chapter: the counter drill teaches the core lesson (races are real, locks fix them, both cost). The parallel word count is the keeper exercise, directly reusable for parallel grep later.",
},
"chapter-atomics.html": {
 "num": 40, "title": "Atomics",
 "optional": True,
 "drills": [
  "Fix the chapter-39 race with <code>atomic_int counter</code> and <code>atomic_fetch_add(&amp;counter, 1)</code>: stable totals, no mutex. Contrast code size and timing with the locked version.",
  "Show <code>atomic_flag</code> as a minimal spinlock (<code>ATOMIC_FLAG_INIT</code>, test-and-set loop with <code>atomic_flag_clear</code> release). Note when spinning beats blocking (tiny critical sections) and when it catastrophically loses (contended, oversubscribed).",
 ],
 "exercises": [
  "Memory-order exercise: your counter with <code>memory_order_relaxed</code> vs <code>memory_order_seq_cst</code>, for a pure counter the results agree; now write the message-passing demo (flag + payload, one thread publishes, another waits on the flag) where relaxed ordering <em>can</em> show the payload unread (rarely on x86, whose hardware orders most accesses anyway; more readily on ARM; the program is wrong on both). Read the generated code diff if curious; write the one-sentence rule ('default to seq_cst; relax only with a measured reason').",
  "Design note: could your bounded queue (ch. 39) use atomics + acquire/release instead of mutex+condvar? Sketch it, then list what you'd give up (no blocking wait → need spinning or futexes). This is the roadmap §7 'trade-off articulation' exercise in systems form.",
 ],
 "project": None,
 "note": "Stretch chapter: the two drills are the essential understanding; the rest is for when a real project measures contention.",
},
"function-specifiers-alignment-specifiersoperators.html": {
 "num": 41, "title": "Function Specifiers, Alignment Specifiers/Operators",
 "optional": True,
 "drills": [
  "Print <code>_Alignof(int)</code>, <code>_Alignof(double)</code>, <code>_Alignof(struct {char c; double d;})</code>. Then print <code>sizeof</code> of <code>struct {char a; double d; char b;}</code> and of the reordered <code>struct {double d; char a; char b;}</code> (typically 24 vs 16): the padding-reordering trick, measured. (Reordering a two-field <code>{char; double;}</code> saves nothing: trailing padding keeps it at 16. Check that too.)",
  "Use <code>_Static_assert(_Alignof(double) == 8, &quot;expected 8&quot;);</code> to fail a compile on a wrong assumption: the compile-time contract tool, applied to your BMP tool's header struct (ch. 37).",
 ],
 "exercises": [
  "Struct-layout audit: take three structs from your projects, print sizes + member offsets (<code>offsetof</code>), reorder for compactness, measure the savings, and write a two-line rule (ordering: largest-alignment fields first). Check in the improved versions only where it matters (ABI-sensitive or huge arrays): justify with an ADR note.",
  "<code>static_assert</code> guards for your binary format: assert the on-disk struct layout matches the parser's expectations at compile time where possible (sizes/offsets), runtime-check the rest. Document the boundary in a comment, which invariants are compile-time vs runtime, and why.",
 ],
 "project": None,
 "note": "Optional capstone-flavored chapter: small but real. The padding audit doubles as the §7 'retrofit lens' habit applied to your own codebase.",
},
}
