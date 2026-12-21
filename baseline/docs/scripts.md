# The scripts

The baseline's scripts are the commands that an architect, a launcher, and a session run. Each is a Python file of `baseline/scripts/`, started through one entry script by a word.

## The entry script

```
"<engine>/baseline/scripts/run.sh" <word> [arguments...]
```

`run.sh` runs from any folder. It:

1. checks the word against its list of words. With no word, or a word it does not know, it prints the words on standard error and exits with `START_FAILURE_EXIT_CODE`.
2. finds a Python command among `python3`, `python`, and `py`, the first that is at least `MINIMUM_PYTHON_VERSION` of `baseline/scripts/python_version.py`. With none, it prints which commands it tried and exits with `START_FAILURE_EXIT_CODE`.
3. turns each hyphen of the word into an underscore and runs the module `baseline.scripts.<word>` with the engine's root on `PYTHONPATH` and every other argument passed on as it is.

`run.sh` is a Bash script and must exit before any Python is found, so it states the start failure code and the minimum version itself. Each matches its constant: `START_FAILURE_EXIT_CODE` of `baseline/scripts/script_output.py` and `MINIMUM_PYTHON_VERSION` of `baseline/scripts/python_version.py`. A change to one is a change to both.

The engine's root is the folder two levels above `run.sh`, with links kept as they are, so an engine root made of links stays that root.

## Exit codes and output

`baseline/scripts/script_output.py` states the exit codes that the engine's scripts share, and `say`, which prints one line on standard error named by its script, so that standard output holds only a script's result.

| Constant | What it means |
|---|---|
| `FAILURE_EXIT_CODE` | The script could not do its work |
| `USAGE_EXIT_CODE` | The script refused the call. A caller can read it as the script's deliberate answer, such as a block |
| `START_FAILURE_EXIT_CODE` | The entry script or `run` could not find or start a script |

`START_FAILURE_EXIT_CODE` is its own code so that `USAGE_EXIT_CODE` always comes from a script itself, never from a script that did not start. A script that Python's argument parser refuses exits as that parser does on unusable arguments; `run` is the exception, below.

## The words

### `wire`

```
run.sh wire --profile <folder> --brand <brand> [--project-profile <folder>] [--dry-run]
```

Wires one profile for one brand, with a project's profile laid over it when given (`connectors.md`). Without `--dry-run`, it then adds the profile to the known profiles and writes its launchers for every brand it lists (`launching.md`). For a listed brand other than the one wired, the launcher uses the launch facts that the last wiring of the profile's own wired folder for that brand left.

It prints `wired folder: <folder>`, one line per change (`<action> <path>`, the path relative to the wired folder), and one line per wiring issue (`issue: <source>: <message>`), then one `launcher for <brand>: <name>` line per launcher. A dry run writes nothing and says so on standard error. It exits with `FAILURE_EXIT_CODE` when no home folder is known, when the profile cannot be read, or when the wiring raises: a brand or a profile's name that cannot name a wired folder, or an unusable version file of the engine. Wiring issues never change the exit code.

### `unwire`

```
run.sh unwire --profile <folder> [--brand <brand>]
run.sh unwire --all
```

With `--profile`, it removes the profile's wired folders, its launchers, and the desktop settings that point at it, only those of one brand when `--brand` names it. With `--all`, it removes the wired folders of every known profile, every launcher, the entry on the machine's path, and the desktop settings, then removes the record when nothing is left in it and the launcher folder when it is empty, so that the engine's `.local/` holds only the list of known profiles. `wired-folder.md` gives how one wired folder is unwired.

It prints `removed <path>` per path and `issue: <source>: <message>` per wiring issue, and other lines on standard error. It exits with `FAILURE_EXIT_CODE` when the folder is no folder, the brand is no brand's name, or a wiring issue is left.

### `launch`

```
run.sh launch --profile <folder> --brand <brand> -- [the agent's own arguments...]
```

The call that a launcher makes. It picks up a project's profile, wires, sets the session's variables and the profile's envs, and starts the brand's agent (`launching.md`). The arguments after `--` go to the agent. It exits with `FAILURE_EXIT_CODE` when nothing can be started. Where the platform allows, the agent replaces the launch's process; on Windows, the launch waits for the agent and gives the agent's exit code.

### `create-profile` and `create-module`

```
run.sh create-profile --folder <folder> --brand <brand> [<brand>...] [--name <name>] [--description <text>] [--extends <profile folder>]
run.sh create-module --folder <folder> [--name <name>] [--profile <profile folder>]
```

