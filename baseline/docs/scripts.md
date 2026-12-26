# The scripts

The baseline's scripts are the commands that an architect, a launcher, and a session run. Each is a Python file of `baseline/features/entry/scripts/`, started by its word: `python3 "<engine>/engine.py" <word> [arguments...]`. Its `--help` lists its arguments.

## The entry script

`engine.py` runs from any folder, with the Python that starts it. It:

1. refuses a Python older than `MINIMUM_PYTHON_VERSION` of `baseline/features/entry/python_version.py`. It reads that file by its path before it imports any part of the engine, so `engine.py` and that file hold no syntax that an older Python cannot read.
2. puts the engine's root first on the import path. The root is the folder of `engine.py` as it was started, with links kept as they are, so an engine root made of links stays that root.
3. checks the word against `SCRIPT_WORDS`. With no word, or a word it does not know, it prints the words on standard error and exits with `START_FAILURE_EXIT_CODE`.
4. turns each hyphen of the word into an underscore and runs `main` of the module `baseline.features.entry.scripts.<word>` with every argument after the word, as it is. The script's result is the exit code.

## Exit codes and output

`baseline/features/entry/script_output.py` states the exit codes that the engine's scripts share, and `say`, which prints one line on standard error named by its script, so that standard output holds only a script's result.

| Constant | What it means |
|---|---|
| `FAILURE_EXIT_CODE` | The script could not do its work. A profile that cannot be read is one, in every call |
| `USAGE_EXIT_CODE` | The script refused the call. A caller can read it as the script's deliberate answer, such as a block |
| `START_FAILURE_EXIT_CODE` | The entry script or `run` could not find or start a script. It is its own code so that `USAGE_EXIT_CODE` always comes from a script itself |

A script that Python's argument parser refuses exits as that parser does on unusable arguments, but for `run`, which gives `START_FAILURE_EXIT_CODE`.

## The words

The engine's `docs/` say what each word is for: `docs/profiles.md` for `wire`, `register`, `launch`, and `desktop`, `docs/getting-started.md` for `setup` and `create-profile`, `docs/writing-a-module.md` for `create-module`, `docs/project-profiles.md` for `create-launchers` and `sync-engine`, `docs/load-order-and-settings.md` for `load-order`, `docs/upkeep.md` for `unwire`, and `docs/modules.md` for `run`. This is what the code adds.

| Word | What it prints on standard output | When it exits with `FAILURE_EXIT_CODE` |
|---|---|---|
| `setup` | Its questions, the change to the machine, one line per profile, and what is left to do | Anything is left but a new terminal, the logins, and sharing the machine file, or it cannot go on or is stopped |
| `wire` | `wired folder: <folder>`, `<action> <path>` per change, `issue: <source>: <message>` per wiring issue, in a dry run `amends nothing: <file>: <part>` per amendment that changed no text, and `launcher for <brand>: <name>` per launcher | No home folder is known, the profile cannot be read, or the wiring raises. Wiring issues never change its exit code |
| `unwire` | `removed <path>` per path, and `issue: <source>: <message>` per wiring issue | The folder is no folder, the brand is no brand's name, or a wiring issue is left |
| `launch` | What the agent prints | The program cannot be started. With `--wired-only` or `--desktop`, also when the profile is missing, cannot be read, or cannot be wired. With `--desktop`, also when the brand names no app for the platform, or an argument for the agent is given |
| `create-profile` | The profile, one line per launcher, and the path line (`launching.md`) | It creates nothing |
| `create-module` | The module's folder, and with `--profile` the short name it added | It creates nothing, or no home folder is known |
| `create-launchers` | One line per launcher, and on Windows the `chmod` call | Not all launchers are written, or the profile cannot be read |
| `sync-engine` | Nothing. What it did, or why it left the engine, is one line on standard error | Never |
| `register` | One line per profile, in sorted order: skipped with its problem, or known, with the brands wired and the launchers. Each env that is not set, with its description, and that it is to be filled in before `register` runs again. Then the path line | The folder is missing or holds no profile |
| `desktop` | The desktop line (`launching.md`) | The brand has no launch facts in the profile's wired folder, they name no desktop variable, or no home folder is known |
| `load-order` | One section per part, the issues first, `(none)` for an empty one | No profile or no home folder is known, or the profile cannot be resolved |

- **`wire`** writes the launchers for each of the profile's brands. For a brand other than the one wired, it uses the launch facts that the last wiring of the profile's own wired folder for that brand left.
- **`unwire --all`** removes the record when nothing is left in it, and the launcher folder when it is empty.
- **`load-order`** takes the session's project profile only when the profile is the session's too. The flow is the session value `flow`, else the option `starting_flow` of each loaded module that handles the content-type `flows`. The agent settings are those of the brand in the session's variables, and a group that is out of form is passed over.

