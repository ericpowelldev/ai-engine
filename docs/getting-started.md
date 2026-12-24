# Getting started

The way from nothing to a session of an agent. `README.md` at the engine's root has the commands to copy, what a machine needs, and how an agent runs them without a terminal. This document says what each step does. In the calls, each `<placeholder>` is a value you fill in, and on Windows a call starts with `py` in place of `python3`. The engine runs on a Python at or above the version that `baseline/features/entry/python_version.py` states.

## The process folder

One folder for all of your own profiles and modules, the process folder, with the engine in it:

```
seed-work/
├── engine/        the engine, a git repository of its own
├── profiles/      one folder per profile
├── modules/       one folder per module
├── machines/      one file per machine, with that machine's values
└── .gitignore     leaves out `.local/` and `engine/`
```

The engine works from any folder, so it can also sit outside the process folder. You need not make any of this by hand: in a folder that holds no profile, `setup` makes `profiles/`, `modules/`, and `.gitignore`, and a folder with other files gets only what it lacks. `machines/` comes with the first machine file.

## What `setup` does

```
python3 "<engine>/engine.py" setup <process folder>
```

1. **Makes a first profile** when the folder has none. It takes the name from `--name`, or asks for it: lowercase letters and digits joined by single hyphens.
2. **Finds this machine's file** in `machines/`, or starts a new one, and states there what the machine runs on (`load-order-and-settings.md`, *Machine files*).
3. **Fills in the values** that the profiles need on this machine, and asks for each one that nothing states (`load-order-and-settings.md`, *A new machine*).
4. **Makes each profile ready:** known to this machine, wired, and with its launchers (`profiles.md`, *Making a profile ready*). A project's `.profile/` is left out, and so is a profile that the machine file's `profiles_used` does not name.
5. **Puts the launchers on the path,** after showing the change and asking (`profiles.md`, *The change to the machine*). The change also holds what the default profile brings: the desktop app's variable and the function of the agent's own command (`profiles.md`, *The default profile*).
6. **Reports** each profile as ready or not, then what is left to do.

Run it again at any time. It asks only for what is still open, and an interrupted run keeps what was answered. `python3 "<engine>/engine.py" setup --help` lists its arguments.

## The brands

The engine wires for each brand of agent that has a module `agent-<brand>` in `<engine>/modules/`. The README of that module's feature `launching`, `<engine>/modules/agent-<brand>/features/launching/wiring/<brand>/README.md`, says what a launcher of the brand starts and what it is named. A profile gets a launcher for each of these brands, unless it turns the brand's module off or leaves it out of its load order.

## Start the launcher

Open a new terminal, since one that was open before does not see a change of the path. Then, in any folder:

```
<brand>-<profile name>
```

The first start of each launcher is where you log in to the agent. The launcher wires the profile again, so every change to the profile or to its modules is in effect, then starts the agent on the wired folder (`profiles.md`, *Launching*).

## A further profile

```
python3 "<engine>/engine.py" create-profile --folder <process folder>/profiles/<name> --name <name>
```

The folder must be missing or empty, and the folder above it must exist. `--description <text>` says what the profile is for, and `--extends <profile folder>` names another profile that this one builds on.

The call creates the profile from the engine's template, adds it to the list of known profiles, wires it for each brand, and writes its launchers. A profile that extends no other loads the stock modules with their default settings. Run `setup` again when the new profile needs values of the machine. When the machine's file has `profiles_used`, first add the profile's name to that list, since `setup` skips a profile that the list does not name.

## Next steps

- **A module of your own:** `writing-a-module.md`.
- **Settings and a module for one project:** `project-profiles.md`.
- **What comes with the engine,** and how to turn a module or a feature off: `stock-modules.md` and `load-order-and-settings.md`.
- **A later engine version, the doctor, moving, and undoing what the engine wrote:** `upkeep.md`.
