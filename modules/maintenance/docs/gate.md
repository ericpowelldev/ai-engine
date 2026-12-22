# The gate

The gate is what proves the judged part of an audit. The script `gate` reads the inventory of a run and the ledger folder of that run, and checks that every area was read in full, every audit item is answered with evidence the area holds, and every finding has the second reader's verdict. The checks are the engine's library's, in `lib/audits/gate.py`. `audit-run.md` gives the forms of a ledger and of `verdicts.json`.

## The files it reads

- **The inventory:** `inventory.json` of the run folder, as `prepare` or `inventory` wrote it, or the file of `--inventory`. It must be a JSON object with a `folder` and a list of `areas`. The folder is what is audited, a module or the engine, and the gate reads each area's runs of lines from it as they are when the gate runs.
- **The ledger folder:** one ledger per area, named `<area id>.json`, and one `verdicts.json`. It is the run folder, or the folder of `--ledgers`.

An inventory that cannot be read or has no folder or areas, and a ledger folder that is missing, stop the gate before any check, with the reason on standard error and the exit code `USAGE_EXIT_CODE` of `baseline/features/entry/script_output.py`.

## The checks of one area

An area whose ledger is missing, or is no JSON object, is refused as having no ledger, and its other checks are not made.

- **Reading in full.** Every entry of `files_read` must have a `path` that is a text and a `first_line` and a `last_line` that are whole numbers above zero, the last at or after the first. Every run of lines that the area lists must be covered by the entries of its file together: several entries may share one run, and lines past the area's last line of a file count as nothing. An entry that is not valid covers nothing.
- **Answers.** Every item of the area has one answer, found by its `item`, which is the item's `id`. An answer with the status `answered` has one or more quotes in `evidence`, and each quote is in the text of the area. An answer with the status `not-in-area` has a `reason`. Any other status is refused, and so is an answer whose `item` names no item of the area.
- **Findings.** Every finding has an `id`, a `summary`, a `file`, and a `quote`, each a text with something in it, and the quote is in the text of the area. Each finding has a verdict in `verdicts.json` under `<area id>/<finding id>`, which is `kept` or `dropped` with a `reason`.

A quote is matched against the text of the area's runs of lines, joined, with every run of white space taken as one space on both sides. A quote may so cross a line break, and need not match the indentation.

## Across the areas

A verdict whose `finding` names no finding of any ledger is refused. A `verdicts.json` that is missing or malformed reads as no verdicts, so each finding is refused as having none.

## What it prints

One line per refusal, each starting with the area's id or with `verdicts`, and the exit code `FAILURE_EXIT_CODE` of the same file. With no refusal, one line, `passed`, with the number of areas, the number of answers, and the number of findings kept, and exit 0. In an audit run, the report is written only after that line.
