---
name: engine-tests
description: How the engine's tests run: one test file at a time, from the engine's root, with a time limit. Use before running any test of the engine.
started_by: both
---

# Engine tests

Where the tests sit and what they hold is in the procedure `engine-standards`, section *Tests*. This procedure is how they run.

## Run one file

From the engine's root, run one test file as its own command:

`timeout <seconds> python3 -m unittest <path of the test file>`

- The seconds are the setting `test_timeout_seconds` that `{{SCRIPT:settings}}` prints.
- Never run a whole folder of tests, a whole suite, or several files in one command. A loop over files is the same as a suite.
- The time limit is a part of the command. A test that goes over it is a failure to fix, and the limit stays.
- A test that wires or launches does so under a temporary home and a temporary engine root, so a run never touches the machine's own configuration or the engine's own `.local/`.
- Choose the files that the change needs: the tests of the code that changed, and the tests of each script and procedure that it touches. Run the tests at the engine's root only when the change reaches what they prove.

## When a test fails

Find the cause of each failure and fix it fully before running the file again. A second failure after a fix means the fix is wrong: stop and report the failure.

## Where the files are

- A module's tests are in `modules/<module>/__tests__/`, mirroring the module's folders (`__tests__/utils/<topic>/`, `__tests__/wiring/<brand>/`), and its fixtures are in `modules/<module>/__fixtures__/`.
- The baseline's tests are in the `__tests__/` folder of each of its topics, and the library's in the `__tests__/` folder of each of its folders.
- The tests that check something across the whole engine are in `__tests__/` at the engine's root.
