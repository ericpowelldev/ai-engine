# Getting started

The shortest path from nothing to a session of an agent. In the calls, each `<placeholder>` is a value you fill in.

## What a machine needs

- **Python,** at or above the version that `baseline/features/entry/python_version.py` states. The engine's entry script, `<engine>/engine.py`, and the launchers run on it.
- **git,** to clone the engine and to pull a later version of it (`upkeep.md`).
- **The agent** of the brand you use, installed and on the machine's path.

## 1. Clone the engine

```
git clone <engine repository> <engine>
```

The engine works from any folder. Your own profiles and modules stay outside it.

## 2. Make the process folder

One folder for all of your own profiles and modules, the process folder, is recommended (`profiles.md`), and any place works:

```
seed-work/
├── profiles/      one folder per profile
└── modules/       one folder per module
```

Each profile gets a `.local/` folder for what belongs to one machine only, so a process folder under version control ignores it with one line, `.local/`, in its `.gitignore`.

## 3. Know the brands

The engine wires for each brand of agent that has a module `agent-<brand>` in `<engine>/modules/`. The README of that module's feature `launching`, `<engine>/modules/agent-<brand>/features/launching/wiring/<brand>/README.md`, shows the exact call below and the name of the launcher it writes. A profile gets a launcher for each of these brands, unless it turns the brand's module off or leaves it out of its load order.

## 4. Create a profile

```
python3 "<engine>/engine.py" create-profile --folder <process folder>/profiles/<name> --name <name>
```

On Windows, the call starts with `py` in place of `python3`.

The folder must be missing or empty, and the folder above it must exist. The name is the second word of the profile's launchers: lowercase letters and digits joined by single hyphens. `--description <text>` says what the profile is for, and `--extends <profile folder>` names another profile that this one builds on.

The call creates the profile from the engine's template, adds it to the list of known profiles, wires it for each brand, and writes a launcher for each into the engine's launcher folder. It prints each launcher's name and how to start it. A profile that extends no other loads the stock modules with their default settings.

## 5. Put the launcher folder on the path

The engine never changes the machine's path. While the launcher folder is not on it, the call prints the one line that puts it there. Add that line once per machine: on macOS and Linux to the shell's startup file, on Windows by running it in PowerShell. Then open a new terminal, since one that was open before does not see the change.

## 6. Start the launcher

In any folder:

```
<brand>-<profile name>
```

The launcher wires the profile again, so every change to the profile or to its modules is in effect, then starts the agent on the wired folder (`profiles.md`, *Launching*).

## Another machine

A profile is the same on every machine. Copy the process folder and run `engine.py register <process folder>`: it adds to each profile's `.local/env.json` the name of each env that is not stated yet, and prints each one that is not set, with its description. Fill in the values and run it again (`load-order-and-settings.md`, *A new machine*).

## Next steps

- **A module of your own:** `writing-a-module.md`.
- **Settings and a module for one project:** `project-profiles.md`.
- **What comes with the engine,** and how to turn a module or a feature off: `stock-modules.md` and `load-order-and-settings.md`.
- **A later engine version, the doctor, and undoing what the engine wrote:** `upkeep.md`.
