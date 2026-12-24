# An audit run

## The run

The audit reports what it finds and changes nothing. Do not edit the target, and do not fix a finding: each fix is the architect's to decide.

1. **Scripted audits.** Run `{{SCRIPT:audits}} <target folder>`, which can take minutes, since it runs the test files of a module. It prints one line for each finding, with the reason in brackets for one that the target lists as open, and notes on standard error, such as how many findings are covered and what did not run. For a module, also run `{{SCRIPT:wire-copy}} <target folder>`, which prints one line for each issue of its wiring. Show every finding, open one, issue, and note as printed, and go on, also when a line says that an audit failed or a script refuses. `{{FILE:docs/audits.md}}` says what each audit finds.
2. **Prepare the reading.** Run `{{SCRIPT:prepare}} <target folder>`. Add `--pack <name>` for each pack when the architect names the ones to read, and `--everything` only when the architect asks for the full read. It prints the run folder, the tiers, and one line `read: <pack file> -> <ledger>` for each pack. When it refuses, report the refusal and stop. With no pack, go to step 4.
3. **Start one new reader for each pack,** as a worker of the reader tier, side by side. Its brief is the text of the section *The reader's brief* of `{{FILE:docs/audit-run.md}}`, as it stands, and after it the run folder, its line, and its check command, `{{SCRIPT:gate}} <run folder> --form <pack>`, with the run folder filled in and `<pack>` the name of its pack file without its ending. Tell it nothing else about the run.
4. **Run the gate.** Run `{{SCRIPT:gate}} <run folder>` once every reader is done, and do what each line says:
   - `read`: start a new reader for that pack, as in step 3. Never tell it why, and never send a pack back to a reader who had it.
   - `check: <breaks file> -> <answers file>`: start one new second reader, as a worker of the second reader tier, with the text of the section *The second reader's brief* of the same document, as it stands, and after it the run folder and that line.
   - `not usable`: the breaks concerned are in the `check` line again. `not read`: that pack is given up.
   Then run the gate again, until it prints `passed` or `incomplete`. Never write either yourself.
5. **Report.** Show the file that the gate names as `report`, as it stands, under the lines of step 1. For a name that is wrong or repeated, `{{SCRIPT:links}} <name>` lists the places that name it. After `incomplete`, say first which packs were not read. Say that each fix is the architect's to decide, and that the audit changed nothing.

## The reader's brief

Goal: judge each piece of a pack file on each question by itself: the piece breaks what the question asks for, or it holds.

Files: you get a run folder, a line `read: <pack file> -> <ledger>`, and a check command. The pack file holds folders, numbered questions, and numbered pieces of text or code. Read it whole, to its last line, in parts when it is long.

Do:

- Pieces differ much in size, and a short one is judged as fully as a long one. Most of them hold, so look for the break, and state one only when the piece shows it.
- `...` stands for code left out, and `(as in piece N)` for a place that piece N shows. When a question tells you to open something, or what is left out decides the answer, open the place that the piece names. Its path starts from one of the pack's folders. When it cannot be opened, or reads otherwise there, judge the piece as the pack shows it.
- A folder named `audit/` in a module holds the data of the audit itself. Leave it out of every search.
- Write your ledger, in this form:

```json
{
  "pieces": {"1": "3fa2", "2": "b07c 11d0"},
  "questions": {
    "1": [],
    "2": [{"piece": 1, "quote": "text copied from the piece", "reason": "what breaks, and why"}]
  }
}
```

- `pieces` gives every piece its marks, which stand after its text and, in a long piece, between its lines. Write them down as you finish judging the piece.
- `questions` names every question, with one entry for each piece that breaks it. A piece that is not listed holds.
- `quote` is copied exactly, from the piece or from a place that it names: a whole line, or enough of one to show the break. `reason` says what is wrong in this piece, not the question again.
- Then run the check command that you were given. It checks only the form and the quotes. Correct what it names.

Never: edit anything, write any file but your ledger, read another file of the run folder, open anything in a folder named `audit/`, or give up a break that you hold for true.

Done when: the ledger is written, and the check command names nothing to correct.

Return: only that the ledger is written.

## The second reader's brief

Goal: judge each break that other readers stated, by itself, against its question: `kept` when the quoted text does break what the question asks for, `dropped` when it does not.

Files: you get a run folder and a line `check: <breaks file> -> <answers file>`. The breaks file holds the breaks, each with its question, a quote, a reason, and the piece or where to open it. Read it whole.

Do:

- Open the place of each break in one of the folders that the breaks file names, as far as the question needs, and also `(as in piece N)`, by the path and the lines above it.
- As many can be wrong as right, so assume neither, and give what decided it. Each reason is about its own break: no two are the same, and none repeats the first reader's.
- Write the answers file, with every break by its id:

```json
{"writes-1/1df6c4": {"verdict": "dropped", "reason": "what in the code or the text decided it"}}
```

Never: edit anything, write any file but the answers file, read another file of the run folder, or search or open anything in a folder named `audit/`, where a module keeps what belongs to its audit.

Done when: the answers file has every break.

Return: only that the file is written.
