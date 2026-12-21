---
name: audit-module
description: Audit one module: scripted audits first, then readers who read each area of the module in full, a second reader who checks their findings, and a gate that holds the report back until the reading is proven.
started_by: architect
input: the module to audit, as its folder
---

# Audit module

Audit one module that the architect names, against the engine. The audit reports what it finds and changes nothing: each fix is the architect's to make. Do not edit the audited module, and do not fix a finding.

The audit has two parts. The scripted part finds candidate problems mechanically. The judged part has readers read the module in full and answer questions about it, and a gate refuses the report until every file was read and every question answered with a quotation.

## 1. Gather

Take the module from the input, or ask for it: the folder that holds the module's `module.json`. Answer a folder that the scripts refuse with their refusal, and ask again.

Read the module's `README.md` and `MAINTENANCE.md`, and the `README.md` of each loaded module that handles a content-type whose place the module has a folder for under `content/`. Keep their paths: they hold the standards the module is judged by, and the readers read them first.

## 2. Run the scripted audits

Run `{{SCRIPT:audits}} <module>`. It prints one line for each finding, as `<audit>: <file>:<line>: <what it found>`, and prints nothing when the module is clean. It can take a minute, since it runs the module's test files one at a time. Keep every line as it is printed.

Each line is a candidate, and a person judges it. What each audit finds:

| Audit | Finds |
|---|---|
| `brand_words` | The name of a brand in a neutral part of the module, as the engine's library for audits lists the neutral parts, tests and fixtures left out. The brands are the folders of `wiring/` of the module and of every loaded module, read as names only, and the name of a brand's own module, `agent-<brand>`, is left out. A product word of a brand, as its agent module lists them, counts too |
| `code_form` | A Python or shell file of the module that does not open with a description, whose section separators are not in the standard form or whose labels are not the standard ones in their order, or a Python function that has no docstring of one physical line (test methods and special methods need none) |
| `dead_code` | A function of the module that no other line of the engine's code at the engine root, or of the module, names. Each line is a candidate that a person judges |
| `file_name_literals` | A file or folder name of the engine typed in code in place of its name in `baseline/file_names.py` |
| `layout` | A missing `module.json`, `README.md`, or `MAINTENANCE.md`; a file or folder at the module's root that no module has; a field of `module.json` that a module never has, and each problem the engine finds when it reads the declaration; a file directly in `wiring/`; a file directly in `utils/`; a topic of `utils/` that holds scripts and has no `__tests__/` folder at its root; an item of `audit/items.json` that is not in the form of an audit item; a `MAINTENANCE.md` that lacks a heading of the template's, and a `README.md` of a module with a `docs/` folder that lacks the template's line saying `docs/` holds one document per concept |
| `machine_paths` | The path of a home or user folder, and the host name of the machine that runs the audit, in any text file of the module, fixtures included. Runs in every audit of a module |
| `markdown_fences` | A code fence of a Markdown document of the module that opens after indentation |
| `module_imports` | A file of the module that loads code of another module |
| `name_clashes` | A procedure or an entry of the module that another loaded module defines under the same name and of the same kind |
| `named_paths` | A path in backticks that a document names and that does not exist, relative to the document, its module, or the engine's root |
| `options_table` | A README whose generated table of options differs from the defaults of `module.json`. A README without the table's marker lines is not judged |
| `outside_places` | A line of code that reaches the home folder or a shell startup file; a person judges whether it writes there |
| `personal_data` | An address of mail outside the domains reserved for examples, a person's name after an author label or in an author key, and a user name or an account name in a remote address, in any text file of the module, fixtures included. Runs in every audit of a module |
| `python_commands` | A document of the module that tells the reader to run `python`, which a machine may lack, and names no other way to start Python |
| `references` | An include that names no document of the module or no heading in it, or leads outside the module; a script that the module's `module.json` does not list; a util that names no file under the module's `utils/`, or leads outside it; a procedure link that names no procedure and no entry of any loaded module or of the module; a `see` that names no entry; and an env that the profile lacks or that is a secret. Only the texts of `content/` and `procedures/` are read, and a placeholder inside a code fence is literal text |
| `repeated_functions` | A function of the module whose body is the same as a function of another file of the module or of the engine's `baseline/` and `lib/`, tests and fixtures left out |
| `repeated_lines` | A long line that appears in more than one place of the module's files, or also in a document of the engine or of another module, tests and fixtures left out |
| `tests` | A test file that fails or goes over the time limit of the option `test_timeout_seconds`. Each file runs alone, one at a time, with a temporary home folder |
| `unused_options` | An option of the module that no code of the module reads |
| `validity` | A wiring issue that names the module, found by a dry run of the wiring of a temporary profile that builds on the session's profile and loads the module, once for each brand of the profile. The dry run writes nothing |
| `wiring_tests` | A folder `wiring/<brand>/` of the module that has no test in the module's `__tests__/wiring/<brand>/`, and a script of a topic of the module's `utils/` that no test in the module's `__tests__/utils/<topic>/` names |
| `work_markers` | A marker of unfinished work, as a whole upper case word, in a file of the module |
| `writing` | An em-dash, in any text file of the module, fixtures included |

Run an audit again by itself with `--audit <name>`, which can be repeated. A line that reads `the audit failed` means the audit itself broke: report it, and go on. A line that says an audit needs the session's profile means the script ran outside a session: report it.

