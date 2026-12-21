# project-atlas

Atlases: an atlas is a project folder where the records of a project are tracked, with a map that says where each type of record is stored. A folder is an atlas when its own profile, in `.profile/`, names a project in the settings of this module. A launcher started in the atlas lays that profile over the profile it launches, so the atlas's map and project are in effect there. An atlas has a module of its own, in `.module/`, only when one is wanted.

- `module.json` declares the module, its options, and its script.
- `procedures/` holds the module's procedures.
- `utils/` holds the code of the module's script and the files it works from.
- `wiring/shared/` holds the wiring of the module for any brand.
- `content/` holds the module's amendments.
- `docs/` explains the records of an atlas, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it sets |
|---|---|
| `project` | The project that an atlas tracks. `create` writes it into the atlas's profile |
| `statuses` | The statuses of a task, in order. A new task gets the first, and the tasks with the first are next |
| `records` | The map: one entry per type of record, with `store` `local` and a `path` in the atlas, or `store` `outside` with `where`, `form`, and an optional `tooling` written as `<entry name>/<script name>` |

The defaults are in `module.json`. An atlas sets its own values in `.profile/module-config.json`, which is merged last over the launched profile's settings.

## Scripts

`atlas` starts through the engine's entry script, as `run.sh run [--profile <folder>] <entry name> atlas <action> [arguments]`. It works under the session's profile, which the entry script's `--profile` sets, with the atlas's own profile laid over it. The atlas is the folder `--atlas` names, else the nearest atlas at or above the working folder.

| Action | What it does |
|---|---|
| `create <name> --folder <parent> [--project <text>] [--module]` | Creates a new atlas folder with its profile, its entry documents, its log, the places of its local records, and with `--module` a module of its own from the engine's template. It adds the atlas's profile to the engine's known profiles |
| `task add <name> [--in <epic>] [--epic] [--goal <text>] [--scope <text>]` | Adds a task with its card, or an epic, named in lowercase kebab case |
| `task move <task> [--to <epic>]` | Moves a task or an epic into an epic, or to the top |
| `status <task> <status>` | Writes a status on a task's card |
| `log <text>` | Appends a dated entry to the log |
| `show` | Prints the project, the number of tasks in each status, the tasks that are next, and where the outside records are |
| `verify` | Checks the map, each tooling, the entry documents, the tasks, and the generated task list |
| `orientation <folder>` | Prints the status of the folder when it is an atlas, and nothing otherwise |

A task action on a type that the map stores outside goes to the type's tooling, a script of a loaded module, with the same action and arguments and the atlas's folder in `--atlas`. The script exits with `REFUSAL_EXIT_CODE` when it refuses, `PROBLEMS_EXIT_CODE` when a verification finds problems or a tooling fails, and `LACKS_EXIT_CODE` when an outside type has no tooling or its tooling lacks the action, all constants of `utils/atlas/atlas.py`.

## Procedures

- `create-atlas`, which the architect starts, creates an atlas.
- `atlas-tasks`, `atlas-log`, and `atlas-map` cover the work in an atlas: its tasks, its log, and its map.

## Forms handed and read

### The part `atlas` of the orientation report

The shared wiring hands, for any brand, the part `atlas` of the orientation report: the script run on the folder the session starts in, which prints the atlas's status there and nothing in any other folder.

### The amendment of `wrap`

The file `content/amendments/wrap.md` adds to the part `Records` of a procedure named `wrap` what a wrap cannot know about an atlas: each type of record goes to the place that the map gives it, tasks and the log go through the atlas script and never by editing the generated task list, and a type stored outside goes through its `tooling`. A module that handles the content type `amendments` applies it.

When no loaded module brings a procedure named `wrap`, the wiring reports the amendment as an issue of an absent target, and nothing is added. When no loaded module handles the content type `amendments`, the wiring reports the content as ignored, and nothing is added: a wrap writes each record where the project's own content names it.