## `setup`

`setup` runs the steps of `set_up` in `baseline/features/entry/scripts/setup.py`, with one `SetupRun` of `baseline/features/setup/`, which gathers what is left to do.

- **The terminal.** A person is asked only when standard input and standard output both are a terminal (`terminal_questions`).
- **The values.** `ValueFiller` settles one env after the other and writes each to the env files at once, so an interrupted run keeps them. The envs that an `extends` or the path of a module uses come first, since they decide which declarations are read. It reads the profiles again until no new env appears, up to `MAX_PASSES`. When an env turns out to be a secret after it was settled, the machine file starts again from what was read, and a value of it under `envs` of an env file moves to `secrets`, or is dropped when this run wrote it.
- **The parts that cannot be read** are found by `unread_parts.py`: a module, a profile that is extended, or an env file. While there is one, an env that no declaration covers stays out of the machine file.
- **The machine files** are read, matched, and written by `baseline/features/machines/machine_files.py`. A field that the file does not have is reported, and stays in the file. What the machine runs on comes from `system.py` beside it.

## `run`

- **The session.** With `--wired`, the brand is the one that the folder's wiring's log names, and the session's variables are set from the folder's places file, as a launch sets them, and a module that the places file does not list is refused. Otherwise, `--profile` and `--project-profile` set the profile variables, and with neither the session's own stay.
- **The file.** The name is looked up in `scripts` first. A script given by its path must be a `.py` file in a `scripts/` folder of the module, at any depth, as written and once every link is followed, and its path holds no `..`. `BRAND_PLACEHOLDER` of `baseline/features/modules/declaration.py` is filled with the brand, and the filled path must stay inside the module's folder once every link is followed.
- **The process.** The script runs as `__main__` inside the runner's process (`baseline/features/entry/script_process.py`), with the arguments, the import path, the environment, and the streams that a Python started on it has. An env that Python reads only when it starts, such as `PYTHONUTF8`, reaches the processes that the script starts, not the script's own Python. For those processes, the engine's root is first on `PYTHONPATH`. The entry script makes the standard streams use UTF-8 on every system, also those of each Python that the script starts (`lib/runs/text_streams.py`).
- **The envs.** `env_variables` (`launching.md`) gives those that are set, and `ENGINE_FILE_ENVS` records those that an env file gave. Each env that is not set, and a profile that cannot be resolved, is a line on standard error.
- **A feature that is off.** A script in `features/<feature>/` belongs to that feature, whether it is started by its name or by its path. While the session's profile turns the feature off, the script does not start, and the message names the feature and the profile. With no session profile, or one that does not load the module, no feature counts as off.

## Creating

`baseline/features/creating/` copies `templates/profile/` or `templates/module/` into the folder given. `create_process_folder` of `process_folder.py` gives a process folder its `profiles/`, its `modules/`, and the ignore file of `templates/process-folder/`, each only where it is missing, and adds the engine's folder to the ignore file when it lies inside. Every problem is found before anything is written, and each comes back as a text. When writing fails part of the way, what was written is taken back: the folder when the call created it, else only what it wrote inside it. No call refuses a name that another profile or module has.

- **`create_profile`** of `baseline/features/creating/profile.py` writes the `profile.json` from the template's, with `extends` written by `path_text` (`profiles.md`), then makes the profile ready (`launching.md`). The folder that `--extends` names must hold a `profile.json`. Without `--description`, the template's description stays. A profile whose launcher name is taken is still created.
- **`create_module`** of `baseline/features/creating/module.py` writes the `module.json` from the template's, with `name` and, for a module outside the engine, `engine_version` filled in, the fields in the order of the engine's `docs/modules.md`, and empty ones left out. With `--profile`, it makes a short name from the module's folder, adds it with the path to `modules` of that profile's `profile.json`, and appends it to `load_order`, or writes `["...", <name>]` when there is none. It refuses a name that is taken.
- **`create_project_profile`** of `baseline/features/creating/profile.py` writes a project's `.profile/` (`PROJECT_PROFILE_FOLDER_NAME` of `baseline/file_names.py`): one `profile.json` with a name, a description, and the modules, load order, and configuration that are given. It wires nothing and makes no launcher, and raises `OSError` when a file cannot be written. A module's script that sets up a project calls it, then makes the `.profile/` known with `ready_profile`, so that a launcher started in the project picks it up.