Then run `{{SCRIPT:wire-copy}} <module>`. It wires a copy of what the module is built on: a temporary profile that extends the session's profile and loads the module, wired for real for the session's brand in a temporary folder that it removes before it ends. It prints one line for each issue of that wiring, as `<source>: <message>`, and nothing when there is none. Keep every line as it is printed, beside the lines of the audits. When it refuses to run, report its refusal and go on.

## 3. Choose the tiers

Run `{{SCRIPT:settings}}`. It prints this module's settings in effect, one line each, as `<option> = <value>  [<file>]`. The lines `tiers.reader` and `tiers.verifier` each name a worker tier. A reader runs as a worker of the tier of `tiers.reader`, and the second reader as a worker of the tier of `tiers.verifier`. When the script refuses a tier, stop and report its refusal.

## 4. Split the module into areas

Run `{{SCRIPT:run-folder}}`. It prints the path of a new empty folder for this run. Call it the run folder.

Run `{{SCRIPT:inventory}} <module> --out <run folder>/inventory.json`. The inventory lists the module's files split into areas that one reader can read in full, and the audit items that judge the module. Each item is copied to every area.

- **The files** are the ones the scripted audits read (Markdown, JSON, Python, and shell files), tests included and fixtures and caches left out.
- **The areas** hold at most the option `area_chars` of characters each. A file that fits is never split. A larger file starts its own area and is split between lines, and a single line over the limit is an area of its own.
- **The items** are this module's own `audit/items.json`, which judge every module against the engine, then the module's own `audit/items.json`, then the `audit/items.json` of each loaded module that handles a content-type whose place the module has a folder for, each source once. Each item's id is `<source>:<name>`.

The inventory is one JSON object: the module's name as `module`, its `folder`, `area_chars`, and `areas`. Each area has an `id` (`area-1`, `area-2`, and so on), its `chars`, its `files` (a `path`, a `first_line`, a `last_line`, and `chars` for each run of lines; a file with no lines has a `last_line` of 0), and its `items` (`id`, `name`, `question`, `evidence`, `source`).

## 5. Read each area

Start one reader for each area of the inventory, as a worker of the reader tier, and run them at the same time. A reader sees nothing of this conversation, so its brief holds everything it needs:

- The area's id, the path of the inventory, and the path of the run folder, where it writes `<area id>.json`.
- The paths of the standards documents from step 1, to read first.
- The job: read every run of lines that the area lists, in full, never part of a file. Then answer every item of the area, as `answered` with one or more quotations copied exactly from the area's files, or as `not-in-area` with the reason, when the area holds nothing of the kind that the item asks about. Then list each problem found, with a file, a quotation that shows it, and a summary.
- The rule that a reader judges and never edits: it changes no file but its ledger.
- The form of the ledger:

```json
{
  "files_read": [{"path": "README.md", "first_line": 1, "last_line": 20}],
  "answers": [
    {"item": "<source>:<name>", "status": "answered", "evidence": ["a quote of the area"]},
    {"item": "<source>:<name>", "status": "not-in-area", "reason": "the area holds no entry of this kind"}
  ],
  "findings": [{"id": "f1", "summary": "what is wrong", "file": "docs/a.md", "quote": "text that shows it"}]
}
```

A reader reports only that its ledger is written. Do not take its word for the reading: the gate checks it.

## 6. Run the gate

Run `{{SCRIPT:gate}} <run folder>/inventory.json <run folder>`. It prints `passed` with counts, or one line for each refusal as `<area id>: <what is missing>`.

- A line that says a finding has no verdict is expected at this point, since the verdicts come next.
- Any other line names a gap in one reader's ledger: a run of lines not read, an item without an answer, a quotation that the area does not hold. Send the line to a new reader of that area, as a worker of the reader tier, with the same brief and the line, and have it complete its ledger. Run the gate again.
- When the same area is refused after two such rounds, stop and report the area as not read, with the refusal lines. Never write a pass that the gate did not print.

## 7. Check the findings

When no reader found a problem, there is nothing to check: skip to step 8.

Otherwise start one second reader, as a worker of the verifier tier. Its brief holds the path of the inventory, the run folder, the standards documents, and this job: for each finding in each `<area id>.json`, read the files the finding names, judge whether the quotation shows a real problem, and give a verdict, `kept` or `dropped`, with a reason. It writes `verdicts.json` in the run folder in this form, naming each finding as `<area id>/<finding id>`:

```json
{"verdicts": [{"finding": "area-1/f1", "verdict": "kept", "reason": "why"}]}
```

The second reader changes no file but `verdicts.json`.

## 8. Run the gate again

Run the gate as in step 6. Handle each refusal as step 6 says. A finding that still has no verdict goes back to the second reader. The report is allowed only when the gate prints `passed`.

## 9. Report

Report, in this order:

1. The module audited, and the number of areas.
2. The scripted lines of the audits and of `wire-copy`, as printed, or that there were none.
3. The findings that the second reader kept: for each, the file, the quotation, the summary, and the reason for the verdict. Say how many were dropped. For a finding about a name that is wrong or repeated, list the places that name it with `{{SCRIPT:links}} <name>`, which prints one line for each place in the loaded modules, as `<name>: <module>: <file>:<line>: <form>`.
4. The gate's last line.
5. That each fix is the architect's to make, and that the audit changed nothing.
