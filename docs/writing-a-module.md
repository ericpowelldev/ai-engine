# Writing a module

How an architect creates a module of their own and fills it, from its first content to its wiring for one brand. `modules.md` describes every part of a module, and this document goes through them in the order a module usually grows. `examples/process-folder/modules/` holds two filled-in modules to compare with.

## 1. Create it

The engine creates a module from its template:

```
"<engine>/baseline/scripts/run.sh" create-module --folder <folder> [--name <name>] [--profile <profile folder>]
```

- `--folder` is a new or empty folder whose parent exists. In the process folder, that is `modules/<name>/`, and a project's own module is the project's `.module/` (`project-profiles.md`).
- `--name` is the module's name, lowercase letters and digits joined by single hyphens. Without it, the folder's name.
- `--profile` adds an entry for the module, with its name and its path relative to the profile's folder, to that profile's `load-order.json`.

The new module has a `module.json` with its name, the engine's version from `version.json`, and empty `options`, `content_types`, and `scripts`; a `README.md` and a `MAINTENANCE.md` whose sections each say what to write; an `audit/items.json` with no items; and the empty folders `content/`, `procedures/`, and `wiring/shared/`. A folder that the module never uses can be deleted. The stock module `module-creation` holds a procedure that settles these values with the architect and makes the call.

## 2. Add content

Content goes into `content/<content-type>/`, one folder per content-type, in the form that the module handling the content-type reads. The README of each `content-type-<type>` stock module describes its form. For example, instructions that every session of the module carries:

```
seed-library/
└── content/
    └── instructions/
        └── seed-library.md
```

A module that needs a content-type of its own declares it in `content_types` of its `module.json`, with a validator (`modules.md`). A validator is a Python file with `validate(path, limits)`, which gives the entries of one item and the problems found in it (`../baseline/docs/content.md`).

A text of the module can hold the placeholders and markers that the stock module `content-placeholders` fills and removes, such as an env of the profile, the line that starts one of the module's scripts, or a stretch kept only for one value of one of its options. Its README lists them.

## 3. Add a procedure

A procedure is a markdown document in `procedures/`, named after the procedure, with a frontmatter of `name`, `description`, `started_by`, and optionally `input`, then its steps (`modules.md`). It needs no code: every brand's wiring writes it in that agent's form.

## 4. Add a script with its test

A script is a Python or a Bash file in `utils/<topic>/`, named in `scripts` of `module.json`:

```json
"scripts": { "catalogue": "utils/catalogue/list.sh" }
```

It starts through the engine's entry script, as `run.sh run <entry name> catalogue [arguments...]`, and a procedure states that line with the placeholder `{{SCRIPT:catalogue}}`, which is filled with the right line for the wired folder. A Python script imports the baseline and the engine's library (`library.md`) with the engine's root on the path, and reads its session, its module's settings, and its places through the functions of `baseline/scripts/script_session.py` (`../baseline/docs/scripts.md`). It finds its own module by its entry name, which the runner gives it.

Its test sits in the module's `__tests__/` folder, in `__tests__/utils/<topic>/test_<file>.py`, written with Python's `unittest`, with any fixtures in the module's `__fixtures__/` folder, in the same structure. A test writes only into a temporary folder. The engine's `MAINTENANCE.md` says how one test file runs.

## 5. Add a connector

A connector is a function in `wiring/shared/connectors.py` that receives the context of a wiring and runs in one phase (`contributions-and-wiring.md`). The file lists its connectors by phase. A connector that hands a part for the orientation report, in the form of `lib/forms/`:

```python
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_text_part


def hand_swap_day_part(context) -> None:
    """Hand the part of the orientation report that reminds a session of the swap day's order."""
    context.handoffs.hand(ORIENTATION_REPORT_PART, build_text_part("swap day", "Set up one table per plant family."))


HAND = [hand_swap_day_part]
```

The context holds the module's resolved settings in `context.options`, so a connector follows the profile's settings of its module. A connector adds a wiring issue with `context.issues.add(<source>, <message>)`, naming its module as `module <entry name>` (`../baseline/docs/issues.md`).

### Handing and reading a form

A connector hands a value under a form's name in the hand phase, built with the function of that form's file in `lib/forms/`. A value meant for a reader that may be absent is handed as an offer, with `offer=True`. A connector that reads a form runs in the read phase or later, and takes every value handed under the form's name that is in its form with `handed_forms` of `lib/forms/handed.py`:

```python
from lib.forms.handed import handed_forms
from lib.forms.status_line_part import STATUS_LINE_PART, status_line_part_problem


def read_status_parts(context) -> None:
    parts, problems = handed_forms(context.handoffs, STATUS_LINE_PART, status_line_part_problem)
    for problem in problems:
        context.issues.add(f"handoff {STATUS_LINE_PART}", problem)


READ = [read_status_parts]
```

`lib/forms/forms.md` describes each form. Neither module names the other: a module that reads a form takes what any loaded module hands under it.

### A module's own files in the wired folder

What no contribution carries, a module writes into the wired folder itself, through `context.writer.write(<path>, <text>)`, with a path relative to the wired folder. A folder named after the module's entry name, `context.module`, keeps the files of two modules apart:

```python
context.writer.write(f"{context.module}/catalogue.json", text)
```

A script of the module then finds that file in the session's wired folder, by its entry name. The writer keeps every write inside the wired folder and never writes over a file that the wiring did not write (`contributions-and-wiring.md`). A file that the module writes for every brand is written from `wiring/shared/`.

## 6. Write its documents

- **`README.md`:** what the module is and what it brings, one line for each folder and file directly beneath it, its options, its scripts, its procedures, and the forms it hands and reads. The template's sections each say what to write.
- **`MAINTENANCE.md`:** its tests and what each proves, the files that it generates, the forms that other modules rely on, and which parts of the engine's maintenance apply to it.
- **`docs/`:** optional, one document per concept, for what the README does not carry: how a part works, and how an architect uses it.
- **`audit/items.json`:** what an audit of the module checks, a list of items, each with a `name`, a `question`, and the `evidence` that answers it. The maintenance modules read it (`stock-modules.md`). A module with no items keeps an empty list or no file.

## 7. Add wiring for one brand

A feature that needs one brand's form goes in `wiring/<brand>/`, a folder named after that brand. Its `connectors.py` runs only when that brand is wired, after the module's `wiring/shared/` connectors of the same phase, and may import from `..shared`. It may also hold a settings document, `wiring/<brand>/settings.json`, in that agent's own words, which the stock module `content-type-settings` hands to that agent's settings (its README gives the form). A script path with `{brand}` starts the file of the session's brand (`modules.md`).

Everything about the brand stays inside this folder: the rest of the module names no brand. `wiring/<brand>/README.md` documents the module's wiring for that brand: what it writes, and each of the brand's own handoffs that it hands or reads. `brands.md` gives what a brand's wiring does, and what wiring a module for another brand takes.

## 8. Wire it in a profile

A profile loads the module by an entry in its `load-order.json` with a name and the path of the module's folder (`load-order-and-settings.md`), which `create-module --profile` adds. A setting of one of its options goes under `modules.<entry name>` of the profile's `module-config.json`. The next wiring of the profile brings the module: the next start of its launcher, or a call of `wire`:

```
"<engine>/baseline/scripts/run.sh" wire --profile <profile folder> --brand <brand>
```

`wire` prints each change to the wired folder and each wiring issue, and the script `load-order` shows where the module sits in the load order (`load-order-and-settings.md`).
