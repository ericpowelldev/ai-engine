# How the orientation report is made

Each wiring settles the report's parts and writes them to the parts file. The report is built from that file at the start of a session and by the script `report`: the part `issues` first, then each part of the file, chosen and cut as the file says.

## The parts file

The last connector of `features/orientation/wiring/shared/report_parts.py` writes the parts file, `report-parts.json` in the module's folder of the wired folder. Its form belongs to `features/orientation/parts_file.py`:

```json
{
  "part_chars": <whole number>,
  "parts": [<part>, <part>],
  "shown_parts": [<part name>],
  "total_chars": <whole number>
}
```

- `parts` holds each part handed in the form `orientation_report_part` of the engine's library, in the order handed, then the part `entry documents`. A part is a text, or a module's script with its arguments; `lib/forms/forms.md` gives the form.
- The part `entry documents` is a script part of this module's script `entry-documents`, whose arguments are each instruction file of a project handed under `instruction_files`, each once and in the order handed, then `README.md`. A value under `instruction_files` that is no object with a file name, or whose name holds a slash, is a wiring issue and is left out. The part's opening line asks the agent to read each document not yet in view before the first work that depends on the place.
- `shown_parts` is the module's option `orientation.shown_parts`, `part_chars` the limit `session_report.part`, and `total_chars` the limit `session_report.total`, as the profile's settings resolve them. A `shown_parts` of the wrong form is a wiring issue, and is written as an empty list (every part shows). A limit of the wrong kind is a wiring issue, and the value beneath it is written.

When the file is read, a part that is not in the form of a part is left out, a `shown_parts` that is no list of texts reads as an empty list, and a `part_chars` or `total_chars` that is missing or no whole number reads as zero. A file that is missing, cannot be read, or holds no list `parts` stops the report.

## The issues of the report

The report states the issues of the last wiring of the session's profile: those that the wiring's log of the wired folder holds. Every launch wires the profile before the session starts, so the log is that launch's. A logged issue without a text source and a text message is left out. Making the report wires nothing and writes nothing, so a resumed, cleared, or compacted session sees the issues of its launch.

A wired folder without a wiring's log that names a brand, or without a usable places file, stops the report.

The part `issues` lists each distinct issue once, as `- <source>: <message>`, in the order each first comes, under a line that asks the agent to mention them to the architect. With no issue, it is one line that says so. The texts are the constants of `features/orientation/report_text.py`.

## Script parts

Each script part runs at the moment the report is built, through the engine's entry script with `--wired` and the session's wired folder, by the module folder and the script that the part names. Its arguments are those of the part alone, and it reads the folder the session started in as its working folder. It runs in that folder when it exists, with no input, and with the session's environment, in which the wired folder, the brand, and the session's identifier are set to the session's. An identifier that is not valid is left out of the environment.

The part's text is the script's output. All the script parts together have the time `REPORT_BUDGET_SECONDS`, and each at most `SCRIPT_PART_TIMEOUT_SECONDS`, both of `features/orientation/start_report.py`. A script that runs out of time, does not start, or exits with a code other than zero gives in place of its output one line that says why, with the first line of its error output when there is one. A script that prints nothing gives an empty part.

## The printed report

The report opens with its header: the title, the line that names the working folder, and the fixed line that says what it is (the constants `REPORT_TITLE`, `WORKING_FOLDER_LINE`, and `WORKING_FOLDER_NOTE` of `features/orientation/report_text.py`). Each part follows under the heading `## <part name>`, in the order of the parts. A part shows when `shown_parts` is empty or names it. A part whose text is empty or only blank lines is left out.

Each part is cut to `part_chars`, and zero cuts nothing:

- A part over the limit is cut and ends with a notice that it was cut, the notice within the limit.
- The part `issues` is cut by whole issues: it keeps as many issues as fit with a notice that counts the issues left out and names the wiring's log of the wired folder, which lists all of them. When not even its opening line with that notice fits, it is cut as any part.

A whole report longer than `total_chars`, once its parts are cut, has one more line below its header that gives its size and the limit and asks the agent to tell the architect. Nothing more is cut, and zero adds no line.

## Starting the report

At the start of a session, the brand's action reads the folder and the session's identifier from the event's input, then builds and prints the report. The action prints no more than the brand takes from the output of that action: a longer report, or a longer line in its place, is cut and ends with a notice that it was cut, the notice within the limit.

| Start | The issues | When the report cannot be made |
|---|---|---|
| The brand's action at the start of a session | From the wiring's log | One line in place of the report, and the session starts |
| The script `report` of the skill `orient` | From the wiring's log | A message, and the exit code `FAILURE_EXIT_CODE` of `baseline/features/entry/script_output.py` |

The script `report` reads the session's wired folder from the variable of the wired folder that the engine sets in a session, and the session's identifier from the variable of the identifier when it is set. Without a wired folder it gives a message and the exit code `USAGE_EXIT_CODE` of the same file, since the engine did not start the session. The skill `orient` runs it with the working folder.
