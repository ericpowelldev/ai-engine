# Profiles

A profile is a folder with a `profile.json`. It lists which modules load, in which order, and with which settings, and an agent is launched from it. A profile can be anywhere on a machine, and an architect can have any number of them.

## The files of a profile

```
seed-swap/
├── profile.json             what makes the folder a profile
├── load-order.json          the modules that load, in order
├── module-config.json       the settings of the modules, and the envs
└── .local/                  what belongs to this machine only
    ├── load-order.json      this machine's part of the load order
    ├── module-config.json   this machine's part of the settings, and its secrets
    ├── wired/               the wired folders, by brand
    ├── state/               what each session leaves, by session
    └── modules/             each module's own data
```

Only `profile.json` is required. `load-order.json` and `module-config.json`, with their `.local/` parts, are described in `load-order-and-settings.md`. The engine writes `wired/`, `state/`, and `modules/`; an architect writes the rest.

`profile.json`:

```json
{
  "name": "seed-swap",
  "description": "Everyday work of a community seed library.",
  "brands": ["<brand>"]
}
```

| Field | What it is | When it is missing |
|---|---|---|
| `name` | The profile's name. It names the launchers, `<brand>-<profile name>`, and the profile's wired folders. Lowercase letters and digits joined by single hyphens | The folder's name |
| `description` | What the profile is for | Empty |
| `brands` | The brands of agent it gets a launcher for, one launcher each. No brand is a default | No launcher |
| `extends` | The one other profile it builds on, by the path of that profile's folder | It builds on the engine's own profile directly |

A path in `extends` is relative to the profile's folder, absolute, or from the home folder (`~/`). The name and the brands of a profile are never inherited from the profile it extends.

## The process folder

The engine's documents recommend the process folder, one folder for all of an architect's own profiles and modules, with the same structure on every machine: `profiles/` with one folder per profile, and `modules/` with one folder per module. A load order in `profiles/seed-swap/` then introduces a module with the path `../../modules/seed-library`, and `extends` names a sibling profile with `../seed-swap`, and both paths work on every machine. The engine requires no such folder and never looks for one. `examples/process-folder/` is a filled-in one.

## The chain

Every profile builds on the engine's own profile, in `<engine>/profiles/stock/`, which lists the stock modules in their tested order. A profile without `extends` builds on it directly. A profile with `extends` builds on the profile it names, whose own chain again ends at the engine's own profile:

```
engine's own profile  ←  seed-swap  ←  spring-swap
```

The chain is read from the engine's own profile to the launched one. Each profile's load order is laid over the list it inherits, and each profile's settings over the settings it inherits (`load-order-and-settings.md`). So a profile states only what differs, and every profile gets the stock modules of a later engine version by itself.

When `extends` leads to a folder with no usable `profile.json`, or back to a profile already in the chain, the chain goes on to the engine's own profile from there, with a warning.

## What the engine writes for a profile

Everything the engine writes for a profile is in the profile's `.local/` folder. Nothing of a profile is kept in a central place. `.local/` is never shared between machines.

