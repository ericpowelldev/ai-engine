# Getting started

The shortest path from nothing to a session of an agent: clone the engine, make one folder for your own profiles and modules, create a profile with one call, and start its launcher.

In the calls below, `<engine>` stands for the folder the engine is cloned into, and each other `<placeholder>` is a value you fill in. A path to a part of the engine, such as `examples/process-folder/`, is relative to the engine's folder.

## What a machine needs

- **Python,** at or above the oldest version that `baseline/scripts/python_version.py` states. The engine's entry script, `<engine>/engine.py`, is a Python script, and the launchers start it with Python.
- **git,** to clone the engine and to pull a later version of it (`upkeep.md`).
- **The agent** of the brand you use, installed and on the machine's path.

## 1. Clone the engine

Clone the engine's repository into any folder:

```
git clone <engine repository> <engine>
```

The engine works from wherever it is. Your own profiles and modules stay outside it.

## 2. Make the process folder

One folder for all of your own profiles and modules, the process folder, is recommended (`profiles.md`, *The process folder*); any place works:

```
seed-work/
├── profiles/      one folder per profile
└── modules/       one folder per module
```

Each profile gets a `.local/` folder for what belongs to one machine only, so a version-controlled process folder ignores it with one line, `.local/`, in its `.gitignore`. `examples/process-folder/` is a filled-in one to learn from.

## 3. Choose a brand

A brand is a brand of agent. The brands the engine wires for are its modules named `agent-<brand>`, in `<engine>/modules/`: one module per brand. For a brand, `<engine>/modules/agent-<brand>/wiring/<brand>/README.md` shows the exact start: the call below with the brand filled in, and the name of the launcher it writes.

## 4. Create a profile

A profile lists which modules load, in which order, and with which settings (`profiles.md`). One call creates it:

```
python3 "<engine>/engine.py" create-profile --folder <process folder>/profiles/<name> --name <name> --brand <brand>
```

On Windows, the call starts with `py` in place of `python3`.

The call:

1. creates the profile in the folder from the engine's template. The folder must be missing or empty, and the folder above it must exist.
2. adds the profile's folder to the engine's list of known profiles.
3. wires the profile for each brand it lists: it writes the wired folder that the agent reads.
4. writes a launcher for each brand into the engine's launcher folder.

It prints the name of each launcher and how to start it, and, while the engine's launcher folder is not on the machine's path, the one line to add for it (step 5). A profile created this way builds on the engine's own profile, so it loads the stock modules that the engine's own profile turns on, with their settings.

Options of the call:

| Option | What it sets |
|---|---|
| `--folder <folder>` | The profile's folder. Required |
| `--brand <brand> [<brand>...]` | The brands it gets a launcher for, one or more. Required |
| `--name <name>` | The profile's name: its label, and the second word of its launchers. Lowercase letters and digits joined by single hyphens. Required. Two profiles may share a name (`profiles.md`, *Launching*) |
| `--description <text>` | What the profile is for |
| `--extends <profile folder>` | Another profile that this one builds on |

## 5. Put the launcher folder on the path

The engine does not put its launcher folder on the machine's path. While the engine's launcher folder is not on the machine's path, the create call prints the one line that puts it there. Add that line once per machine: on macOS and Linux to the end of the shell's startup file, on Windows to the user's path. Then open a new terminal, since a terminal that was open before does not see the change.

## 6. Start the launcher

A launcher is named `<brand>-<profile name>`. Start it in any folder:

```
<brand>-<profile name>
```

The launcher wires the profile again, so every change to the profile or to its modules is in effect, then starts the agent on the wired folder. Arguments after the launcher's name go to the agent. When the folder it starts in has a project's profile, the launcher lays that profile over its own (`project-profiles.md`).

## Next steps

- **A module of your own:** content, procedures, and scripts that the engine wires for the agent (`writing-a-module.md`, `modules.md`).
- **A project's profile:** settings and a module for one project, picked up by any launcher started in the project (`project-profiles.md`).
- **The stock modules:** what comes with the engine, and how to turn a stock module off or move it (`stock-modules.md`, `load-order-and-settings.md`).
- **Upkeep:** a later engine version, the doctor, and undoing what the engine wrote (`upkeep.md`).
