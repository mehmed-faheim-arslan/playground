# {{name}}

## First change

Run these from a shell with `play` installed. Quotes keep the entire sentence
in one argument. The program counts words in the first argument only.

    play run {{name}} "  one   two  three "   # words: 3, then the memory budget
    play run {{name}} ""                      # words: 0
    play test {{name}}

Only ordinary spaces separate words. Try supporting tabs too.

1. Find the test for `hello world`. Copy it and change the input to
   `"one\ttwo"`. Keep the expected count at 2. The `\t` represents one tab.
2. Run the tests. The new case should fail because the function counts 1.
3. Change the separator check in `count_words` (`countWords` in Zig) to
   accept a space or a tab. Run the tests again. All should pass.

Replace the example and its tests with your project when ready.

## Spec

<!-- One paragraph: what it does, its inputs and outputs, the MVP scope. -->

## Build & run

From anywhere (or `make run PROJECT={{name}}` from the playground root):

    play run {{name}}      # build and run
    play test {{name}}     # unit tests
    play debug {{name}}    # build and open in gdb
    play limit {{name}}    # run under the limits in ./constraints

## Test plan

<!-- Normal inputs, edge cases, invalid inputs, failure cases. -->

## Lessons learned

<!-- Fill in when finished: what the estimate got wrong, what to reuse. -->
