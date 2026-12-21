# The atlas script

The script `atlas` starts through the engine's entry script, as `engine.py run [--profile <folder>] engine:modules/project-atlas atlas <action> [arguments]`. It works under the session's profile, which the entry script's `--profile` sets, with the atlas's own profile laid over it. The atlas is the folder that `--atlas <folder>` names, else the working folder, and the script refuses when that folder is not an atlas.

| Action | What it does |
|---|---|
| `create --folder <atlas folder> --name <name> --project <project> [--module]` | Creates the atlas in its own folder, which is new or an existing empty folder whose parent exists: its profile with the name and the project, its entry documents, its log, the places of its local records, and with `--module` a module of its own from the engine's template. The folder, the name, and the project are all required. The name is a label, and no name is refused. It adds the atlas's profile to the engine's known profiles |
| `task add <name> [--in <epic>] [--epic] [--goal <text>] [--scope <text>]` | Adds a task with its card, or an epic, named in lowercase kebab case |
| `task move <task> [--to <epic>]` | Moves a task or an epic into an epic, or to the top |
| `status <task> <status>` | Writes a status on a task's card |
| `log <text>` | Appends a dated entry to the log |
| `show` | Prints the project, the number of tasks in each status, the tasks that are next, and where the outside records are |
| `verify` | Checks the map, each tooling, the entry documents, the tasks, and the generated task list |
| `orientation` | Prints the status of the working folder when it is an atlas, and nothing otherwise |

Every action but `create` and `orientation` takes `--atlas <folder>`. A task action on a type that the map stores outside goes to the type's tooling, with the same action and arguments and the atlas's folder in `--atlas`. The script exits with `REFUSAL_EXIT_CODE` when it refuses, `PROBLEMS_EXIT_CODE` when a verification finds problems or a tooling fails, and `LACKS_EXIT_CODE` when an outside type has no tooling or its tooling lacks the action, all constants of `utils/atlas/atlas.py`.
