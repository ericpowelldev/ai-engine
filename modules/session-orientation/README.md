# session-orientation

The orientation report at the start of a session, and the procedure `orient` that prints it again on demand.

- `module.json` declares the module, its options, and its scripts.
- `procedures/` holds the module's procedures.
- `utils/` holds the neutral code of the report and the code of the module's scripts.
- `wiring/shared/` writes the parts file of the wired folder from the handed parts and the options.
- `wiring/<brand>/`, one folder per supported brand, holds the action at the start of a session in that agent's form, hands it to that brand's settings file, and names that brand's instruction file of a project. Its `README.md` documents that brand's wiring.
- `docs/` explains the report's parts, the steps at the start of a session, and how the report is made, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it sets |
|---|---|
| `shown_parts` | The names of the parts that show, in the order of the parts. An empty list shows every part |
| `part_chars` | The size limit of a part in characters. A part over it is cut and ends with a notice. The part `issues` is cut by whole issues and names the wiring's log, which lists all of them. Zero cuts nothing |

## Scripts

Each starts through the engine's entry script, as `run.sh run <entry name> <script> [arguments]`.

| Script | What it does |
|---|---|
| `report [<folder>]` | In a session, wires the session's profile again and prints the report for the folder, else the current folder |
| `entry-documents <file name>... <folder>` | Prints the part `entry documents` for the folder |
| `session-start <wired folder>` | The action at the start of a session, in the agent's own form |

## Procedures

- `orient` prints the orientation report, or prints it again.

## Forms handed and read

- It hands the part `entry documents` of the report: a script that lists the entry documents that exist at the root of the folder the session started in, which are the `README.md` and each instruction file that a brand's wiring names.
- It reads every part handed in the form `orientation_report_part` of the engine's library. A value that is not in the form is a wiring issue and is left out.
- Its brand wiring hands each instruction file of a project under the handoff `instruction_files`, as `{"name": <file name>}`, which its shared wiring reads.
