# The scripts

The baseline's scripts are the commands that an architect, a launcher, and a session run. Each is a Python file of `baseline/scripts/`, started through one entry script by a word.

## The entry script

```
python3 "<engine>/engine.py" <word> [arguments...]
```

`engine.py` sits at the engine's root and runs from any folder, with the Python that starts it. It:

1. refuses a Python older than `MINIMUM_PYTHON_VERSION` of `baseline/scripts/python_version.py`, with one line that names both versions. It reads that file by its path before it imports any part of the engine, so `engine.py` and that file hold no syntax that an older Python cannot read.
2. puts the engine's root first on the import path.
3. checks the word against `SCRIPT_WORDS`. With no word, or a word it does not know, it prints the words on standard error and exits with `START_FAILURE_EXIT_CODE`.
4. turns each hyphen of the word into an underscore and runs `main` of the module `baseline.scripts.<word>` with every argument after the word, as it is. The script's result is the exit code.

The engine's root is the folder of `engine.py` as it was started, with links kept as they are, so an engine root made of links stays that root.

## Exit codes and output

`baseline/scripts/script_output.py` states the exit codes that the engine's scripts share, and `say`, which prints one line on standard error named by its script, so that standard output holds only a script's result.

| Constant | What it means |
|---|---|
| `FAILURE_EXIT_CODE` | The script could not do its work |
| `USAGE_EXIT_CODE` | The script refused the call. A caller can read it as the script's deliberate answer, such as a block |
| `START_FAILURE_EXIT_CODE` | The entry script or `run` could not find or start a script |

`START_FAILURE_EXIT_CODE` is its own code so that `USAGE_EXIT_CODE` always comes from a script itself, never from a script that did not start. A script that Python's argument parser refuses exits as that parser does on unusable arguments; `run` is the exception, below. A profile that cannot be read is a failure, `FAILURE_EXIT_CODE`, in every call.

## The words

### `wire`

```
engine.py wire --profile <folder> --brand <brand> [--project-profile <folder>] [--dry-run]
```

Wires one profile for one brand, with a project's profile laid over it when given (`connectors.md`). Without `--dry-run`, it then adds the profile to the known profiles and writes its launchers for every brand it lists (`launching.md`). For a listed brand other than the one wired, the launcher uses the launch facts that the last wiring of the profile's own wired folder for that brand left.

It prints `wired folder: <folder>`, one line per change (`<action> <path>`, the path relative to the wired folder), and one line per wiring issue (`issue: <source>: <message>`), then one `launcher for <brand>: <name>` line per launcher. A dry run writes nothing and says so on standard error. It exits with `FAILURE_EXIT_CODE` when no home folder is known, when the profile cannot be read, or when the wiring raises: a brand that cannot name a wired folder, or an unusable version file of the engine. Wiring issues never change the exit code.

### `unwire`

```
engine.py unwire --profile <folder> [--brand <brand>]
engine.py unwire --all
```

With `--profile`, it removes the profile's wired folders, its own and each project's, and its launchers, only those of one brand when `--brand` names it. With `--all`, it removes the wired folders of every known profile and every launcher, then removes the record when nothing is left in it and the launcher folder when it is empty, so that the engine's `.local/` holds only the list of known profiles. `wired-folder.md` gives how one wired folder is unwired.

It prints `removed <path>` per path and `issue: <source>: <message>` per wiring issue, and other lines on standard error. It exits with `FAILURE_EXIT_CODE` when the folder is no folder, the brand is no brand's name, or a wiring issue is left.

### `launch`

```
engine.py launch --profile <folder> --brand <brand> --program <program> -- [the agent's own arguments...]
```

The call that a launcher makes. `--program` names the program that starts the brand's agent, as the launch facts named it when the launcher was written. It picks up a project's profile, wires, sets the session's variables, and starts the brand's agent (`launching.md`). The arguments after `--` go to the agent. It exits with `FAILURE_EXIT_CODE` when the folder is no profile or the program cannot be started. Where the platform allows, the agent replaces the launch's process; on Windows, the launch waits for the agent and gives the agent's exit code.

### `create-profile` and `create-module`

```
engine.py create-profile --folder <folder> --name <name> --brand <brand> [<brand>...] [--description <text>] [--extends <profile folder>]
engine.py create-module --folder <folder> --name <name> [--profile <profile folder>]
```

Create a profile or a module from the engine's templates (`creating.md`). `create-profile` prints the profile it created and one line per launcher with how to start it, then, when the launcher folder is not on this machine's path, the line that the architect adds once to put it there (`launching.md`). `create-module` prints the module's folder and, with `--profile`, the entry it added to that profile's load order. Each exits with `FAILURE_EXIT_CODE` and its problems when it creates nothing, and `create-module` also when no home folder is known.

### `register`

```
engine.py register <folder>
```

Makes every profile under a folder ready: the folder itself and every folder below it that holds a `profile.json`, in sorted order. It never enters a `.local/` folder and follows no link to a folder. A profile that lists no brand, such as a project's `.profile/`, is only added to the known profiles. It prints one line per profile: skipped with its problem, or known, with the brands wired and the launchers; then, when the launcher folder is not on this machine's path, the line that the architect adds once to put it there. It exits with `FAILURE_EXIT_CODE` when the folder is missing or holds no profile.

