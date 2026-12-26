# Launching

`baseline/features/launching/` makes a profile ready to launch, writes its launchers and a project's, and sets the variables of a session. The engine's `docs/profiles.md` gives launching from an architect's side.

## Making a profile ready

`ready_profile` of `baseline/features/launching/ready.py` adds a profile to the known profiles, wires it for each of its brands, and writes its launchers. `setup`, `register`, and `create-profile` call it. `register` first adds to the profile's `.local/env.json` the envs that are not stated (the engine's `docs/load-order-and-settings.md`, *A new machine*). `brands_of_profile` of `baseline/features/profiles/brands.py` gives the brands, resolved in the same order as the rest of the profile, with the real environment, and none for a project's `.profile/` and for the engine's own profile. A brand whose wiring fails, or hands no launch facts, gets a line and no launcher, and the other brands still get theirs.

## Launchers

`write_profile_launchers` of `baseline/features/launching/launchers.py` writes one launcher per profile and brand into the engine's `.local/bin/` (`ENGINE_BIN_FOLDER_NAME` of `baseline/file_names.py`):

- Its name is given by `launcher_name` of `lib/names/names.py`, and `launcher_name_issue` refuses a name that would shadow a program of the machine.
- Its text, from `baseline/features/launching/launcher_texts.py`, is a POSIX shell script that starts `engine.py launch` with `SHELL_PYTHON_COMMAND`, the profile's folder, the brand, and the program of the brand's launch facts, then passes on the arguments it was started with. On Windows, the shell script starts the Python that wired the profile by its path, since one that starts through an app execution alias can lose the terminal, and falls back to `SHELL_PYTHON_COMMAND` when that file is gone. A `.cmd` file beside it makes the same call, with `WINDOWS_PYTHON_COMMAND`, the Python launcher of Windows, when that file is gone. `cmd.exe` reads `&`, `%`, `^`, and a line break in an argument of a `.cmd` file as its own, so such an argument needs the shell launcher.
- A file in `bin/` that the record does not list, or lists for another profile, is left alone, with a line.
- A recorded launcher of the profile that is not among the launchers it gets is removed, and so are the launchers of profiles whose folders are gone. One that changed since it was written is left in place, with a line.

Each launcher is recorded under `launchers` in the engine's `.local/record.json` (`RECORD_FILE_NAME` of `baseline/file_names.py`) with its profile's folder, its brand, and the fingerprint of its text, so that unwiring takes it back. `read_record` and `write_record` of `baseline/features/launching/launchers.py` read and write the record. A record that cannot be read stops every change that it lists, with a line that says so.

## A project's launchers

The script `create-launchers` (`baseline/features/entry/scripts/create_launchers.py`) writes the launchers of the engine's `docs/project-profiles.md`, *A project with its own engine*. It changes nothing outside the project folder and records nothing.

- `project_launchers.py` gives the paths relative to the project folder, refuses an engine or a profile outside it, and writes each file with its mode. A file without `WRITTEN_NOTE` of `project_launcher_texts.py` is left alone.
- `project_launcher_texts.py` gives the texts. Each calls `engine.py sync-engine`, whose exit code it ignores, and then, as a process of its own since the first can replace the engine's files, `engine.py launch` with `--wired-only`, or with `--desktop`. `SHELL_PYTHONS` and `WINDOWS_PYTHONS` are the Pythons tried, in order. A `.cmd` started by a double-click pauses on a failure.
- `engine_sync.py` has the logic of `sync-engine`. It compares the commit in the project's index with the one the engine is at, and reads the project's history, on each side of a merge, only when they differ. `_git` runs each git command, without the `REPOSITORY_VARIABLES` that it inherits and for at most `GIT_TIMEOUT_SECONDS`.
- The project's `.gitignore` gets the pattern `**/.local/`, since an agent that keeps its login in its configuration folder has it there.

## The change to the machine

`setup` changes the machine through `baseline/features/launching/machine_changes.py`, which the engine's `docs/profiles.md` describes from an architect's side:

- **Planned, then made.** `planned_change` writes nothing and gives the lines to show. `make_change` works from what is on the machine at that moment.
- **The startup file** is read and written by `startup_file.py`, which keeps every byte outside the block, between `BEGIN_MARKER` and `END_MARKER`.
- **The account's values on Windows** are read and written by `windows_user_values.py`, through an object that a test replaces.
- **The function of an agent's own command,** and its alias in PowerShell, are built by `plain_commands.py`. On Windows, `powershell_profiles.py` finds the profile scripts, and `planned_powershell_changes` plans the change of each, with the block of `startup_file.py`.
- **The record.** The note under `MACHINE_KEY` of `.local/record.json` is written before the change, so that no change goes unnoted. `take_back_changes`, which `unwire --all` calls, takes back what it notes.

