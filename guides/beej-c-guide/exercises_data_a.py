# Exercises/projects for Beej chapters 2-12 (core).
# Each entry: drills (minutes), exercises (a sitting), optional project dict.
# Plain HTML strings; escape < > & inside <code> as &lt; &gt; &amp;.

DATA = {
"hello-world.html": {
 "num": 2, "title": "Hello, World!",
 "drills": [
  "Compile the hello program exactly as shown, then run it. Now add <code>-std=c17 -Wall -Wextra -Wpedantic</code> to the compile line and rebuild. Note that nothing changed in the output, but the compiler checked more.",
  "Delete the semicolon after the <code>printf</code> call and read the error message carefully. GCC says <code>expected ';' before 'return'</code>: it only notices the mistake at the next token, which can be lines later. Learn to look <em>before</em> the token it names.",
  "Change the program to print two lines, then print a third line without adding a third <code>printf</code> (hint: <code>\\n</code>).",
  "Introduce an unused variable and watch <code>-Wall</code> complain. This habit (zero warnings) is the roadmap's standing rule; start now.",
 ],
 "exercises": [
  "Print a small ASCII-art box around the words <code>hello, world</code>.",
  "Write a program that prints the values of <code>2+3*4</code>, <code>(2+3)*4</code>, <code>10/3</code>, and <code>10%3</code>. Predict each result on paper before running.",
  "Print a table with columns for a number, its double, and its square, for the numbers 1 through 5. Get the column alignment readable with field widths (<code>%4d</code> etc.).",
  "Look up your compiler's version (<code>gcc --version</code> or <code>clang --version</code>) and write one sentence in a comment at the top of your file about which standard it defaults to.",
 ],
 "project": None,
 "note": "No project in this chapter: the first real project arrives in chapter 3. Do get comfortable with the compile-run-fix loop here; everything later assumes it.",
},
"variables-and-statements.html": {
 "num": 3, "title": "Variables and Statements",
 "drills": [
  "Predict the output, then run: <code>int a = 7, b = 2; printf(&quot;%d %d\\n&quot;, a/b, a%b);</code>",
  "Predict, then run: <code>int i = 5; printf(&quot;%d %d %d\\n&quot;, i, ++i, i++);</code>, and explain why you will <em>not</em> write code like that in real programs (unsequenced side effects are undefined behavior).",
  "Rewrite <code>x &gt; 0 ? x : -x</code> as an <code>if</code> statement, then rewrite your <code>if</code> version back as the ternary.",
  "What does <code>int x = (1, 2, 3);</code> assign to <code>x</code>? Predict, run, and figure out why the comma operator is near-useless in everyday code.",
 ],
 "exercises": [
  "(Input note for exercises 2–4 and the project: Beej covers <code>scanf</code> in chapter 9 and <code>&amp;</code> in chapter 5. Until then use <code>int n; if (scanf(&quot;%d&quot;, &amp;n) != 1) { /* not a number */ }</code> as a recipe: <code>scanf</code> returns how many values it read.) Print a Fahrenheit→Celsius table for 0, 20, 40, … 300 °F, one conversion per line, values right-aligned. (This is the classic K&amp;R exercise for a reason: loops + arithmetic + formatting in 15 lines.)",
  "Read an integer and print: whether it is even or odd, positive/negative/zero, and (if non-negative) whether it is divisible by both 3 and 5. One program, clear output labels.",
  "Read a non-negative integer and print the sum of its digits. Then print the digits in reverse order (e.g. 1204 → 4, 0, 2, 1).",
  "Compute simple interest: read principal, annual rate (%), and years; print the interest earned and the total, to two decimal places. Reject negative inputs with a clear message.",
 ],
 "project": {
  "name": "Number Base Converter",
  "time": "1–2 sessions",
  "roadmap": "Roadmap #1, Stage 1 (§12). Live in playground: <code>play new c conv</code>.",
  "teaches": "Loops, arithmetic, <code>scanf</code> validation, formatting output cleanly, small finished programs.",
  "mvp": [
   "Menu loop: convert decimal → binary, → hex, or → octal, or quit.",
   "Read an unsigned integer (reject non-numeric input and re-prompt; do not loop forever on garbage).",
   "Print each conversion labeled and aligned. Implement conversions with loops, not printf format tricks (the bit work pays off later).",
  ],
  "extensions": [
   "Support conversions <em>from</em> binary/hex/octal back to decimal (write your own parser, not <code>strtol</code>: that's chapter 15).",
   "Support arbitrary bases 2–16 with digits 0–9, A–F.",
   "Handle negative values by printing two's-complement 32-bit representation, with a comment in the README explaining what that means.",
  ],
  "done": [
   "Handles 0, large values, and garbage input without crashing or looping.",
   "Compiles clean with <code>-std=c17 -Wall -Wextra -Wpedantic</code>.",
   "README: how to build/run, one-paragraph design note, lessons learned, and how far off your time estimate was.",
  ],
 },
},
"functions.html": {
 "num": 4, "title": "Functions",
 "drills": [
  "Predict, then run: a function that assigns a new value to its parameter. Show that the caller's variable is unchanged. Then pass a pointer instead and show that it <em>does</em> change. Keep both programs.",
  "Move a function's prototype below <code>main</code> and delete the prototype. Read the compiler warning. Then restore the prototype and confirm silence.",
  "Write <code>int counter(void)</code> holding a <code>static int calls = 0;</code> local and returning how many times it has been called. Predict why the value persists between calls, then verify. (Beej explains <code>static</code> in chapters 13 and 16; this is a preview.)",
 ],
 "exercises": [
  "Write <code>int is_prime(unsigned n)</code> by trial division up to √n (use <code>n / i &gt;= i</code> or <code>i &lt;= n / i</code> to avoid floating point). Print all primes below 1000 from <code>main</code>.",
  "Write <code>unsigned gcd(unsigned a, unsigned b)</code> using Euclid's algorithm (recursively and again iteratively; keep both versions).",
  "Write <code>double power(double base, int exp)</code> handling negative exponents, without using <code>pow()</code>.",
  "Refactor your Fahrenheit→Celsius table from chapter 3 so the conversion itself is a function and <code>main</code> only loops and prints.",
 ],
 "project": {
  "name": "Converter v2: Function Edition",
  "time": "~½ session (it's a refactor of an existing project)",
  "roadmap": "Still roadmap #1; this is the 'finish small projects without a tutorial' goal of Stage 1.",
  "teaches": "Decomposition, prototypes, separating computation from I/O, testability.",
  "mvp": [
   "Take the chapter-3 converter and give every conversion its own function with a clear signature (e.g. <code>void print_binary(unsigned n)</code>).",
   "<code>main</code> handles only the menu, input validation, and dispatch.",
   "Add a tiny self-test: a hidden menu choice (say <code>t</code>) that calls each conversion function on known values and prints PASS/FAIL. (A real <code>--selftest</code> flag needs <code>argv</code>, chapter 18.)",
  ],
  "extensions": [
   "Make input parsing a function too: <code>int read_uint(const char *prompt, unsigned *out)</code> returning success/failure: the out-parameter pattern you'll live on from here to chapter 23.",
   "Have conversion functions return <code>char *</code> into a caller-provided buffer instead of printing, so <code>main</code> owns all output.",
  ],
  "done": [
   "No function is longer than ~20 lines; each does one thing.",
   "Zero warnings; <code>main</code> reads like a table of contents.",
   "Update the README with what changed and why.",
  ],
 },
},
"pointers.html": {
 "num": 5, "title": "Pointers: Cower In Fear!",
 "drills": [
  "Declare <code>int x = 42; int *p = &amp;x;</code>. Print <code>x</code>, <code>&amp;x</code>, <code>p</code>, and <code>*p</code>. Write one sentence per line explaining each value.",
  "Predict, run, explain: <code>int *q = NULL; printf(&quot;%d\\n&quot;, *q);</code>, then run it under <code>-fsanitize=address</code> and read the report. This is the single most valuable crash to recognize.",
  "Show that <code>*&amp;x</code> yields <code>x</code>'s value and <code>&amp;*p</code> yields <code>p</code> itself: the two operators cancel. (The standard says <code>&amp;*p</code> doesn't even evaluate the <code>*</code>, so it's defined even for a null <code>p</code>; a bare <code>*p</code> on a null pointer is not.)",
 ],
 "exercises": [
  "Write <code>void swap(int *a, int *b)</code> and prove it works. Then try <code>void swap(int a, int b)</code> and explain the failure: this pair of programs is your pass-by-value reference card.",
  "Write <code>void minmax(const int *arr, size_t len, int *min_out, int *max_out)</code> and use it from <code>main</code>. Document why <code>arr</code> is <code>const</code> but the outputs are not.",
  "Write <code>int read_int(const char *prompt, int *out)</code> that loops until <code>scanf</code> succeeds, clearing bad input between attempts. You'll reuse this for months.",
  "Write a function that takes <code>int *</code> and doubles the pointed-to value, returning a status code that is non-zero when the pointer is <code>NULL</code>. Callers must check it. Demonstrate one checked and one deliberately ignored call.",
 ],
 "project": None,
 "note": "No standalone project here: the pointers payoff is that every later project (starting with arrays and strings next) suddenly becomes easy to design. Bank the drills.",
},
"arrays.html": {
 "num": 6, "title": "Arrays",
 "drills": [
  "For <code>int a[10]</code>, compute the length with <code>sizeof a / sizeof a[0]</code> inside <code>main</code>, then try the same computation <em>inside a function that received <code>a</code> as a parameter</em>. Explain the wrong answer you get (array decay: the chapter you just read explains it; make the failure concrete).",
  "Predict what this prints, then run it: loop <code>i</code> from 0 to 10 inclusive over <code>int a[10]</code>. Then build with <code>-fsanitize=address,undefined</code> and watch the out-of-bounds access get caught. You now have your #1 bug detector. Use it on every project from here on.",
  "Initialize an array with <code>{0}</code>, with designated initializers <code>{[2]=5}</code>, and with no initializer at all; print all three. Note which elements are guaranteed and which are garbage.",
 ],
 "exercises": [
  "Reverse an array in place (two indices walking toward each other). Print before and after. Then do it again, but reversing only elements 2..7 of a 10-element array: parameterize the range.",
  "Read up to 100 integers (stop at EOF or non-number), then print count, sum, mean, min, max, and a histogram of how many fall in each decade 0–9, 10–19, ….",
  "Sieve of Eratosthenes: boolean array up to 1000, cross out multiples, print the remaining primes. Compare your output against your chapter-4 <code>is_prime</code> table: they must match.",
  "Two 3×3 integer matrices, hard-coded. Print their element-wise sum and their matrix product. Getting the index arithmetic <code>c[i][j] += a[i][k]*b[k][j]</code> right on paper first is the exercise.",
  "Roll two dice 36000 times (use <code>rand()</code>); print the frequency of each possible sum 2–12 as a simple text histogram (one <code>*</code> per 500 rolls).",
 ],
 "project": None,
 "note": "Arrays alone don't make a satisfying project yet; the next two chapters (strings, files) turn exactly these skills into the first real tools. If you want one anyway: Conway's Game of Life on a fixed 20×40 grid, printed with plain <code>printf</code>, is doable now and is roadmap #4.",
},
"strings.html": {
 "num": 7, "title": "Strings",
 "drills": [
  "For <code>char s[] = &quot;abc&quot;; char t[3] = {'a','b','c'};</code> print <code>sizeof</code> of both and <code>strlen(s)</code>, and explain the numbers. Then call <code>strlen(t)</code> under <code>-fsanitize=address</code>: <code>t</code> has no terminator, so <code>strlen</code> reads past the array (undefined behavior; ASan reports a stack-buffer-overflow).",
  "Predict, run, sanitize: <code>char u[3]; strcpy(u, &quot;abc&quot;);</code>: the terminator doesn't fit. See how quiet the failure is without sanitizers and how loud with them.",
  "Write <code>size_t my_strlen(const char *s)</code> before looking at any implementation. Count characters until <code>'\\0'</code>. Test on: empty string, <code>&quot;a&quot;</code>, a long string.",
 ],
 "exercises": [
  "Palindrome checker: read a line, strip spaces and ignore case, report yes/no. Test: <code>racecar</code>, <code>Was it a car or a cat I saw</code>, <code>abc</code>.",
  "Count vowels, consonants, digits, and other characters in stdin, then print the totals. Redirect a real text file into it (<code>./count &lt; file.txt</code>).",
  "Reverse a string into a <em>new</em> buffer (don't touch the original), and also reverse <em>in place</em> (same buffer, no second allocation). Two functions, two tests each.",
  "Case-swap a string in place (<code>HeLLo</code> → <code>hEllO</code>) using <code>isupper</code>/<code>islower</code>/<code>toupper</code>/<code>tolower</code> from <code>&lt;ctype.h&gt;</code>. Pass each char as <code>(unsigned char)c</code>: the ctype functions take an <code>int</code> that must be <code>EOF</code> or an <code>unsigned char</code> value, and a negative plain <code>char</code> (any non-ASCII byte) is undefined behavior.",
 ],
 "project": {
  "name": "Word/Counter v0 (stdin edition)",
  "time": "~½–1 session",
  "roadmap": "First half of roadmap #3 (<code>wc</code>) and the 'Text-file analyser' of Stage 1. Later chapters add file arguments and flags.",
  "teaches": "EOF loops, buffers, what counts as a word, formatting results.",
  "mvp": [
   "Read stdin until EOF and count bytes, lines, and words (a word = maximal run of non-whitespace, tested with <code>isspace((unsigned char)c)</code>). Reading input properly is chapter 9; the step-by-step build below uses <code>fgets</code> as a recipe.",
   "Print the three counts in <code>wc</code>'s order (lines, words, bytes) and format (check its spacing with <code>wc &lt; f | cat -A</code>), so the two outputs can be compared with <code>diff</code>.",
  ],
  "extensions": [
   "Track the longest line's length and print it (compare with <code>wc -L</code>).",
   "Print a letter-frequency histogram (a–z, as text bars).",
   "Report the average word length to two decimals.",
   "Count words case-insensitively but keep the most common capitalized form as the display form.",
  ],
  "done": [
   "Output matches <code>wc</code>'s counts on at least: an empty file, this chapter's HTML, and a file with no trailing newline.",
   "ASan/UBSan clean; README notes where you and <code>wc</code> disagree and why.",
  ],
 },
},
"structs.html": {
 "num": 8, "title": "Structs",
 "drills": [
  "For <code>struct point { int x; int y; };</code> print <code>sizeof(struct point)</code>. Add a <code>char</code> field in the middle and print again. Explain the change (padding preview; chapter 41 returns to this with measuring tools).",
  "Declare two <code>struct point</code>s, assign one to the other (<code>p2 = p1</code>), then modify <code>p2</code>. Show <code>p1</code> is unchanged: struct assignment is a shallow copy of values.",
  "Build a struct with a designated initializer (<code>.y = 5</code>, etc.) and print every member. Then initialize the <em>same</em> struct leaving one member out and print all members to see the zero guarantee.",
 ],
 "exercises": [
  "Write <code>double dist(struct point a, struct point b)</code> (hypot or <code>sqrt</code>). Test with the 3-4-5 triangle: (0,0)–(3,4) must give 5.",
  "Struct <code>time</code> with hour/minute/second, plus <code>struct time add_seconds(struct time t, int s)</code> that wraps correctly (23:59:59 + 2s = 00:00:01). Do it with carry arithmetic, not by converting to seconds… then do the conversion version too and compare.",
  "Struct <code>rect</code> from two points. Write <code>area</code>, <code>perimeter</code>, and <code>int contains(struct rect r, struct point p)</code>. Draw two rectangles on paper and write tests that match your drawing.",
  "A <code>struct contact</code> with name, phone, email. Make an array of three, fill them from hard-coded data, print as a tidy table (field widths).",
 ],
 "project": None,
 "note": "Structs get their real workout in the chapter-20 project (a contact book with sorting and file persistence). Here, make sure struct assignment, passing, and returning feel boring: chapters 17 and 20 build on exactly that.",
},
"file-inputoutput.html": {
 "num": 9, "title": "File Input/Output",
 "drills": [
  "Write a program that opens a file for reading that doesn't exist; print <code>errno</code>'s meaning with <code>perror()</code> or <code>strerror(errno)</code>. Never check <code>fopen</code> with a bare <code>if (!f)</code> and silence. Say <em>why</em> it failed.",
  "Predict the difference between <code>fgetc</code> loops that test <code>!= EOF</code> versus <code>feof(fp)</code>-driven loops; write both and observe the classic off-by-one (the last character processed twice, or an extra iteration with <code>EOF</code> stored in a <code>char</code>).",
  "Open a file in <code>&quot;r+&quot;</code> mode, overwrite the first 5 bytes with <code>X</code>s, close, and inspect with your editor or <code>hexdump -C</code>. See how <code>r+</code> does not truncate.",
 ],
 "exercises": [
  "Line counter for a file whose name you read with <code>scanf(&quot;%255s&quot;, name)</code> or hard-code (<code>argv</code> is chapter 18). Handle empty files and missing trailing newlines correctly: compare with <code>wc -l</code>, which counts newline characters.",
  "File copy: read one file, write a second, byte-identical result. Verify with <code>cmp file1 file2</code>.",
  "A text file contains one number per line, possibly with blank lines and <code>#</code> comments. Sum the numbers, skipping blanks/comments, reporting malformed lines with line numbers. This parser shape returns in the chapter-21 project.",
  "Write a <code>struct contact</code> (from chapter 8) to a file with <code>fwrite</code>, read it back with <code>fread</code>, and print the round-tripped data. Note in a comment why this binary format is not portable across machines: you'll fix that in chapter 37.",
 ],
 "project": {
  "name": "hexview, the first real project",
  "time": "~1 week",
  "roadmap": "Roadmap #2, Stage 1 (§4 has the full spec). Playground: <code>play new c hexview</code>. Coding Challenges has the ready-made test scripts: challenge-xxd.",
  "teaches": "Binary file I/O, chunked reading, offset bookkeeping, error handling, matching a real tool byte-for-byte.",
  "mvp": [
   "Take the filename from the command line: declare <code>int main(int argc, char *argv[])</code> and use <code>argv[1]</code> after checking <code>argc == 2</code> (a two-line recipe here; chapter 18 explains it, and adds real flags in hexview v2). Open in binary mode (<code>&quot;rb&quot;</code>).",
   "Read fixed-size chunks (16 bytes) with <code>fread</code> in a loop until a short read or EOF.",
   "Per chunk print xxd's layout: the offset as 8 zero-padded hex digits and <code>: </code>, the bytes as 4-hex-digit groups (two bytes per group) separated by spaces, two spaces, then the printable ASCII (bytes 32–126) with <code>.</code> for the rest. Run <code>xxd</code> on a small file and copy its spacing exactly.",
   "Handle: missing file (clear <code>perror</code> message, nonzero exit), empty file (print nothing, exit 0), reads that aren't a multiple of 16 (last row partially filled).",
  ],
  "extensions": [
   "Configurable row width (8/16/32): hard-code a constant now, turn it into <code>-c</code> in chapter 18.",
   "Offset column in decimal instead of hex.",
   "Read from stdin when no filename is given (<code>./hexview &lt; file</code>): requires no filename logic at all, which is why real tools do it.",
  ],
  "done": [
   "Byte-identical output to <code>xxd</code> on: a text file, an empty file, a file whose size is not a multiple of 16, and a binary (e.g. <code>/bin/true</code>).",
   "Strict build clean: <code>cc -std=c17 -Wall -Wextra -Wpedantic -g -fsanitize=address,undefined</code>.",
   "README: build/run, sample output, the test files you used, lessons learned, estimate vs actual.",
  ],
 },
 "unlocked": [
  {"title": "cat", "url": "https://codingchallenges.fyi/challenges/challenge-cat",
   "time": "½–1 session", "roadmap": "§13 Unix &amp; CLI tools",
   "spec": [
    "With no file arguments: copy stdin to stdout verbatim, until EOF.",
    "With file arguments: print each file's contents to stdout, in order, concatenated.",
    "An unreadable file: error message to stderr naming the file, continue with the remaining files, exit status 1 at the end (verify with <code>echo $?</code>).",
    "Byte-identical output: <code>cmp &lt;(./mycat f) f</code> must match for any file, including empty and non-ASCII ones.",
   ],
   "ext": [
    "<code>-n</code>: number output lines (the challenge's staged step).",
    "Passing a directory must produce a clean error, never a garbage dump or crash.",
   ]},
  {"title": "head", "url": "https://codingchallenges.fyi/challenges/challenge-head",
   "time": "1 session", "roadmap": "§13 Unix &amp; CLI tools",
   "spec": [
    "Default: print the first 10 lines of the given file (or stdin) to stdout.",
    "<code>-n N</code>: print the first N lines instead. N=0 prints nothing; N larger than the file prints the whole file.",
    "Works on stdin when no file is given: both <code>./head &lt; f</code> and <code>cat f | ./head</code>.",
    "Missing or unreadable file: clear stderr message, exit 1.",
   ],
   "ext": [
    "<code>-c N</code>: print the first N bytes instead of lines (like GNU <code>head -c</code>).",
    "Multiple files with <code>==&gt; name &lt;==</code> headers between them, GNU-style.",
   ]},
 ],
},
"typedef-making-new-types.html": {
 "num": 10, "title": "typedef: Making New Types",
 "drills": [
  "Write these without <code>typedef</code>, then with: a pointer-to-int; an array-of-20-int type; a pointer to a function taking <code>double</code> returning <code>int</code>. The function-pointer one is hard: that difficulty is <em>why</em> the typedef exists.",
  "Take one of your chapter-6 histogram programs and give every important array a typedef'd type (e.g. <code>typedef int DiceFreq[11];</code>). Decide whether readability went up or down, and write your verdict in a comment.",
 ],
 "exercises": [
  "Give your <code>struct contact</code> a typedef plus a type alias for an array of contacts. Rewrite the chapter-8 table printer to use them: the printing code should not change at all, only the declarations.",
  "Typedef <code>unsigned char byte;</code> and a <code>typedef byte Chunk[16];</code>; re-declare hexview's buffer as <code>Chunk</code>.",
  "Explain in three sentences (comment block): why <code>typedef int* IntPtr;</code> then <code>const IntPtr p</code> makes <code>p</code> a const <em>pointer</em> (not pointer-to-const). <code>const</code> is chapter 16's topic: do this one after reading it; it's the strongest argument for the 'don't hide pointers behind typedefs' rule above.",
 ],
 "project": None,
 "note": "typedef's real value shows in the dynarray (ch. 12), the contact book (ch. 20), and every header you write from chapter 17 on. Light chapter, quick work.",
},
"pointers2.html": {
 "num": 11, "title": "Pointers II: Arithmetic",
 "drills": [
  "For <code>int a[5]; int *p = a;</code> print <code>p</code>, <code>p+1</code>, <code>p+2</code>. Then do the same with <code>char c[5]; char *q = c;</code>. Explain why the addresses differ by 4 vs 1: pointer arithmetic is scaled by the pointed-to type.",
  "Rewrite a simple array-indexing loop (<code>for (i…) sum += a[i];</code>) using only pointer increments (<code>*p++</code>). Both versions must compile warning-free; keep both files.",
  "Predict, run: <code>int a[10]; int *end = a + 10; printf(&quot;%td\\n&quot;, end - a);</code> and <code>printf(&quot;%td\\n&quot;, (a + 5) - (a + 2));</code>: the <code>ptrdiff_t</code> result (printed with <code>%td</code>) is in <em>elements</em>, not bytes.",
  "Explain (out loud, then in a comment) why <code>a[i]</code> and <code>*(a + i)</code> are identical, and therefore why <code>i[a]</code> compiles. Then never write <code>i[a]</code> again.",
 ],
 "exercises": [
  "Implement <code>int my_strcmp(const char *a, const char *b)</code> using pointer arithmetic only, no array indexing. Test against real <code>strcmp</code> on: equal strings, prefix (<code>&quot;abc&quot;</code> vs <code>&quot;abcd&quot;</code>), differing early, empty vs non-empty.",
  "Reverse the words of a string in place: <code>&quot;the quick brown fox&quot;</code> → <code>&quot;fox brown quick the&quot;</code>. Hint: reverse the whole string, then reverse each word. Do it with two pointers per reversal.",
  "Walk a string with <code>char *p</code> and print each substring starting at successive spaces (i.e. tokenize manually). Compare your loop against <code>strtok</code>. Note what <code>strtok</code> does to your buffer that yours doesn't have to.",
  "Given <code>int a[] = {3, 1, 4, 1, 5, 9};</code> write <code>int *find(int *begin, int *end, int target)</code> returning a pointer to the first match or <code>end</code>. This iterator-style interface is exactly how the C++ STL got its start: you're writing 1980s-era C correctly.",
 ],
 "project": None,
 "note": "Pointer arithmetic is the grammar of everything from string handling to the CHIP-8 memory array later. The exercises here are the warm-up; chapter 12 turns this into real programs with malloc.",
},
"manual-memory-allocation.html": {
 "num": 12, "title": "Manual Memory Allocation",
 "drills": [
  "Write the canonical patterns from memory, then check: <code>int *p = malloc(sizeof *p);</code>, an array <code>int *a = malloc(n * sizeof *a);</code>, the <code>free(p); p = NULL;</code> pairing, and <code>p = realloc(p, new_n * sizeof *p);</code>, including why assigning <code>realloc</code>'s result straight back can leak on failure (write the safe two-line version).",
  "Allocate 100 ints, write to all 100, free. Then comment out the free, build with <code>-fsanitize=address</code>, and read the leak report. Now uncomment free and see it pass: this loop is your memory hygiene for every future project.",
  "Predict, run, sanitize: <code>int *p = malloc(4); p[4] = 1;</code> (heap overflow: ASan's <code>heap-buffer-overflow</code> report) and <code>int *q; *q = 5;</code> (uninitialized pointer). Note that ASan usually does <em>not</em> catch the second one at run time; the compiler's <code>-Wall</code> warning (<code>'q' is used uninitialized</code>) is your detector. Save both messages: you'll meet them again in real projects.",
 ],
 "exercises": [
  "Dynamic integer list: read ints from stdin until EOF, growing with <code>realloc</code> (start capacity 4, double on full). Print count, sum, mean, then free. No fixed-size array anywhere.",
  "Reimplement Beej's 'read a line of arbitrary length' using <code>realloc</code> one char (or small block) at a time, <code>fgetc</code> by <code>fgetc</code>. Test on: empty line, a 1-byte line, a 10,000-char line, last line without <code>\\n</code>.",
  "Array of lines: read an entire text file into an array of <code>char *</code> (use exercise 2's line reader), print the lines in reverse order, free everything. ASan must be silent: this is the data structure behind <code>tail</code>-style tools.",
  "Write <code>char *my_strdup(const char *s)</code> with <code>malloc</code>: exactly <code>strlen</code>+1 bytes, then copy. Why must the copy stop at <code>strlen(s)+1</code> bytes and not <code>sizeof s</code>? Write the answer in a comment.",
 ],
 "project": {
  "name": "dynarray: dynamic array library v1",
  "time": "2–3 sessions",
  "roadmap": "First inhabitant of roadmap #5 (<code>dslab</code>): the project that makes clox possible. Don't rush it; chapters 16, 17, and 35 each return to upgrade it.",
  "teaches": "Struct design, malloc/realloc growth policy, ownership (who frees what), writing a library with a clean API, testing a library.",
  "mvp": [
   "Opaque-ish struct <code>IntVec</code> holding <code>int *data; size_t len; size_t cap;</code> (typedef from ch. 10).",
   "Functions: <code>IntVec *iv_new(void)</code>, <code>void iv_free(IntVec *)</code>, <code>int iv_push(IntVec *, int)</code> (grow ×2 on full; returns 0 or -1), <code>int iv_pop(IntVec *, int *out)</code> (shrink at ¼ full), <code>int iv_get(const IntVec *, size_t, int *out)</code>, <code>size_t iv_len(const IntVec *)</code>.",
   "Growth policy lives in ONE place: a <code>static void iv_grow(IntVec *v)</code>. No other function calls <code>realloc</code>.",
   "A <code>main.c</code> test driver: push 10,000 values, verify len and sum; pop until empty, verify; interleave pushes/pops; access out of range and pop from an empty vector, and confirm both return an error instead of touching memory.",
  ],
  "extensions": [
   "<code>iv_insert(iv*, size_t pos, int val)</code> and <code>iv_remove(iv*, size_t pos)</code> with memmove.",
   "<code>iv_foreach(iv*, void (*fn)(int))</code>: function-pointer preview of chapter 23.",
   "Sort in place (<code>qsort</code> with your comparator) and binary search over the sorted data.",
  ],
  "done": [
   "ASan/UBSan silent on the full test run, including the grow path (force it with tiny initial capacity).",
   "Every allocation has exactly one free; <code>iv_free(NULL)</code> is safe.",
   "README: the API table, the growth policy in one paragraph, and which extension you skipped and why.",
  ],
 },
 "unlocked": [
  {"title": "brainfuck", "url": "https://codingchallenges.fyi/challenges/challenge-brainfuck",
   "time": "one evening", "roadmap": "roadmap #9, pre-Stage-3 warm-up",
   "spec": [
    "Implement all 8 commands: <code>&gt; &lt; + - [ ] . ,</code>. Any other byte in the source is a comment and must be ignored.",
    "Tape of at least 30,000 cells, zero-initialized, pointer starting at cell 0. Cells behave as unsigned bytes (wrap on overflow).",
    "<code>,</code> reads one byte from stdin. Define and document your EOF behavior; <code>.</code> writes one byte to stdout.",
    "Loops: <code>[</code> jumps past the matching <code>]</code> when the current cell is 0; <code>]</code> jumps back to after the matching <code>[</code> when the cell is non-zero.",
    "Precompute bracket pairs in one O(source-length) pass before executing, no linear rescanning per loop iteration.",
    "Must run correctly: a hello-world program, a cat program (<code>,[.,]</code>), and a nested-loop program (e.g. one that multiplies two numbers).",
    "Mismatched brackets: report the offending position and exit cleanly, never crash.",
   ],
   "ext": [
    "Grow the tape with realloc when the pointer runs past the end, instead of a fixed array: reuse your dynarray instincts.",
    "Peephole optimizations: merge runs like <code>+++</code> or <code>&gt;&gt;&gt;</code> into single steps (the challenge suggests these).",
   ]},
 ],
},
}
