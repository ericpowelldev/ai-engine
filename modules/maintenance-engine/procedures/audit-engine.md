---
name: audit-engine
description: Audit the engine itself: the scripted audits, then readers who read each area of the engine in full against the engine's audit items, a second reader who checks their findings, and a gate that holds the report back until the reading is proven. For the owner of the engine.
started_by: user
input: nothing, or the folder of the engine to audit
---

# Audit engine

Audit the engine as a whole. The audit reports what it finds and changes nothing: do not edit the engine, and do not fix a finding while it runs. Each fix is the owner's to accept.

The audit has two parts. The scripted part finds candidate problems mechanically. The judged part has readers read the engine in full and answer the engine's audit items, and a gate refuses the report until every file was read and every item answered with a quotation.

## 1. Gather

The target is the input, or else the engine of this session, whose root `$ENGINE_ROOT` names. Call it the engine folder, and pass it as `--root <engine folder>` to each script below that takes it.

Read the standards that the readers read first: the `README.md` of the engine folder, the `README.md` of `baseline/` and of `lib/`, and the procedure `engine-standards`.

Run `{{SCRIPT:settings}}`. It prints the settings of this audit in effect: `area_chars`, the largest area of one reader, and `tiers.reader` and `tiers.verifier`, the tier of the worker that reads each area and of the worker that checks the findings. When it reports a setting that is not usable, stop and report that line.

## 2. Run the scripted audits

Run `{{SCRIPT:audits}} --root <engine folder>` with no `--audit`, so that every audit runs. `personal_data` and `machine_paths` run in every audit of the engine, and nothing turns them off. It prints one line for each finding, as `<audit>: <file>:<line>: <what it found>`, and nothing when the engine is clean. Keep every line as it is printed. A line that reads `the audit failed` means the audit itself broke: report it, and go on.

Each line is a candidate, and a person judges it. What each audit finds:

| Audit | Finds |
|---|---|
| `brand_words` | A line of a neutral part that names a brand: the baseline, the library, the templates, the profiles, and each module's neutral parts, as the engine's library for audits lists them, tests and fixtures left out. The brands are the names of the folders `wiring/<brand>/` of the engine's modules, and the name of a brand's own module, `agent-<brand>`, is left out |
| `code_form` | A Python or shell file that does not open with a description, whose section separators are not in the standard form or whose labels are not the standard ones in their order, or a Python function that has no docstring of one physical line (test methods and special methods need none) |
| `dead_code` | A function that no other line of the engine's code names. Each line is a candidate that a person judges |
| `generated_documents` | A module README that holds the generated table of options, whose table differs from the one that the module's `options` give |
| `machine_paths` | The path of a home or user folder, and the host name of the machine that runs the audit |
| `markdown_fences` | A code fence of a Markdown document that opens after indentation |
| `module_form` | A folder of `modules/` with no `module.json`, a field that a module never has, a name other than its folder's, an `engine_version` other than the engine's version, or no `README.md` or `MAINTENANCE.md` |
| `personal_data` | An address of mail outside the domains reserved for examples, a person's name after an author label or in an author key, and a user name or an account name in a remote address |
| `python_commands` | A document that tells the reader to run `python`, which a machine may lack, and names no other way to start Python |
| `wiring_tests` | A folder `wiring/<brand>/` of a module that has no test in the module's `__tests__/wiring/<brand>/`, and a script of a module's `utils/` that no test in the module's `__tests__/utils/<topic>/` names |
| `writing` | An em-dash |

The audits read the engine's text files and leave out caches and hidden folders. `personal_data`, `machine_paths`, and `writing` read the tests and fixtures too, `brand_words` leaves them out, and no audit reads the planted fixtures of these audits. Run an audit again by itself with `--audit <name>`, and limit a run to files or folders with `--path <file or folder>`, each of which can be repeated.

## 3. Split the engine into areas

Run `{{SCRIPT:run-folder}}`. It prints the path of a new empty folder for this run. Call it the run folder.

