# Profiles

A profile is a folder with a `profile.json`. It lists which modules load, in which order, and with which settings, and an agent is launched from it. A profile can be anywhere on a machine, and an architect can have any number of them.

## The files of a profile

```
seed-swap/
├── profile.json             what makes the folder a profile
├── load-order.json          the modules that load, in order, with their settings
├── envs.json                the envs, and which envs are secrets
└── .local/                  what belongs to this machine only
    ├── load-order.json      this machine's part of the load order, with secret settings
    ├── envs.json            this machine's envs, and the values of secret envs
    ├── wired/               the profile's own wired folders, by brand
    ├── projects/            the wired folders of each project it is launched in
    ├── state/               what each session leaves, by session
    ├── ~tmp/                the agent's temporary files
    └── modules/             each module's own data
```

Only `profile.json` is required. `load-order.json` and `envs.json`, with their `.local/` parts, are described in `load-order-and-settings.md`. The engine writes `wired/`, `projects/`, `state/`, and `modules/`, the agent writes `~tmp/`, and an architect writes the rest.

`profile.json`:

```json
{
  "name": "seed-swap",
  "description": "Everyday work of a community seed library."
}
```

| Field | What it is | When it is missing |
|---|---|---|
| `name` | The profile's label, and the second word of its launchers, `<brand>-<profile name>`. Lowercase letters and digits joined by single hyphens. Two profiles may have the same name | The folder's name |
| `description` | What the profile is for | Empty |
| `extends` | The one other profile it builds on, by the path of that profile's folder | It builds on the engine's own profile directly |

A path in `extends` is written in one of the four forms of a path (`load-order-and-settings.md`), and a relative one is from the profile's folder. The name of a profile is never inherited from the profile it extends.

## The process folder

The engine's documents recommend the process folder, one folder for all of an architect's own profiles and modules, with the same structure on every machine: `profiles/` with one folder per profile, and `modules/` with one folder per module. A load order in `profiles/seed-swap/` then introduces a module with the path `../../modules/seed-library`, and `extends` names a sibling profile with `../seed-swap`, and both paths work on every machine. The engine requires no such folder and never looks for one. `examples/process-folder/` is a filled-in one.

## The chain

Every profile builds on the engine's own profile, in `<engine>/profiles/stock/`, which lists the stock modules in their tested order. A profile without `extends` builds on it directly. A profile with `extends` builds on the profile it names, whose own chain again ends at the engine's own profile:

```
engine's own profile  ←  seed-swap  ←  spring-swap
```

The chain is read from the engine's own profile to the launched one. Each profile's load order, with the settings in its entries, is laid over the list it inherits, and each profile's envs over the envs it inherits (`load-order-and-settings.md`). So a profile states only what differs, and every profile gets the stock modules of a later engine version by itself.

When `extends` leads to a folder with no usable `profile.json`, or back to a profile already in the chain, the chain goes on to the engine's own profile from there, with a warning.

## What the engine writes for a profile

Everything the engine writes for a profile is in the profile's `.local/` folder. Nothing of a profile is kept in a central place. `.local/` is never shared between machines.

- `wired/<brand>/` is the profile's own wired folder for a brand: the folder the agent is pointed to.
- `projects/<project key>/wired/<brand>/` is the wired folder for a brand when the profile is launched in a project that has its own profile (`project-profiles.md`). The project key is made from the project's folder as a module key is (`modules.md`).
- Each wired folder holds the files that the wiring writes, the wiring's log (`wiring-log.json`), the places file that scripts use to find the profile and the modules (`places.json`), and the launch facts that the brand's wiring handed (`launch-facts.json`).
- `state/` holds what each session leaves, one folder per session.
- `~tmp/` holds the temporary files of the agent, which the module `session-wrap` tells it to put there. The engine writes nothing in it.
- `modules/<module key>/` holds a module's own data for the profile, such as a record of usage. Its module key is made from the module's folder (`modules.md`), so two modules whose folders share a final name never share a data folder.

A wired folder is written again at every wiring. A file that the wiring did not write is never written over.

## The engine's own `.local/`

The engine's folder has a `.local/` folder too, with only what the engine needs on this machine:

| Part | What it is |
|---|---|
| `bin/` | The launchers, one per profile and brand. The architect puts this folder on the machine's path once, with the line that the create call prints (`getting-started.md`) |
| `profiles.json` | The list of known profiles: the folder of each profile that this machine has wired or registered. A profile's name is read from its `profile.json`. An entry whose folder is gone is removed, with one line that says so |
| `record.json` | The record of each launcher written, so that unwiring can take each back |

## Making a profile ready

A profile is ready to launch when it is known, wired for each of its brands, and has its launchers. Three calls of the entry script make a profile ready:

