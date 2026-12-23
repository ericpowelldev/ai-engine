# Writing a module

How an architect creates a module of their own and fills it, in the order a module usually grows. `modules.md` describes every part of a module. `examples/process-folder/modules/` holds two filled-in modules to compare with.

## 1. Create it

```
python3 "<engine>/engine.py" create-module --folder <folder> --name <name> [--profile <profile folder>]
```

- `--folder` is a new or empty folder whose parent exists. Required. In the process folder, that is `modules/<name>/`, and a project's own module is the project's `.module/` (`project-profiles.md`).
- `--name` is the module's label, written as `name` in its `module.json`. Required.
- `--profile` adds the module to that profile's `profile.json`: a short name made from the module's folder in `modules`, with its path, and the name at the end of `load_order`. A profile with no `load_order` gets `["...", "<name>"]`. A name that is taken is refused. The path is in the `engine:` form for a folder inside the engine, and otherwise relative to the profile's folder.

The new module has a `module.json` with its name and the engine's version (`modules.md` says what else it can state), a `README.md` and a `MAINTENANCE.md` to fill in, the empty folders `content/` and `features/`, and `audit/items.json` with no items. Add any other folder of `modules.md` when the module gets something for it. In a session, the skill `create-module` makes the call.

## 2. Add content

Content goes into `content/<type>/`, in the form that `content.md` and the documents of the handling module give. For example, instructions that every session has, and a skill:

```
seed-library/
└── content/
    ├── instructions/
    │   └── seed-library.md
    └── skills/
        └── seed-intake/
            └── README.md
```

A flow and a check are folders too, in the forms that `modules/flows/docs/forms.md` and `modules/checks/docs/checks.md` give.

None of this needs code: the stock module `engine-content` hands the instructions and the skill on, and every brand's wiring writes them in that agent's form. A module that needs a content-type of its own declares it in its `module.json`, with a validator (`modules.md`, *Content-types*). With `"on_demand": true` there, each entry is a skill, still with no more code.

## 3. Add a script with its test

`modules.md`, *Scripts*, says where a script sits and what it gets. One that only the skill `seed-intake` uses is `content/skills/seed-intake/scripts/list_catalogue.py`, and the skill states the line that starts it as `{{SCRIPT:list_catalogue}}`. One that several items share sits in `features/<feature>/scripts/` and is named in `module.json`:

```json
"scripts": { "catalogue": "features/catalogue/scripts/list.py" }
```

Its test sits in the module's `__tests__/`, in the script's own folder structure, as `test_<file>.py`, such as `__tests__/content/skills/seed-intake/scripts/test_list_catalogue.py`. It is written with Python's `unittest`, with any fixtures in `__fixtures__/` in the same structure, and writes only into a temporary folder. The engine's `MAINTENANCE.md` says how one test file runs. A test may use the engine's shared test helpers (`baseline/MAINTENANCE.md`).

## 4. Add a feature with a connector

List the feature in `features` of `module.json`, and put its code in `features/<feature>/`. A connector is a function in its `wiring/shared/connectors.py` that receives the context of a wiring and runs in one phase (`wiring.md`). This one hands a part for the orientation report:

```python
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_text_part


def hand_swap_day_part(context) -> None:
    """Hand the part of the orientation report that reminds a session of the swap day's order."""
    context.handoffs.hand(ORIENTATION_REPORT_PART, build_text_part("swap day", "Set up one table per plant family."))


HAND = [hand_swap_day_part]
```

**Settings.** The module's resolved settings are in `context.options`, in the shape of `options` in its `module.json`, grouped by feature where the module has several (`modules.md`, *Options*). Check them with `check_options` of `lib/options/settings_file.py`: a value of the wrong form takes its default from `context.option_defaults`, with a problem to add as a wiring issue.

### Reading a form

A connector that reads a form runs in the read phase or later, and takes every value that is in the form with `handed_forms` of `lib/forms/handed.py`:

```python
from lib.forms.handed import handed_forms
from lib.forms.status_line_part import STATUS_LINE_PART, status_line_part_problem


def read_status_parts(context) -> None:
    parts, problems = handed_forms(context.handoffs, STATUS_LINE_PART, status_line_part_problem)
    for problem in problems:
        context.issues.add(f"handoff {STATUS_LINE_PART}", problem)


READ = [read_status_parts]
```

### A module's own files in the wired folder

What no form carries, a module writes into the wired folder itself, in its own folder there (`wiring.md`, *The wired folder*), which keeps the files of two modules apart:

```python
path = context.places.wired_module_file(context.module_key, "catalogue.json")
context.writer.write(path, text)
```

A script of the module then finds that file in the folder that `script_wired_module_folder` gives (`modules.md`).

## 5. Write its documents

- **`README.md` and `MAINTENANCE.md`:** fill in each section of the template. `MAINTENANCE.md` at the engine's root states the parts.
- **`docs/`:** one document per concept, named in lowercase with hyphens, each starting with `# <Concept>`: how a part works, its scripts, the forms it hands and reads that `MAINTENANCE.md` does not state, and how an architect uses it.
- **`audit/items.json`:** what an audit of the module checks beyond what every module is judged for, in the form of `lib/forms/forms.md`. The stock module `engine-maintenance` reads it, and its `docs/register.md` says how to add an item, its planted pieces, and an exception. A module with no items has an empty list or no file.

## 6. Add wiring for one brand

What needs one brand's form goes into the feature's `wiring/<brand>/`, and settings of the brand's agent into `content/settings/<brand>.json`. The rest of the module names no brand. `brands.md`, *Adding wiring for a brand to a module*, gives what such a folder has.

## 7. Wire it in a profile

A profile loads the module by naming its folder in `modules` and listing the name in `load_order`, which `create-module --profile` does, and sets its options and features in `configuration` (`load-order-and-settings.md`). List in `envs` of `module.json` each env that the module's texts name. The next start of the profile's launcher brings the module, and so does `engine.py wire`, which prints each change and each wiring issue (`profiles.md`). `engine.py load-order` shows where the module sits and which of its settings are in effect.