Run `{{SCRIPT:inventory}} --root <engine folder> --area-chars <area_chars> --out <run folder>/inventory.json`. The inventory lists the engine's files split into areas that one reader can read in full, each area with its runs of lines (`path`, `first_line`, `last_line`, `chars`) and every audit item of this module (`id`, `name`, `question`, `evidence`, `source`).

## 4. Read each area

Start one reader for each area of the inventory, each as the worker of the reader tier, and run them at the same time. A reader sees nothing of this conversation, so its brief holds everything it needs:

- The area's id, the path of the inventory, and the path of the run folder, where it writes `<area id>.json`.
- The paths of the standards from step 1, to read first, and the rule to quote the rule of `engine-standards` that a problem breaks.
- The job: read every run of lines that the area lists, in full, never part of a file. Then answer every item of the area, as `answered` with one or more quotations copied exactly from the area's files, or as `not-in-area` with the reason, when the area holds nothing of the kind that the item asks about. Then list each problem found, with a file, a quotation that shows it, and a summary.
- The rule that a reader judges and never edits: it changes no file but its ledger.
- The form of the ledger: `{"files_read": [{"path", "first_line", "last_line"}], "answers": [...], "findings": [...]}`. An answer is `{"item": <item id>, "status": "answered", "evidence": [<quote>, ...]}` or `{"item": <item id>, "status": "not-in-area", "reason": <text>}`, and a finding is `{"id", "summary", "file", "quote"}`. A quote matches the area's files with white space ignored.

A reader reports only that its ledger is written. Do not take its word for the reading: the gate checks it.

## 5. Run the gate

Run `{{SCRIPT:gate}} <run folder>/inventory.json <run folder>`. It prints `passed` with counts, or one line for each refusal as `<area id>: <what is missing>`.

- A line that says a finding has no verdict is expected at this point, since the verdicts come next.
- Any other line names a gap in one reader's ledger: a run of lines not read, an item without an answer, a quotation that the area does not hold. Send the line to a new reader of that area, as the worker of the reader tier, with the same brief and the line, and have it complete its ledger. Run the gate again.
- When the same area is refused after two such rounds, stop and report the area as not read, with the refusal lines. Never write a pass that the gate did not print.

## 6. Check the findings

When no reader found a problem, skip to step 7.

Otherwise start one second reader, as the worker of the verifier tier. Its brief holds the path of the inventory, the run folder, the standards, and this job: for each finding in each `<area id>.json`, read the files the finding names, judge whether the quotation shows a real problem, and give a verdict, `kept` or `dropped`, with a reason. It writes `verdicts.json` in the run folder in this form, naming each finding as `<area id>/<finding id>`, and changes no other file:

```json
{"verdicts": [{"finding": "area-1/f1", "verdict": "kept", "reason": "why"}]}
```

## 7. Run the gate again

Run the gate as in step 5, and handle each refusal as step 5 says. A finding that still has no verdict goes back to the second reader. The report is allowed only when the gate prints `passed`.

## 8. Report

Report, in this order:

1. The engine folder audited, and the number of areas.
2. The scripted lines, as printed, or that there were none.
3. The findings that the second reader kept: for each, the file, the quotation, the rule it breaks, the summary, and the reason for the verdict. Say how many were dropped.
4. The gate's last line.
5. That each fix is the owner's to decide, and that the audit changed nothing.

## 9. Apply the fixes the owner accepts

Apply nothing without the owner's word. For the findings that the owner accepts, write each fix into a fixes file as a file, an old text, its new text, the one test file that proves it, and its time limit in seconds, in the form `{"fixes": [{"file", "old", "new", "proof_test", "proof_seconds"}]}`, with paths relative to the engine folder. Apply them with `{{SCRIPT:fixes}} <fixes file> --root <engine folder>`. It applies a fix only where the old text occurs once in its file, proves each fix by its test file, puts back each fix whose proof fails, and prints what it did for each. Report each fix it refused or put back, and leave it to the owner.

When a fix changes the form of a module's options or content-types, the engine needs a new version and a changelog entry, as `engine-standards` says in *Versions and the changelog*.
