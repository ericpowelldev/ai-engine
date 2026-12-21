# Launching

`baseline/launching/` makes a profile ready to launch, writes its launchers, puts the launcher folder on the machine's path, points a desktop app at a wired folder, and sets the variables of a session. The script `launch` (`baseline/scripts/launch.py`) is what a launcher calls. The engine's `docs/profiles.md` gives launching from an architect's side.

Everything that launching writes outside the engine is listed in the engine's `.local/record.json` (`RECORD_FILE_NAME` of `baseline/file_names.py`), so that unwiring takes each back. A record that cannot be read stops every change outside the engine, with a line that says so.

## Making a profile ready

`ready_profile` of `baseline/launching/ready.py` makes a profile ready: it adds it to the known profiles and, when it lists brands, wires it for each and writes its launchers. A brand whose wiring fails, or hands no launch facts, gets a line and no launcher, and the other brands still get theirs. `register` and `create-profile` call it. `wire` wires one brand, then adds the profile to the known profiles and writes its launchers for every brand it lists, from the launch facts that each brand's last wiring left.

## Launchers

`write_profile_launchers` of `baseline/launching/launchers.py` writes one launcher per profile and brand into the engine's `.local/bin/` (`ENGINE_BIN_FOLDER_NAME` of `baseline/file_names.py`):

- Its name is `<brand>-<profile name>` (`launcher_name` of `lib/names/names.py`). A name that `launcher_name_issue` refuses, such as one that would shadow a program of the machine, gets no launcher, with a line.
- Its text, from `baseline/launching/launcher_texts.py`, is a Bash script that calls `run.sh launch` with the profile's folder and the brand, and passes on the arguments it was started with. On Windows, a `.cmd` file beside it makes the same call through the Bash of Git for Windows.
- A brand without launch facts gets no launcher.
- When an earlier known profile has the same name, this profile gets no launcher.
- A file in `bin/` that the record does not list, or lists for another profile, is left alone, with a line.
- A recorded launcher of the profile that is not among the launchers it gets is removed, and so are the launchers of profiles whose folders are gone.
- A recorded launcher that changed since it was written is left in place when it would be removed, with a line.

Each launcher is recorded under `launchers` with its profile's folder, its brand, and the fingerprint of its text.

## The entry on the machine's path

With the first launcher, `put_on_path` of `baseline/launching/path_entry.py` puts the launcher folder on the machine's path, once:

- On macOS and Linux, it appends two lines, a comment and an `export PATH` line, to the shell's startup file under the home folder: `.zshrc` on macOS and for a zsh login shell on Linux, else `.bashrc`. A file that names the folder in a line of another form is the architect's own, and is left alone.
- On Windows, it appends the folder to the user's Path value, keeping its kind and its `%...%` references. A Path that names the folder already is left as it is.

The entry is recorded under `path`. Taking it off removes exactly what was appended and keeps the rest of the file byte for byte; a file whose lines were edited keeps them, with a line that names the lines to remove by hand.

## The desktop setting

When a brand's launch facts name a desktop variable, `set_desktop_setting` of `baseline/launching/desktop.py` points the brand's desktop app at a wired folder: on macOS and Linux with two lines in the shell's startup file, and on Windows as a variable of the user, whose earlier value is recorded. One setting is recorded per brand under `desktop`, and setting it again replaces it. `clear_desktop_settings` undoes one brand's setting or all, and `clear_profile_desktop_settings` undoes those that point at one profile. After either, the app must be quit completely and opened again.

## A launch

`run.sh launch --profile <folder> --brand <brand> -- [arguments...]`:

1. **Picks up a project's profile.** It looks for `.profile/profile.json` in the folder it starts in, never in a folder above. When the machine knows that folder, it is laid over the launched profile. When it does not, one line names it with the `register` call that adds it, and the launched profile is wired alone. The launched profile is never laid over itself.
2. **Wires** the profile for the brand (`connectors.md`), and prints the first wiring issues, up to `SHOWN_ISSUES` of `baseline/scripts/launch.py`, with the count of the rest and the log they are in. A wiring that raises stops the launch.
3. **Reads the launch facts** of the run. With none, nothing is started.
4. **Sets the variables** of the session and the profile's envs (below).
5. **Starts** the program of the launch facts, found on the path, with the agent's own arguments. Where the platform allows, the agent replaces the launch's process. On Windows, which has no such replacement that keeps the console, the launch waits for the agent and gives its exit code.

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
| `ENTRY_NAME_VARIABLE` | The entry name of the module whose script `run.sh run` starts. Only `run` sets it |

`SESSION_VARIABLES` lists them all, with the session's identifier of `lib/sessions/`, which is set at the start of a session and never by a launch. A launch first clears every variable of `SESSION_VARIABLES` that an earlier session left (`session_environment`), then sets its own. The variable that the launch facts name for the configuration folder is set to the wired folder too.

**The envs.** `env_variables` gives the profile's resolved envs that a launch sets, secret ones included, each as written. An env is skipped, with a line, when its name is no variable's name, when its value holds a null character, or when its name is one of the session's variables or the launch facts' variable, compared without case, since those win.

`run.sh run --wired` sets the same session variables from a wired folder, and `run.sh run --profile` sets the profile variables (`scripts.md`).