Create a profile or a module from the engine's templates (`creating.md`). `create-profile` prints the profile it created and one line per launcher with how to start it, and a line when the launcher folder was just put on the machine's path. `create-module` prints the module's folder and, with `--profile`, the entry it added to that profile's load order. Each exits with `FAILURE_EXIT_CODE` and its problems when it creates nothing.

### `register`

```
run.sh register <folder>
```

Makes every profile under a folder ready: the folder itself and every folder below it that holds a `profile.json`, in sorted order. It never enters a `.local/` folder and follows no link to a folder. A profile that lists no brand, such as a project's `.profile/`, is only added to the known profiles. It prints one line per profile: skipped with its problem, or known, with the brands wired and the launchers. It exits with `FAILURE_EXIT_CODE` when the folder is missing or holds no profile.

### `desktop`

```
run.sh desktop set --profile <folder> --brand <brand> [--home <folder>]
run.sh desktop clear [--brand <brand>]
```

Points a brand's desktop app at the profile's own wired folder for that brand, or undoes it (`launching.md`). `set` needs the launch facts of the brand in that wired folder, so the profile is wired for the brand first. A refusal prints its reason and exits with `USAGE_EXIT_CODE`.

### `load-order`

```
run.sh load-order --profile <folder> [--project-profile <folder>]
```

Prints a profile's resolved load order: each entry in order with whether it loads (or why not), and the file that each of its fields `name`, `path`, `enabled`, and `place` (the entry's position in the list) comes from; then each skipped entry with its reason and file; then the warnings. It exits with `USAGE_EXIT_CODE` when no home folder is known or the folder cannot be resolved as a profile.

### `run`

```
run.sh run --wired <folder> <entry name> <script name> [arguments...]
run.sh run [--profile <folder>] [--project-profile <folder>] [--brand <brand>] <entry name> <script name> [arguments...]
```

Starts a script that a loaded module names in the `scripts` of its `module.json`, with the arguments given. The options come before the entry name, and every word after the script's name goes to the script as it is.

**Which module.** The module is found by its entry name in the load order:

- With `--wired`, in the places file of that wired folder. The brand is the one that the folder's wiring's log names, and the session's variables of the profile, the project's profile, the wired folder, the engine's root, and the brand are set from the wired folder as a launch sets them, whatever the session's own variables say. A command that a wiring writes into a wired folder states that folder, so it works in a session that no launcher started. `--wired` takes none of the other options.
- Without `--wired`, in the profile given with `--profile` (with `--project-profile` laid over it), else in the places file of the session's wired folder, else in the session's profile. A profile given with `--profile` reaches the script in the session's profile variables, as a launch sets them.

**Which file.** The script's path is relative to the module's folder. A path that holds `{brand}` (`BRAND_PLACEHOLDER` of `baseline/modules/declaration.py`) is filled with the brand given with `--brand`, else the session's brand. The filled path must stay inside the module's folder once every link is followed, and the file must exist. A `.py` script starts with the Python that runs the engine, and a `.sh` script with `bash`. A script of any other suffix cannot start.

**What the script gets.** The engine's root first on `PYTHONPATH`, and the entry name it was started under in `ENGINE_ENTRY_NAME` (`ENTRY_NAME_VARIABLE` of `baseline/launching/variables.py`).

**Its exit code.** The script's own exit code, as it is. When the arguments are unusable, or the script cannot be found or started, the reason goes to standard error and the code is `START_FAILURE_EXIT_CODE`.

## What a module's script reads of its session

A script that `run` starts reads its session through `baseline/scripts/script_session.py`, and through no other way. Each function raises `ScriptSessionError` with the reason when what it needs is missing.

| Function | What it gives |
|---|---|
| `script_entry_name` | The entry name that the script was started under. A module finds its own entry only this way, never by its folder or its name |
| `script_profile` | The profile that the script runs under: the engine's root (the session's, else this engine's), the home folder, the session's profile folder, and the entry name |
| `entry_settings` | The loaded module of the script's entry, with its resolved settings, and the resolved profile, with a project's profile laid over it when one is given |
| `session_places` | The places file of a given wired folder, else of the session's |
| `session_state_folder` | The state folder that the places file of the session's wired folder names |
| `run_profile_folders` | The folders of the run's profile and of the project's profile: those given, else the session's |

A script that needs its module's settings calls `script_profile`, then `entry_settings`. `lib/runs/` builds the `run` line that a wiring writes for a script, with the wired folder stated.
