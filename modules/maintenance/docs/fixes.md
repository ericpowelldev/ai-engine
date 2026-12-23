# Applying fixes

The script `fixes <fixes file>` applies the fixes of an audit that the architect accepts, each as an exact replacement of text in one file of the engine, proven by one test file. A fix whose proof fails is put back, so the engine never keeps a fix that its proof does not pass. It works on the engine folder given with `--root`, else the engine's root that the session's variable names, else the engine that runs the script.

## The fixes file

A JSON object with a list `fixes`, one object per fix:

```json
{
  "fixes": [
    {
      "file": "<path of the file, relative to the engine folder>",
      "old": "<the text to replace>",
      "new": "<the text that replaces it>",
      "proof_test": "<one test file, relative to the engine folder>",
      "proof_seconds": <whole number of seconds>
    }
  ]
}
```

`file`, `old`, and `new` are texts in every fix, or the whole file is refused and nothing is applied. `proof_test` names one Python test file, and `proof_seconds` is a whole number within the bounds `PROOF_MIN_SECONDS` and `PROOF_MAX_SECONDS` of `features/engine_audit/scripts/fixes.py`. A fix with any other field is refused.

## One fix

The fixes are handled in the file's order, each on its own, so a later fix sees the text that an earlier one wrote. For each:

1. **Checked.** The fix is refused, with nothing changed, when its file is not a file inside the engine folder, its proof is not in the form above, its file is not UTF-8 text, its old text is empty or the same as its new text, or its old text does not occur exactly once in the file.
2. **Applied.** The one occurrence of the old text is replaced by the new text.
3. **Proven.** The test file runs alone, as `<python> -m unittest <proof_test>` from the engine folder, with the Python that runs the script and the time limit of `proof_seconds`. The proof is always one test file, never a suite.
4. **Kept or put back.** A proof that passes keeps the fix. A proof that fails, runs no test, runs past its time limit, or cannot start puts the file back byte for byte, and so does the script when it is interrupted or told to end during the proof.

## What it prints

One line per fix, then the counts:

```
fix <number> <file>: applied
fix <number> <file>: refused, <reason>
fix <number> <file>: restored, the proof failed: <last line of the proof's output>
<applied> applied, <refused> refused, <restored> restored
```

A failed proof reports the last line of its output. The script exits 0 when every fix is applied, and `FAILURE_EXIT_CODE` of `baseline/features/entry/script_output.py` when any is refused or put back. A fixes file that cannot be read or is not in the form, or an engine folder that is not a folder, gives `USAGE_EXIT_CODE` of the same file, with nothing applied.