## The lines that the architect adds

`create-profile`, `register`, and `desktop` change nothing of the machine, and print a line for the architect to add:

- **The path line,** by `path_lines` of `baseline/features/launching/launchers.py`: `create-profile` and `register` print it when the path value does not hold the launcher folder (`on_path`, which compares real paths).
- **The desktop line,** by `desktop_lines` of `baseline/features/launching/desktop.py`, for the desktop variable of the brand's launch facts. Without one, it gives a `DesktopRefusal`, whose reason the command `desktop` prints.

Each is an intro and an `export` line for the shell's startup file on macOS and Linux, and an intro and one PowerShell line on Windows.

## A launch

The script `launch` (`baseline/features/entry/scripts/launch.py`), which a launcher calls. With `--wired-only`, a missing profile, a profile that cannot be read, a wiring that raises, or no launch facts end the launch with `FAILURE_EXIT_CODE` after the line that says why, and nothing starts. With `--desktop`, which implies it, the launch wires the profile and starts the brand's desktop app by `start_words` of `baseline/features/launching/desktop.py`, with only the desktop variable set and the session's variables cleared, on macOS and Windows. Its steps:

1. **Picks up a project's profile** in the folder it starts in, when the machine knows it. The launched profile is never laid over itself.
2. **Wires** the profile for the brand (`connectors.md`), and prints the first wiring issues, up to `SHOWN_ISSUES` of the same file, with the count of the rest and the log they are in.
3. **Reads the launch facts** of the run. When the wiring raises, or there are none, one line says why, and the program given with `--program` starts with nothing wired. That is the program that the launch facts named when the launcher was written.
4. **Sets the variables** of the session.
5. **Starts** the program, found on the path, with the agent's own arguments. Where the platform allows, the agent replaces the launch's process. On Windows, which has no such replacement that keeps the console, the launch waits for the agent and gives its exit code. A batch file that only passes its arguments to a program beside it is left out, and that program is started.

## The variables of a session

`baseline/features/launching/variables.py` states the name of each variable of a session:

| Variable | Constant | What it holds |
|---|---|---|
| `ENGINE_PROFILE_FOLDER` | `PROFILE_FOLDER_VARIABLE` | The launched profile's folder |
| `ENGINE_PROJECT_PROFILE_FOLDER` | `PROJECT_PROFILE_FOLDER_VARIABLE` | The project's profile's folder, unset when none is laid over |
| `ENGINE_WIRED_FOLDER` | `WIRED_FOLDER_VARIABLE` | The wired folder that the session's agent reads |
| `ENGINE_ROOT` | `ENGINE_ROOT_VARIABLE` | The engine's root |
| `ENGINE_BRAND` | `BRAND_VARIABLE` | The brand of the session's agent |
| `ENGINE_LAUNCHED_WIRED_FOLDER` | `LAUNCHED_WIRED_FOLDER_VARIABLE` | The wired folder that a launcher wired and started the agent on. Only a launch sets it |
| `ENGINE_MODULE_FOLDER` | `MODULE_FOLDER_VARIABLE` | The real folder of the module whose script `engine.py run` starts. Only `run` sets it |
| `ENGINE_FILE_ENVS` | `FILE_ENVS_VARIABLE` | The names of the envs that `engine.py run` set from an env file, joined by commas. Resolving inside the script reads none of them as a value of the real environment |

`SESSION_VARIABLES` lists them all, with the session's identifier of `lib/sessions/`, which is set at the start of a session and never by a launch. A launch first clears every variable of `SESSION_VARIABLES` that an earlier session left, and each env that `ENGINE_FILE_ENVS` names (`session_environment`), then, when the wiring ran, sets its own, and sets the variable that the launch facts name for the configuration folder to the wired folder.

`env_variables` gives the profile's resolved envs that a script receives, secret ones included, each as text with `true` and `false` in lowercase, with a line for each that is skipped (the engine's `docs/load-order-and-settings.md`, *Envs*). The names of `MACHINE_VARIABLES` and `SESSION_VARIABLES` win over an env.
