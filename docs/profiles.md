# Profiles

A profile is a folder with a `profile.json`. It states which modules load, in which order, and with which settings, and an agent is launched from it. A profile can be anywhere on a machine, and an architect can have any number of them.

## The files of a profile

```
seed-swap/
├── profile.json             what makes the folder a profile, the same on every machine
└── .local/                  what belongs to this machine only
    └── env.json             this machine's envs and secrets
```

Only `profile.json` is required. `load-order-and-settings.md` shows a full one, and describes its modules, its load order, its limits, its configuration, and the envs.

```json
{
  "name": "seed-swap",
  "description": "Everyday work of a community seed library.",
  "modules": { "seed-library": "../../modules/seed-library" },
  "load_order": ["...", "seed-library"]
}
```

| Field of `profile.json` | What it is | When it is missing |
|---|---|---|
| `name` | The profile's label, and the second word of its launchers, `<brand>-<profile name>`. Lowercase letters and digits joined by single hyphens. Two profiles may have the same name | The folder's name, never the name of the profile it extends. So is a name whose env has no value |
| `description` | What the profile is for | Empty |
| `extends` | The one other profile it builds on, by the path of that profile's folder, in a form of `load-order-and-settings.md`. A relative path is from this profile's folder | It builds on the engine's own profile directly |
| `modules` | Short names for module folders (`load-order-and-settings.md`, *Names*) | Only the inherited names |
| `load_order` | The names of the modules that load, in order | The inherited order |
| `limits` | The limits on content that differ from the inherited ones (`load-order-and-settings.md`, *Limits*) | The inherited limits |
| `configuration` | By name, whether each module loads, and its feature switches and options | The inherited configuration |

## The process folder

One folder for all of an architect's own profiles and modules is recommended, with the same structure on every machine: `profiles/` with one folder per profile, and `modules/` with one folder per module. `modules` in `profiles/seed-swap/profile.json` then names a module as `../../modules/seed-library`, `extends` names a sibling profile as `../seed-swap`, and both paths work on every machine. A folder whose place differs between machines is named by an env (`load-order-and-settings.md`, *Envs in a profile*). The engine requires no such folder and never looks for one. `examples/process-folder/` is a filled-in one.

## The chain

Every profile builds on the engine's own profile, in `<engine>/profiles/stock/`, which lists the stock modules in alphabetical order. A profile with `extends` builds on the profile it names, whose own chain again ends at the engine's own profile:

```
engine's own profile  ←  seed-swap  ←  spring-swap
```

Each profile is laid over the one it builds on: its names, its load order, its limits, its configuration, and its envs. So a profile states only what differs, and it gets the stock modules of a later engine version by itself, unless its load order is written without `"..."` (`load-order-and-settings.md`).

When `extends` leads to a folder with no usable `profile.json`, or back to a profile already in the chain, the chain goes on to the engine's own profile from there, with a warning.

## Making a profile ready

A profile is ready to launch when this machine knows it, it is wired for each of its brands (`brands.md`), and it has its launchers. Three calls of `<engine>/engine.py`, started with Python, make a profile ready:

| Call | What it does |
|---|---|
| `engine.py create-profile --folder <folder> --name <name>` | Creates a profile from the template and makes it ready (`getting-started.md`) |
| `engine.py register <folder>` | Makes every profile under a folder ready, the folder itself included. It enters no `.local/` folder and follows no link to a folder. A project's `.profile/`, and a profile that loads no brand's module, is only added to the known profiles |
| `engine.py wire --profile <folder> --brand <brand> [--project-profile <folder>] [--dry-run]` | Wires one profile for one brand, with a project's profile laid over it when given, then adds the profile to the known profiles and writes its launchers. It prints the wired folder, each change, and each wiring issue. With `--dry-run`, it writes nothing and lists the changes it would make |

`register` is the call for a process folder copied to a new machine. It also adds to each profile's `.local/env.json` the names of the envs that are not stated there yet, and prints each name that is not set (`load-order-and-settings.md`, *A new machine*). A launcher holds the paths of the engine and of its profile, so after either moves, `register` writes the launchers again (`upkeep.md`).

A profile gets no launcher for a brand, with a line that says so, in these cases:

- No loaded module hands the brand's launch facts, which say what to start (`brands.md`).
- Another profile that the machine knew before has the same launcher name. The line names both folders.
- The launcher's name would shadow a program of the machine.

## Launching

A launcher is a small script named `<brand>-<profile name>` in the engine's launcher folder. Started in any folder, it:

1. looks for a project's profile in that folder, and lays it over the launched profile when the engine knows it (`project-profiles.md`).
2. wires the profile for its brand, so that every change to the profile or its modules is in effect.
3. prints the first wiring issues, and says where the rest are: in the wiring's log of the wired folder.
4. starts the brand's agent on the wired folder, with the variables of the session set, such as `ENGINE_PROFILE_FOLDER` and `ENGINE_WIRED_FOLDER` (`baseline/docs/launching.md` lists them). Arguments after the launcher's name go to the agent.

When the wiring fails, one line says why, and the agent starts with nothing wired.

Launching writes nothing outside the engine's folder and the profile's `.local/` folder: it sets none of the profile's envs into the agent's environment, and adds nothing to the machine's path.

### A desktop app

When a brand's agent has a desktop app, its launch facts can name the variable that points the app at a configuration folder. This call prints the line that points the app at a profile's own wired folder for that brand:

```
python3 "<engine>/engine.py" desktop --profile <profile folder> --brand <brand>
```

The profile must be wired for the brand first. The call writes nothing and records nothing. The architect adds the printed line: on macOS and Linux to the shell's startup file, and on Windows by running it, which sets a variable of the user. To undo it, the architect removes that line or that variable. After either change, quit the app completely and open it again.

## What the engine writes

Everything the engine writes for a profile is in the profile's own `.local/`, which is never shared between machines.

| Place in a profile's `.local/` | What it is |
|---|---|
| `env.json` | This machine's envs and secrets (`load-order-and-settings.md`) |
| `ai/<brand>/` | The profile's own wired folder for a brand: the folder the agent is pointed to (`wiring.md`) |
| `sessions/<unix start>-<session id>/` | What the engine and its modules keep for one session while it can be resumed, such as its values. The name is the time the session's folder was made, in seconds, and the agent's own identifier of the session. `engine-session` removes the folders that have long been unused, by its feature `cleanup` |
| `modules/<module name>/` | A module's own data for the profile, such as the record of usage of `engine-usage` (`modules.md`, *A module's data*) |
| `projects/<project key>/ai/<brand>/` | The wired folder for a brand when the profile is launched in a project that has its own profile (`project-profiles.md`) |
| `~tmp/` | The agent's temporary files, which the stock module `engine-session` tells it to put there. The engine writes nothing in it |

The engine's own folder has a `.local/` too, with only what the engine needs on this machine:

| Place in the engine's `.local/` | What it is |
|---|---|
| `bin/` | The launchers, one per profile and brand |
| `profiles.json` | The known profiles: the folder of each profile that this machine has wired or registered. An entry whose folder is gone is removed, with one line that says so |
| `record.json` | The record of each launcher written, so that unwiring can take each back |

## Wiring issues of a profile

- A part of `profile.json` of the wrong form, such as an `extends` that is not text. That part is ignored.
- An `extends` that leads nowhere, or back into the chain.
- The issues of the names, the load order, the limits, the configuration, and the envs (`load-order-and-settings.md`).
