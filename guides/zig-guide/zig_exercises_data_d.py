# Zig 0.17.1 reference companion — full drills for sections that were
# previously reference-only: Vectors (SIMD), Assembly, Atomics.
# Every code idiom compile-verified against zig 0.17.1 (see /tmp checks
# documented in README; asm syntax is the NEW form: outputs (-> T), clobbers
# .{ .reg = true }).

DATA = {
"Vectors": {
 "title": "Vectors",
 "drills": [
  "Declare a vector: <code>const V = @Vector(4, u32);</code> — a fixed-length row of lanes with SIMD type-checking. Build one from a splat: <code>const ones: V = @splat(1);</code> (every lane 1), and one from an array literal: <code>const v: V = .{ 1, 2, 3, 4 };</code>.",
  "Arithmetic is lane-wise and total: <code>v + ones</code>, <code>v * v</code>, <code>-v</code> — no loops. Add two 4-lane vectors and print each lane; confirm lane i of the result depends only on lane i.",
  "Reduce across lanes: <code>@reduce(.Add, v)</code> sums, <code>.Max</code>/<code>.Min</code> pick extremes, <code>.And/.Or/.Xor</code> for bool/int lanes. Compute sum, max, and product of a 4-lane vector with three reductions.",
  "Rearrange lanes: <code>@shuffle(u32, a, b, mask)</code> with a comptime mask vector of indices (negative = from b). Reverse a 4-lane vector with mask <code>@Vector(4, i32){ 3, 2, 1, 0 }</code>; then interleave two vectors' first lanes with <code>.{ 0, ~@as(i32,0), 1, ~@as(i32,1) }</code> and explain the tilde convention in a comment.",
 ],
 "exercises": [
  "Grayscale eight pixels at once: input <code>@Vector(8, u8)</code> RGB… actually take a <code>@Vector(8, u16)</code> of red channel values and compute (r * 299) / 1000 lane-wise for eight pixels in one expression, no loop. Compare against a scalar loop over the same data with <code>expectEqual</code> — this 'SIMD vs scalar equivalence test' is the pattern you'll use for every SIMD optimization from now on.",
  "Branchless clamp, vectorized: given <code>@Vector(4, i32)</code> values and comptime min/max, produce the clamped vector using <code>@min/@max</code> (which are lane-wise on vectors). Then check: does the scalar <code>@min(@max(x, lo), hi)</code> give identical results? Property-test 100 random vectors against the scalar version.",
  "Horizontal argmax: write <code>fn argmax(v: @Vector(8, f32)) usize</code> using a reduce to find the max, then a short lane loop for the first index. Why not reduce to an index directly? (Reduces produce values, not positions — comment the two-step design.)",
  "Count matching bytes: two <code>@Vector(16, u8)</code> buffers; count positions where lanes differ, using an inequality lane-wise (<code>a &lt; b</code> on vectors gives a bool vector; <code>@intFromBool</code> doesn't vectorize directly — instead subtract a <code>(a != b)</code> bool vector widened to u8 lanes and reduce .Add). Implement and verify against <code>std.mem.eql</code>-style scalar counting.",
 ],
 "unlocked": [
  {"title": "SIMD Mandelbrot / N-body (gap-drawer, graphics branch)", "url": "index.html#Vectors",
   "time": "2–3 weeks", "roadmap": "roadmap §12.2 gap drawer + graphics/simulation interests",
   "spec": [
    "Pick one: a Mandelbrot renderer (escape-time per pixel) or an N-body gravity sim — both are per-element independent work, the SIMD sweet spot.",
    "Milestone 1 (scalar): a correct scalar version with unit tests on known pixels/bodies. THIS COMES FIRST — SIMD on a wrong algorithm is just wrong, faster.",
    "Milestone 2 (vectorized): process 4/8 elements per iteration with @Vector; keep the scalar version as the oracle; equivalence tests over the whole domain.",
    "Milestone 3 (measured): benchmark scalar vs SIMD (Debug is misleading — use ReleaseFast for timing, ReleaseSafe for tests); publish the speedup in the README with the why (lanes per op × ops per second).",
    "Output: for Mandelbrot, a PPM/PNG writer or terminal heatmap; for N-body, positions over time (file or terminal).",
   ],
   "ext": [
    "Barnes-Hut quadtree for N-body (the roadmap names it) — the algorithmic upgrade that makes SIMD secondary; compare complexity before/after.",
    "Multithreading on top (std.Thread, one chunk per core) — measure the second axis of speedup.",
   ]},
 ],
 "note": "SIMD is where Zig's 'zero-cost, explicit' philosophy shines: the vector types are ordinary types with ordinary operators, and what you write maps closely to what the CPU does. Start every SIMD task from the scalar oracle + equivalence test — it converts a debugging nightmare into a failing test.",
},
"Assembly": {
 "title": "Assembly",
 "drills": [
  "The 0.17 syntax (verified): outputs look like <code>[ret] \"={rax}\" (-&gt; usize)</code>, inputs like <code>[number] \"{rax}\" (number)</code>, clobbers are a struct: <code>: .{ .rcx = true, .r11 = true }</code>. Write the reference's <code>syscall1</code> (getpid) yourself from memory, compile, and confirm it returns your actual PID (<code>std.process.id()</code> — compare).",
  "<code>volatile</code> means 'has side effects; never delete'. Remove <code>volatile</code> from the syscall and note the compiler is now allowed to drop it if the result is unused — add <code>_ = ...</code> and see. Write the rule: side-effecting asm is volatile; pure asm (a computation) is not.",
  "An asm EXPRESSION returns a value: <code>const x = asm (\"...\" : [out] \"=r\" (-&gt; usize) : [in] \"r\" (y));</code> — the 'r' constraint means 'any general register', '={r}' means output. Write an asm snippet that adds two u64s via the \"add\" instruction (move in, add, move out) and test it against <code>a + b</code>.",
  "Register constraints ARE the calling convention contract: \"{rax}\" pins a specific register; \"r\" delegates. Clobbering a register you didn't declare corrupts the compiler's state — that's why clobbers exist. Read the x86-64 clobber list for a syscall (rcx, r11 are destroyed by the syscall instruction itself; memory for barriers).",
 ],
 "exercises": [
  "Port the reference's syscall1/syscall3 helpers and write a freestanding-ish <code>myWrite(fd, bytes)</code> + <code>myExit(code)</code>; build a program that writes via raw syscalls end-to-end (no std.Io.File). Note: this is exactly how std itself talks to Linux — read <code>lib/std/os/linux.zig</code>'s syscall wrappers and find the same shape.",
  "Read the timestamp counter: <code>rdtsc</code> via asm (returns EDX:EAX; combine into u64 with <code>@as(u64, hi) &lt;&lt; 32 | lo</code>). Caveat in a comment: TSC is not wall time and not ordered w.r.t. instructions (that's what serialization instructions are for) — fine for relative micro-measurements, wrong for benchmarks (use <code>std.time.Timer</code> for those).",
  "The context-switch scratchpad (zthreads groundwork): write <code>fn saveSp(sp: usize) usize</code> that moves one value through a callee-saved register via asm, and sketch — in comments with register names — which registers a full save/restore must cover (callee-saved per SysV: rbx, rbp, r12–r15, and rsp). This comment IS phase 1 of the zthreads project.",
 ],
 "project": None,
 "note": "Keep asm in one small module with a safe API around it — Zig makes that boundary natural (your asm functions are ordinary callables; everything else stays Zig). And remember: this section is x86-64-specific; the patterns transfer, the instructions don't.",
},
"Atomics": {
 "title": "Atomics",
 "drills": [
  "<code>std.atomic.Value(T)</code> is the workhorse: <code>.init(0)</code>, <code>.load(.seq_cst)</code>, <code>.store(v, .seq_cst)</code>, <code>.fetchAdd(1, .seq_cst)</code> (returns the PREVIOUS value). Create a counter, increment from a loop, verify — the API surface is deliberately tiny.",
  "The race, demonstrated: two threads each incrementing a plain <code>var counter: u32</code> 1,000,000 times — run it several times and collect the varying totals (your C ch.39 drill, now in ten lines). Then change the counter to <code>std.atomic.Value(u32)</code>; totals stabilize at 2,000,000. Keep both programs.",
  "Memory orders, honestly: <code>.seq_cst</code> (the safe default — total order, what you want until you measure), <code>.acquire/.release</code> (pair up around handoffs: release what you wrote, acquire before reading), <code>.monotonic</code> (counters only). Write the one-sentence rule: default seq_cst; relax only with a measured reason and a comment.",
  "<code>std.atomic.Mutex</code> (0.17's lock-free single-owner mutex): <code>var m: std.atomic.Mutex = .unlocked;</code>, <code>m.tryLock()</code>, <code>m.unlock()</code> — there is no blocking lock(); a spin-flavor <code>while (!m.tryLock()) std.atomic.spinLoopHint();</code> is the pattern for short critical sections.",
 ],
 "exercises": [
  "Fix the race two ways and compare: (a) atomic counter with fetchAdd; (b) plain counter guarded by <code>std.atomic.Mutex</code>. Benchmark both in ReleaseFast (10M increments); write the two-line verdict (atomic wins here — why? no lock acquisition).",
  "The message-passing drill: thread A writes a payload (a struct) then sets <code>ready.store(true, .release)</code>; thread B spins on <code>ready.load(.acquire)</code> then reads the payload. This is THE acquire/release pattern — the payload must be visible after the flag flips. Test deterministically by running N times under <code>zig test</code>. Then (carefully) try <code>.monotonic</code> on the flag, run many iterations, and document what 'can' means when you can't observe the failure locally (the README honesty paragraph).",
  "A shared bank: N threads transferring between two accounts with a mutex; invariant: total never changes. Test the invariant after join. Extension question for the README: why is locking both accounts in a fixed global order necessary (deadlock) — and would the atomic-counter lesson tempt you wrongly here (it should — say why in two sentences).",
 ],
 "unlocked": [
  {"title": "parallel grep / thread pool (gap drawer)", "url": "index.html#Atomics",
   "time": "2 weeks", "roadmap": "roadmap §12.2 — 'the list has zero concurrency'",
   "spec": [
    "A fixed pool of <code>std.Thread</code> workers fed by a bounded queue (ArrayList + Mutex + Condition — or your zthreads channels if that project exists first).",
    "The demo: parallel line-grep over a directory tree — chunk files across workers, collect results; compare wall time vs your single-threaded C grep on a big tree.",
    "Correctness gates: the queue must not lose or duplicate tasks under N runs; total match count identical to the serial version every time (assert it in tests).",
    "README: the measurement table (1/2/4/8 threads), and the paragraph on why speedup isn't linear (I/O bound? lock contention? — investigate, don't guess: that's the project).",
   ],
   "ext": [
    "Work stealing with per-thread deques; measure again.",
   ]},
 ],
 "note": "Concurrency in 0.17: OS threads + atomics + mutexes — all in std, all cross-platform. (Async functions are regressed this version; see that section's note — the zthreads/green-threads project is the manual route to the same ideas.)",
},
}