| Call | What it does |
|---|---|
| `engine.py create-profile --folder <folder> --name <name>` | Creates a profile from the template and makes it ready (`getting-started.md`) |
| `engine.py register <folder>` | Makes every profile under a folder ready, the folder itself included, never inside a `.local/` folder. A project's `.profile/`, and a profile that loads no agent module, is only added to the known profiles |
| `engine.py wire --profile <folder> --brand <brand> [--project-profile <folder>] [--dry-run]` | Wires one profile for one brand, with a project's profile laid over it when given, then adds the profile to the known profiles and writes its launchers. With `--dry-run`, it writes nothing and lists the changes it would make |

`engine.py` is `<engine>/engine.py`, started with Python (`getting-started.md`). `register` is the call for a process folder copied to a new machine: it makes every profile in it ready at once. A launcher holds the paths of the engine and of its profile, so after either moves, the launchers are written again with `register` (`upkeep.md`).

`wire` prints the wired folder, one line per change, and one line per wiring issue.

## Launching

A launcher is a small script named `<brand>-<profile name>` in the engine's launcher folder. Started in any folder, it:

1. looks for a project's profile in the folder it starts in, and lays it over the launched profile when the engine knows it (`project-profiles.md`).
2. wires the profile for its brand, so that every change to the profile or its modules is in effect.
3. prints the first wiring issues, and says where the rest are: in the wiring's log of the wired folder.
4. starts the brand's agent on the wired folder, with the variables of the session set. Arguments after the launcher's name go to the agent.

Launching writes nothing outside the engine's folder and the profile's `.local/` folder: it sets no env into the agent's environment and adds nothing to the machine's path.

What to start, and the variable that names the agent's configuration folder, come from the brand's module: its wiring hands them as the launch facts. A brand for which no loaded module hands launch facts gets no launcher, with a line that says so.

When two known profiles would get one launcher name, the profile listed first in the known profiles gets the launcher, and the other gets none, with one issue that names both profile folders.

### The variables of a session

A launch clears the variables that an earlier session left, then sets these for the agent and every script it starts:

| Variable | Value |
|---|---|
| `ENGINE_PROFILE_FOLDER` | The launched profile's folder |
| `ENGINE_PROJECT_PROFILE_FOLDER` | The folder of the project's profile laid over it, unset when there is none |
| `ENGINE_WIRED_FOLDER` | The wired folder that the agent reads |
| `ENGINE_LAUNCHED_WIRED_FOLDER` | The wired folder that the launcher wired, set only by a launch |
| `ENGINE_ROOT` | The engine's folder |
| `ENGINE_BRAND` | The brand of the agent |

The variable that the brand's launch facts name is set to the wired folder too. A module's script started through `engine.py run` also gets `ENGINE_MODULE_FOLDER`, the real path of its module's folder, `PYTHONPATH` set to the engine's folder, and the profile's envs (below). The session's identifier, `ENGINE_SESSION_ID`, is set at the start of a session, not by the launch.

### The envs of a session

The profile's envs, with a project's profile's envs laid over them when one is picked up, reach only the scripts that the engine runs through `engine.py run` (`load-order-and-settings.md` gives how envs merge). A launch sets none of them into the agent's environment, so a secret env never enters it. A secret env's value is also withheld from what the wiring writes. Each value is set as written: a `~` or a relative path in it is not expanded.

No env replaces a variable of the session above, or a variable of the machine that `MACHINE_VARIABLES` in `baseline/launching/variables.py` lists, compared without case. Such an env is not set for the script. Neither is an env whose name is not letters, digits, and underscores starting with a letter or an underscore, or an env whose value holds a null character.

### The desktop setting

When a brand's agent has a desktop app, its launch facts can name the variable that points the app at a configuration folder. One call prints the line that points the app at a profile's own wired folder for that brand:

```
python3 "<engine>/engine.py" desktop --profile <profile folder> --brand <brand>
```

The profile must be wired for the brand first. The call writes nothing and records nothing: the architect adds the printed line, on macOS and Linux to the shell's startup file, and on Windows as a variable of the user. To undo it, the architect removes that line. After either change, quit the desktop app completely and open it again.

## Wiring issues of a profile

- A part of `profile.json` of the wrong form, such as an `extends` that is not text. That part is ignored.
- An `extends` that leads nowhere, or back to a profile already in the chain. The chain goes on to the engine's own profile.
- An agent module whose wiring hands no launch facts. Its brand gets no launcher.
- A launcher name that two known profiles would get (above).
- A launcher name that would shadow a program of the machine. No launcher is written.
- The wiring issues of the load order and the settings (`load-order-and-settings.md`).