### `desktop`

```
engine.py desktop --profile <folder> --brand <brand>
```

Prints the line that points a brand's desktop app at the profile's own wired folder for that brand, which the architect adds (`launching.md`). It writes and records nothing. It needs the launch facts of the brand in that wired folder, so the profile is wired for the brand first. A refusal prints its reason on standard error and exits with `FAILURE_EXIT_CODE`, as it does when no home folder is known.

### `load-order`

```
engine.py load-order --profile <folder> [--project-profile <folder>]
```

Prints a profile's resolved load order: each entry in order as its module's folder with its label, whether it loads (or why not), the file that each of its fields `path`, `enabled`, and `place` (the entry's position in the list) comes from, and each option that a load order sets with its file; then each skipped entry with its reason and file; then the warnings. It exits with `FAILURE_EXIT_CODE` when no home folder is known or the folder cannot be resolved as a profile.

### `run`

```
engine.py run --wired <folder> <module path> <script name> [arguments...]
engine.py run [--profile <folder>] [--project-profile <folder>] [--brand <brand>] <module path> <script name> [arguments...]
```

Starts a script that a module names in the `scripts` of its `module.json`, with the arguments given, in the current folder. The options come before the module path, and every word after the script's name goes to the script as it is.

**Which module.** The module path is any of the four forms of a path (`profiles.md`), and a relative one is from the current folder. The folder it reaches must hold a `module.json`. No profile is read to find the module.

**Which session.** With `--wired`, the brand is the one that the folder's wiring's log names, and the session's variables of the profile, the project's profile, the wired folder, the engine's root, and the brand are set from the wired folder's places file as a launch sets them, whatever the session's own variables say. A command that a wiring writes into a wired folder states that folder, so `engine.py run --wired <folder>` works in a session that no launcher started. `--wired` takes none of the other options. Without `--wired`, a profile given with `--profile` (with `--project-profile` laid over it) reaches the script in the session's profile variables, as a launch sets them, and with none given the session's own variables stay. A script takes no wired folder of its own: to run a script for another session, pass `--wired` to `engine.py run`.

**Which file.** The script's path is relative to the module's folder. A path that holds `{brand}` (`BRAND_PLACEHOLDER` of `baseline/modules/declaration.py`) is filled with the brand given with `--brand`, else the session's brand. The filled path must stay inside the module's folder once every link is followed, and the file must exist. A script is a `.py` file, started with the Python that runs the engine. A file of any other suffix cannot start.

**What the script gets.** The engine's root first on `PYTHONPATH`; the module's real folder in `ENGINE_MODULE_FOLDER` (`MODULE_FOLDER_VARIABLE` of `baseline/launching/variables.py`); and the resolved envs of the session's profile, secrets included (`profiles.md`). No env replaces a variable of the machine (`MACHINE_VARIABLES`) or of the session (`SESSION_VARIABLES`), both of `baseline/launching/variables.py`. Each env that is not set, and a profile that cannot be resolved, is a line on standard error. With no session profile, no env is set. A profile that does not load the module does not stop the script: only the module's settings go missing, and a script that needs them says so itself.

**Its exit code.** The script's own exit code, as it is: `USAGE_EXIT_CODE` always comes from the script itself, never from `run`. When the arguments are unusable, or the script cannot be found or started, the reason goes to standard error and the code is `START_FAILURE_EXIT_CODE`.

## What a module's script reads of its session

A script that `run` starts reads its session through `baseline/scripts/script_session.py`, and through no other way. Each function raises `ScriptSessionError` with the reason when what it needs is missing.

| Function | What it gives |
|---|---|
| `script_module_folder` | The real folder of the module whose script runs |
| `script_module_key` | The module key made from that folder's path, which names the module's wired files and its data folder (`wired-folder.md`) |
| `script_engine_root` | The engine's root a script works on: the one given, else the session's, else the engine that runs the script |
| `script_profile` | The profile that the script runs under: the engine's root (the session's, else this engine's), the home folder, the session's profile folder, and the module's folder |
| `resolve_script_profile` | The resolved profile of the run (the one given, else the session's, with a project's profile laid over it) under a given engine root, refusing when no profile is known, the home folder is unknown, or the folder cannot be resolved |
| `script_module_settings` | The loaded module of the script's own folder, with its resolved settings, from the profile with a project's profile laid over it when one is given; it takes the environment |
| `session_places` | The places file of the session's wired folder |
| `session_state_folder` | The state folder that the places file of the session's wired folder names |
| `run_profile_folders` | The folders of the run's profile and of the project's profile: those given, else the session's |

A script that needs its module's settings calls `script_profile`, then `script_module_settings`. A script reads the settings of its own module only.

## The run line

`run_line` of `lib/runs/runs.py` builds the line that a wiring writes to start a module's script: `<python> <engine>/engine.py run --wired <wired folder> <module folder> <script> [arguments...]`, where `<python>` is the Python that ran the wiring, so the line needs no command on the path.
