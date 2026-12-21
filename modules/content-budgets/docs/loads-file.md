# The loads file

The loads file holds every load that the last phase of a wiring judged, so that the script `loads` can print them in a session without wiring again. The connector of the last phase writes it through the wiring's writer, in the wired folder being written. A wiring that measured no load writes the file with an empty list of loads.

## Where it is

The file sits in the wired folder, under the folder named after the module's key. `utils/loads/loads_file.py` names its path (`loads_path`) and reads it (`read_loads`). The script finds the module's key from the session it runs in, so it reads the loads file of the module it was started for.

## Its form

A JSON object with three keys:

| Key | What it holds |
|---|---|
| `headroom_percent` | The headroom that the judgment used, from the option of the same name |
| `loads` | Each measured load, in the order the wiring measured them |
| `always_on_totals` | For each file that holds always-on text, the sum of its pieces |

Each item of `loads`:

| Key | What it holds |
|---|---|
| `path` | The written file, relative to the wired folder |
| `module` | The key of the module that brought the load's text |
| `module_folder` | The absolute folder of that module, empty when it is not loaded |
| `module_label` | The label of that module, or `null` when it has none |
| `content_type` | The load's content-type, `procedures` for a procedure, `always_on` for a piece of the always-on text that states none |
| `part` | The part of the load: `always_on`, `description`, or `body` |
| `chars` | Its size in characters |
| `limit` | The limit that applies to it, or `null` for a piece of the always-on text whose content-type sets no limit of its own |
| `exempt` | Whether it is the body of a procedure named in `exempt_procedures` |
| `over` | Whether it is larger than its limit less the headroom, and not exempt |

Each item of `always_on_totals` has `path`, `chars`, `limit` (the general `always_on_chars` of `load_limits`), and `over`.

The script reads a file only when it is a JSON object with the lists `loads` and `always_on_totals`; any other file is unreadable to it. Its estimate of tokens divides the characters by the constant `CHARS_PER_TOKEN` of `utils/loads/print_loads.py`, rounded up.

## What a wiring issue says

Each load over its limit is one wiring issue of the module, naming its part, its content-type, its module, its file, its size, its limit, the headroom, and the size from which it is reported. Each file whose always-on text is over is one issue of the same kind. With the general always-on limit skipped, the list `always_on_totals` is empty.
