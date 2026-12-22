# An audit run

## The run

The audit reports what it finds and changes nothing. Do not edit the target, and do not fix a finding: each fix is the architect's to decide.

1. **Scripted audits.** Run `{{SCRIPT:audits}} <target folder>`. It prints one line for each candidate problem, and nothing when there is none. It can take minutes for a module, since it runs the module's test files one at a time. Keep every line as printed. A line that reads `the audit failed` means that the audit itself broke, and one that says an audit needs the session's profile means that the session could not be read: report either, and go on. `--audit <name>` runs one audit alone. `{{FILE:docs/audits.md}}` says what each finds.
   For a module, also run `{{SCRIPT:wire-copy}} <target folder>`. It wires a temporary copy of what the module is built on, and prints one line for each issue of that wiring. Keep every line, and when it refuses to run, report its refusal and go on.
2. **Prepare the reading.** Run `{{SCRIPT:prepare}} <target folder>`. It prints the path of a new run folder, the worker tier of the readers and of the second reader, and one line for each area. When it refuses, stop and report the refusal.
3. **Read each area.** Start one reader for each area, as a worker of the reader tier, all at the same time. Each brief holds everything the reader needs, which is under *The reader's brief* in `{{FILE:docs/audit-run.md}}`, with the area's id, the path of the run folder, and the paths of the standards. A reader reports only that its ledger is written: the gate checks the reading.
4. **Run the gate.** Run `{{SCRIPT:gate}} <run folder>`. It prints `passed` with counts, or one line for each refusal.
   - A line that says a finding has no verdict is expected until step 5 is done.
   - Any other line names a gap in one ledger. Send it to a new reader of that area with the same brief, who completes the ledger, and run the gate again.
   - When an area is refused after two such rounds, stop and report it as not read, with the lines. Never write a pass that the gate did not print.
5. **Check the findings.** When a ledger holds a finding, start one second reader, as a worker of the verifier tier, with the brief under *The second reader's brief* in the same document, the path of the run folder, and the paths of the standards. Then run the gate again and handle a refusal as in step 4. A finding with no verdict goes back to the second reader.
6. **Report,** only once the gate prints `passed`, in this order:
   1. The target, and the number of its areas.
   2. The lines of the scripted audits and of `wire-copy` as printed, or that there were none.
   3. The findings that were kept, each with its file, its quotation, its summary, and the reason of the verdict, and how many were dropped. For a name that is wrong or repeated, list the places that name it with `{{SCRIPT:links}} <name>`.
   4. The gate's last line.
   5. That each fix is the architect's to decide, and that the audit changed nothing.

## The reader's brief

- `inventory.json` in the run folder has the folder audited as `folder`, and a list of `areas`. Yours has the id you were given. Its `files` are runs of lines (`path`, `first_line`, `last_line`), and its `items` are questions (`id`, `question`, `evidence`).
- Read the standards first. Then read every run of lines of your area in full, never part of one.
- Answer every item of the area: `answered`, with one or more quotations copied exactly from the area's files, or `not-in-area` with the reason, when the area holds nothing of the kind that the item asks about.
- List each problem found, with its file, a quotation that shows it, and a summary that names what it goes against.
- Judge and never edit: write no file but your ledger, `<area id>.json` in the run folder, in this form:

```json
{
  "files_read": [{"path": "README.md", "first_line": 1, "last_line": 20}],
  "answers": [
    {"item": "<item id>", "status": "answered", "evidence": ["a quote of the area"]},
    {"item": "<item id>", "status": "not-in-area", "reason": "the area holds no entry of this kind"}
  ],
  "findings": [{"id": "f1", "summary": "what is wrong", "file": "docs/a.md", "quote": "text that shows it"}]
}
```

## The second reader's brief

- For each finding in each `<area id>.json` of the run folder, read the file that it names, inside the `folder` of `inventory.json`, and judge whether the quotation shows a real problem by the standards.
- Give each finding, named `<area id>/<finding id>`, a verdict, `kept` or `dropped`, with a reason.
- Write no file but `verdicts.json` in the run folder, in this form:

```json
{"verdicts": [{"finding": "area-1/f1", "verdict": "kept", "reason": "why"}]}
```

## What the gate checks

`gate.md` says what the gate reads, checks, and prints.
