# Getting started

The shortest path from nothing to a session of an agent: clone the engine, make one folder for your own profiles and modules, create a profile with one call, and start its launcher.

In the calls below, `<engine>` stands for the folder the engine is cloned into, and each other `<placeholder>` is a value you fill in. A path to a part of the engine, such as `examples/process-folder/`, is relative to the engine's folder.

## What a machine needs

- **Bash.** The engine's entry script, `<engine>/baseline/scripts/run.sh`, is a Bash script. On Windows, the launchers start it with Git for Windows' bash.
- **Python.** The entry script looks for `python3`, `python`, then `py`, and takes the first one at or above the oldest version that `baseline/scripts/python_version.py` states.
- **git,** to clone the engine and to pull a later version of it (`maintenance.md`).
- **The agent** of the brand you use, installed and on the machine's path.

## 1. Clone the engine

Clone the engine's repository into any folder:

```
git clone <engine repository> <engine>
```

The engine works from wherever it is. Your own profiles and modules stay outside it.

## 2. Make the process folder

Keep all of your own profiles and modules in one folder, with the same structure on every machine:

```
seed-work/
├── profiles/      one folder per profile
└── modules/       one folder per module
```

Relative paths inside this folder then work on every machine, so the folder can be shared or kept in version control like any other. Each profile gets a `.local/` folder for what belongs to one machine only, so a version-controlled process folder ignores it with one line, `.local/`, in its `.gitignore`. The engine requires no such folder and never looks for one; the documents call it the process folder. `examples/process-folder/` is a filled-in one to learn from.

## 3. Choose a brand

A brand is a brand of agent. The brands the engine wires for are its modules named `agent-<brand>`, in `<engine>/modules/`: one module per brand. For a brand, `<engine>/modules/agent-<brand>/wiring/<brand>/README.md` shows the exact start: the call below with the brand filled in, and the name of the launcher it writes.

## 4. Create a profile

A profile lists which modules load, in which order, and with which settings (`profiles.md`). One call creates it:

```
"<engine>/baseline/scripts/run.sh" create-profile --folder <process folder>/profiles/<name> --brand <brand>
```

The call:

1. creates the profile in the folder from the engine's template. The folder must be missing or empty, and the folder above it must exist.
2. adds the profile to the engine's list of known profiles.
3. wires the profile for each brand it lists: it writes the wired folder that the agent reads.
4. writes a launcher for each brand, and puts the engine's launcher folder on the machine's path the first time.

It prints the name of each launcher and how to start it. A profile created this way builds on the engine's own profile, so it loads the stock modules that the engine's own profile turns on, with their settings.

Options of the call:

| Option | What it sets |
|---|---|
| `--folder <folder>` | The profile's folder. Required |
| `--brand <brand> [<brand>...]` | The brands it gets a launcher for, one or more. Required |
| `--name <name>` | The profile's name, by default the folder's name. A name is lowercase letters and digits joined by single hyphens, and no other known profile has it |
| `--description <text>` | What the profile is for |
| `--extends <profile folder>` | Another profile that this one builds on |

## 5. Open a new terminal

The first launcher puts the engine's launcher folder on the machine's path, through two lines at the end of the shell's startup file, or on Windows in the user's path. A terminal that was open before does not see it. When the call prints that the folder was just put on the path, open a new terminal.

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
- **Upkeep:** a later engine version, the doctor, and undoing what the engine wrote (`maintenance.md`).
