# The gate

The gate is what proves the judged part of an audit. The script `gate` reads a run folder that `prepare` made, checks what the readers wrote, keeps the verdicts that it accepts, and prints what the run still needs. The checks of a ledger and of a second reader's answers are in `features/audits/evidence/ledgers.py`, and the run is in `features/audits/gate_run.py`. `audit-run.md` gives the form of a ledger and of the answers.

This document is for the maintainer. No reader is pointed to it, since it says how a reader is tested.

## The files of a run

| File | Written by | What it holds |
|---|---|---|
| `inventory.json` | `prepare` | The packs with their items and pieces, and what the gate needs to keep verdicts |
| `<pack>.md` | `prepare` | The pack as its reader gets it |
| `<pack>.json` | The reader of the pack | The ledger |
| `refused/<pack>-<number>.json` | `gate` | A ledger that it refused |
| `second-<number>.md` | `gate` | Breaks that wait for a second reader |
| `second-<number>.json` | The second reader | The answers |
| `report.md` | `gate` | The report, once nothing is left to do |

## Planted pieces

Each pack holds pieces that were invented for it: for each planted pair of its items (`audit/planted.json` of the module that brings the item, in the form of `lib/forms/audit_planted.py`), one that breaks the item and one that keeps it. They are ordered and shown like the others, and nothing in the pack or the inventory tells them apart. So a reader who holds everything, flags everything, or skips pieces judges one of them wrong. An item with no pair proves nothing about its reader, and the report lists it.

- **Paths.** A planted path is one of a module. In a target with several places that hold the folders of a module, as the engine has, it is shown in the one that has most of its folders. The two pieces of a pair that name one path are shown at two.
- **Lines.** A planted text may say its own places. One that does not starts at the first line where the pieces of its pack are whole files, and else at a line fixed by its hash.
- **Never in the open.** The briefs of both readers keep them out of each `audit/` folder, where the pairs are, and nothing told to a reader says that a pack holds such pieces. A break on a planted piece reaches neither the kept verdicts, the second reader, nor the report. The gate only says that the judgments of a pack are not reliable, and never on which piece or question. Once the run is over, the report names the items on which refused ledgers were wrong.

## The checks of a ledger

- **Every piece and every question.** `pieces` names each piece of the pack and `questions` each question, by their numbers, and neither names another. No name comes twice in one object.
- **The marks.** Each piece has the marks that the pack shows after its text, one for each stretch of `MARK_CHARS` characters (`features/audits/evidence/pieces.py`). They are found only by reading the pack, down to its end.
- **The evidence of a break.** The quote stands in the text that the pack shows for that piece, or in the lines of the places that the piece names, as their files have them when the gate runs. White space may differ. The lines that the pack itself adds do not count. A quote under `LEAST_QUOTE_CHARS` is a whole line. The reason has at least `LEAST_REASON_WORDS` words, and is not the quote.
- **The planted pieces.** Each is judged right on the item that it was planted for. What a reader says of it on another item counts for nothing.

`gate <run folder> --form <pack>` makes all of these checks but the last, for the reader who wrote the ledger.

A refused ledger is moved to `refused/`, so that the next reader cannot copy it, and a new reader reads the pack. After `MOST_READINGS` refused readings, the pack is not read. So is a pack whose planted pairs changed since the run was prepared, since the gate can no longer tell them from the others.

## The second reader

The breaks of the packs that passed are written into `second-<number>.md`, each file up to the option `audits.pack_chars`. A break has an id of its pack and a hash, which stays the same while the break does. An answer settles its break when it names the verdict `kept` or `dropped` and a reason that is neither the first reader's nor the same as another answer's in the file. Each break that is not settled is handed out again in a new file.

## What is kept

Each verdict of a pack that passed is kept at once, in the module's data folder of the profile (`features/audits/verdict_store.py`), so that a refused pack costs only itself. It is kept under the piece's hash, the item with its question and its evidence, and the tier that judged, and counts until one of them changes. An item whose reader opens more than the piece says so in `opens` (`lib/forms/forms.md`), and its verdict is also kept under a hash of what that leads to from the piece (`features/audits/evidence/openings.py`), so that a change there asks that item again and no other. A break that was kept shows in later reports as still open for as long as its verdict counts. A verdict with a break is kept once every break of it is settled. A run of every pack that passed whole also records the state of the target's functions, by which a later run knows what changed. The verdicts of a run with `--items` are kept apart.

The file of verdicts is read and written under a lock, so of two runs at once neither loses a verdict. A verdict that is not in the form is left out, and then no state of the functions counts, so each changed function is read again. A file that cannot be read as an object is moved aside, to a free name beside it that says it was unreadable, and `prepare` and `gate` say so in one line.

A run folder is named for its target. Once a run is over, the gate removes the older finished runs of the same target beside it, and the latest stay, as many as the option `audits.kept_runs` says, this run among them. A run without a report is not finished, so it stays. The verdicts are kept outside the run folders, so a later run loses nothing.

## What it prints

One line for each thing that is left: `read`, `check`, `not usable` for an answer that settles nothing, and `not read` for a pack that is given up. When no pack waits for a reader and no break for an answer, it writes the report and prints `passed`, or `incomplete` when a pack was not read, with the counts, and then the path of the report. It gives 0 for a run that passed, `FAILURE_EXIT_CODE` for any other, and `USAGE_EXIT_CODE` for a folder with no usable inventory, both of `baseline/features/entry/script_output.py`.