- `wired/<brand>/<profile name>/` is the profile's wired folder for a brand: the folder the agent is pointed to. When the profile is launched in a project that has its own profile, the wired folder is `wired/<brand>/<project's profile name>/` (`project-profiles.md`). Each wired folder holds the files that the wiring writes, the wiring's log (`wiring-log.json`), the places file that scripts use to find the profile and the modules (`places.json`), and the launch facts that the brand's wiring handed (`launch-facts.json`).
- `state/` holds what each session leaves, one folder per session.
- `modules/<entry name>/` holds a module's own data for the profile, such as a record of usage, in a folder named after the module's entry in the load order.

A wired folder is written again at every wiring. A file that the wiring did not write is never written over.

## The engine's own `.local/`

The engine's folder has a `.local/` folder too, with only what the engine needs on this machine:

| Part | What it is |
|---|---|
| `bin/` | The launchers, one per profile and brand. The engine puts this folder on the machine's path once |
| `profiles.json` | The list of known profiles: the name and the folder of each profile that this machine has wired or registered. An entry whose folder is gone is removed, with one line that says so |
| `record.json` | The record of what was written outside the engine: each launcher, the entry on the machine's path, and each desktop-app setting, so that unwiring can take each back |

## Making a profile ready

A profile is ready to launch when it is known, wired for each brand it lists, and has its launchers. Three calls of the entry script make a profile ready:

| Call | What it does |
|---|---|
| `run.sh create-profile --folder <folder> --brand <brand>...` | Creates a profile from the template and makes it ready (`getting-started.md`) |
| `run.sh register <folder>` | Makes every profile under a folder ready, the folder itself included, never inside a `.local/` folder. A profile that lists no brand is only added to the known profiles |
| `run.sh wire --profile <folder> --brand <brand> [--project-profile <folder>] [--dry-run]` | Wires one profile for one brand, with a project's profile laid over it when given, then adds the profile to the known profiles and writes its launchers. With `--dry-run`, it writes nothing and lists the changes it would make |

`run.sh` is `<engine>/baseline/scripts/run.sh`. `register` is the call for a process folder copied to a new machine: it makes every profile in it ready at once. A launcher holds the paths of the engine and of its profile, so after either moves, the launchers are written again with `register` (`maintenance.md`).

`wire` prints the wired folder, one line per change, and one line per wiring issue.

## Launching

A launcher is a small script named `<brand>-<profile name>` in the engine's launcher folder. Started in any folder, it:

1. looks for a project's profile in the folder it starts in, and lays it over the launched profile when the engine knows it (`project-profiles.md`).
2. wires the profile for its brand, so that every change to the profile or its modules is in effect.
3. prints the first wiring issues, and says where the rest are: in the wiring's log of the wired folder.
4. starts the brand's agent on the wired folder, with the variables of the session and the profile's envs set. Arguments after the launcher's name go to the agent.

What to start, and the variable that names the agent's configuration folder, come from the brand's module: its wiring hands them as the launch facts. A brand for which no loaded module hands launch facts gets no launcher, with a line that says so.

When two known profiles have the same name, the one that was known first keeps its launchers, and the other gets none.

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

The variable that the brand's launch facts name is set to the wired folder too. A module's script started through `run.sh run` also gets `ENGINE_ENTRY_NAME`, the name of its module's entry in the load order. The session's identifier, `ENGINE_SESSION_ID`, is set at the start of a session, not by the launch.

### The envs of a session

A launch also sets every env of the profile, with a project's profile laid over it when one is picked up, for the agent and every script it starts (`load-order-and-settings.md` gives how envs merge). A secret env is set too: its value is withheld only from what the wiring writes, never from the session. Each value is set as written: a `~` or a relative path in it is not expanded.

The variables of the session above, and the variable that the launch facts name, win over an env of the same name, compared without case. Such an env is not set, and the launch prints a line that names it. So is an env whose name is not letters, digits, and underscores starting with a letter or an underscore, and an env whose value holds a null character.

Only a launch sets the envs. An agent started without a launcher, such as a desktop app pointed at a wired folder by the desktop setting, has none of them.

### The desktop setting

When a brand's agent has a desktop app, its launch facts can name the variable that points the app at a configuration folder. One call points the app at a profile's own wired folder for that brand:

```
"<engine>/baseline/scripts/run.sh" desktop set --profile <profile folder> --brand <brand>
```

The profile must be wired for the brand first. On macOS and Linux the setting is written into the shell's startup file, and on Windows as a variable of the user. It is recorded in the engine's `record.json`, and a later `desktop set` for the brand replaces it. `run.sh desktop clear [--brand <brand>]` undoes it, for one brand or for all. After either call, quit the desktop app completely and open it again.

## Warnings of a profile

Each is a wiring issue: the wiring goes on, and the agent still starts.

- A part of `profile.json` of the wrong form, such as `brands` that is not a list. That part is ignored.
- An `extends` that leads nowhere, or back to a profile already in the chain. The chain goes on to the engine's own profile.
- A brand in `brands` for which no loaded module hands launch facts. That brand gets no launcher.
- A name that is already a known profile's, or a launcher name that would shadow a program of the machine. No launcher is written.
- The warnings of the load order and the settings (`load-order-and-settings.md`).
