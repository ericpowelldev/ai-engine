# Launching

`baseline/launching/` makes a profile ready to launch, writes its launchers, gives the line that points a desktop app at a wired folder, and sets the variables of a session. The script `launch` (`baseline/scripts/launch.py`) is what a launcher calls. The engine's `docs/profiles.md` gives launching from an architect's side.

Launching writes nothing outside the engine: no shell startup file, no Windows Path, and none of the profile's envs in the agent's environment. The launchers are listed in the engine's `.local/record.json` (`RECORD_FILE_NAME` of `baseline/file_names.py`), so that unwiring takes each back. A record that cannot be read stops every change that it lists, with a line that says so.

## Making a profile ready

`ready_profile` of `baseline/launching/ready.py` makes a profile ready: it adds it to the known profiles, wires it for each of its brands, and writes its launchers. Its brands are those of the agent modules that its load order turns on (`brands_of_profile` of `baseline/profiles/brands.py`), and a project's `.profile/` and the engine's own profile have none. A brand whose wiring fails, or hands no launch facts, gets a line and no launcher, and the other brands still get theirs. `register` and `create-profile` call it. `wire` wires one brand, then adds the profile to the known profiles and writes its launchers for each of its brands, from the launch facts that each brand's last wiring left (`stored_launch_facts`).

## Launchers

`write_profile_launchers` of `baseline/launching/launchers.py` writes one launcher per profile and brand into the engine's `.local/bin/` (`ENGINE_BIN_FOLDER_NAME` of `baseline/file_names.py`):

- Its name is `<brand>-<profile name>` (`launcher_name` of `lib/names/names.py`). A name that `launcher_name_issue` refuses, such as one that would shadow a program of the machine, gets no launcher, with a line.
- Its text, from `baseline/launching/launcher_texts.py`, is a POSIX shell script that starts `engine.py launch` with `SHELL_PYTHON_COMMAND`, the profile's folder, the brand, and `--program <program>`, the program of the brand's launch facts, then passes on the arguments it was started with. On Windows, a `.cmd` file beside it makes the same call with `WINDOWS_PYTHON_COMMAND`, the Python launcher of Windows.
- A brand without launch facts gets no launcher.
- When a profile known before it would have the same launcher name, that profile keeps it and this profile gets no launcher for the brand, with one line that names both profiles' folders (`launcher_clash_line`). Each profile's name is read from its `profile.json`, and its brands from its load order.
- A file in `bin/` that the record does not list, or lists for another profile, is left alone, with a line.
- A recorded launcher of the profile that is not among the launchers it gets is removed, and so are the launchers of profiles whose folders are gone.
- A recorded launcher that changed since it was written is left in place when it would be removed, with a line.

Each launcher is recorded under `launchers` with its profile's folder, its brand, and the fingerprint of its text.

## The launcher folder on the path

The engine never puts the launcher folder on the machine's path. When the path value does not hold the folder (`on_path`, which compares real paths), `create-profile` and `register` print the two lines of `path_lines` in `baseline/launching/launchers.py`: on macOS and Linux, `POSIX_PATH_INTRO` and the `export PATH` line for the shell's startup file; on Windows, `WINDOWS_PATH_INTRO` and one PowerShell line. The architect adds that line once per machine.

## The desktop line

When a brand's launch facts name a desktop variable, `desktop_lines` of `baseline/launching/desktop.py` gives the lines that point the brand's desktop app at a wired folder: on macOS and Linux an intro (`POSIX_DESKTOP_INTRO`) and an `export` line for the shell's startup file, and on Windows an intro (`WINDOWS_DESKTOP_INTRO`) and one PowerShell line that sets a user variable. The `desktop` command (`scripts.md`) prints them for the profile's own wired folder for the brand, and the architect adds the line. The engine writes no desktop setting and records none. A brand whose launch facts name no desktop variable gives a `DesktopRefusal`, which the command prints as its reason. After the architect adds the line, the app must be quit completely and opened again.

## A launch

`engine.py launch --profile <folder> --brand <brand> --program <program> -- [arguments...]`:

1. **Picks up a project's profile.** It looks for `.profile/profile.json` in the folder it starts in, never in a folder above. When the machine knows that folder, it is laid over the launched profile. When it does not, one line names it with the `register` call that adds it, and the launched profile is wired alone. The launched profile is never laid over itself.
2. **Wires** the profile for the brand (`connectors.md`), and prints the first wiring issues, up to `SHOWN_ISSUES` of `baseline/scripts/launch.py`, with the count of the rest and the log they are in. A wiring that raises gives one line that says why, and the program given with `--program` starts with nothing wired.
3. **Reads the launch facts** of the run. With none, one line says so, and the program given with `--program` starts with nothing wired. With them, the program of the launch facts starts.
4. **Sets the variables** of the session (below). The profile's envs are not set: they reach only the scripts that `engine.py run` starts (`scripts.md`).
5. **Starts** the program, found on the path, with the agent's own arguments. Where the platform allows, the agent replaces the launch's process. On Windows, which has no such replacement that keeps the console, the launch waits for the agent and gives its exit code.

## The variables of a session

`baseline/launching/variables.py` states the name of each variable of a session:

| Constant | What it holds |
|---|---|
| `PROFILE_FOLDER_VARIABLE` | The launched profile's folder |
| `PROJECT_PROFILE_FOLDER_VARIABLE` | The project's profile's folder, unset when none is laid over |
| `WIRED_FOLDER_VARIABLE` | The wired folder that the session's agent reads |
| `ENGINE_ROOT_VARIABLE` | The engine's root |
| `BRAND_VARIABLE` | The brand of the session's agent |
| `LAUNCHED_WIRED_FOLDER_VARIABLE` | The wired folder that a launcher wired and started the agent on. Only a launch sets it |
| `MODULE_FOLDER_VARIABLE` | The real folder of the module whose script `engine.py run` starts. Only `run` sets it |

`SESSION_VARIABLES` lists them all, with the session's identifier of `lib/sessions/`, which is set at the start of a session and never by a launch. A launch first clears every variable of `SESSION_VARIABLES` that an earlier session left (`session_environment`), then, when the wiring ran, sets its own. The variable that the launch facts name for the configuration folder is set to the wired folder too.

**The envs of a script.** `env_variables` gives the profile's resolved envs that a script receives, secret ones included, each as written. An env is skipped, with a line, when its name is no variable's name, when its value holds a null character, or when its name is one of `MACHINE_VARIABLES` or `SESSION_VARIABLES`, compared without case, since those win.

`engine.py run --wired` sets the same session variables from a wired folder, and `engine.py run --profile` sets the profile variables (`scripts.md`).
