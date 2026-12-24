# Engine

The engine turns an architect's content into the files that an AI agent reads, and launches the agent on them.

The architect writes content in modules, lists the modules in a profile with their order and settings, and starts the profile's launcher. The engine then wires the profile for one brand of agent: it runs the code of each module and writes a wired folder, which the agent of that brand reads. The engine comes with stock modules and with its own profile, which lists them and on which every profile builds. The architect's own profiles and modules sit outside the engine's folder.

The engine is agent-agnostic. Only a module's `wiring/<brand>/` folders hold code or words of one brand, and each brand that the engine wires for has a module of its own, named `agent-<brand>` (`docs/brands.md`). `docs/principles.md` gives the rules of the design.

## Setting up

You keep your own profiles and modules in one folder, the process folder, with the engine in it as `engine/`. A profile is one way that you work with an agent. The command `setup` makes the process folder ready on a machine, and writes a launcher for each profile: a command that starts the agent on it. In the commands, each `<placeholder>` is a value you fill in.

The machine needs Python (`docs/getting-started.md` says from which version), git, and the agent you use, installed and on the path. On Windows, write `py` in place of `python3`.

### A new start

```
git clone <engine repository> <process folder>/engine
cd <process folder>
python3 engine/engine.py setup .
```

`setup` asks for what it needs, and makes your first profile. Then open a new terminal and start the launcher it names, `<brand>-<profile name>`.

### Another machine, for a process folder you already have

Put the process folder on the machine, then clone the engine into it and run the same command:

```
cd <process folder>
git clone <engine repository> engine
python3 engine/engine.py setup .
```

### After a move, or a change of a machine's values

```
cd <process folder>
python3 engine/engine.py setup .
```

### For an agent

- **Without a terminal, `setup` never asks.** It stops, or lists what is left to do.
- **Give the answers as arguments:** `--name <name>` names the first profile, `--machine <name>` names this machine, `--set <NAME>=<value>` gives a value for every profile and `--set <profile name>:<NAME>=<value>` for one, `<NAME>=` with no value says that the machine has none, `--default-profile <profile name>` names the machine's default profile, and `--yes` accepts the change to the machine.
- **A secret is refused in `--set`.** A person runs `setup` in a terminal, which asks for it without showing it, or writes it under `secrets` in the profile's `.local/env.json`, or it comes from an environment variable of its name.
- **The exit code** is zero when only a new terminal, the logins, and sharing the machine file are left. Otherwise it is not zero, and the output lists what is left.

### What it changes on the machine

Outside the process folder and the engine's folder, `setup` changes only the machine's path, so that the launchers start in any folder, and, when you name a default profile, the variable of the agent's desktop app and a shell function, or an alias in PowerShell, that starts that profile's launcher for the agent's own command. It shows the lines and asks first. `python3 engine/engine.py unwire --all` takes the change back.

`docs/getting-started.md` says what each step does.

## What sits here

| Place | What it is |
|---|---|
| `engine.py` | The entry script: every call of the engine starts it, from creating a profile to running a module's script |
| `baseline/` | The core: it reads a profile, orders its modules, collects what they bring, wires them for a brand, launches an agent, and sets up a process folder |
| `lib/` | The functions that the baseline and the modules share |
| `modules/` | The stock modules |
| `profiles/` | The engine's own profile |
| `templates/` | The starting points of a new process folder, profile, and module |
| `examples/` | A filled-in process folder, a project with its own profile, and an atlas |
| `docs/` | How the engine works and how an architect uses it, one document per topic |
| `__tests__/` | The tests of the engine as a whole: end-to-end sessions, the examples, every module's audit items, and the sweep for words of a brand |
| `__fixtures__/` | The made-up data that those tests read |
| `MAINTENANCE.md` | How the engine is maintained, tested, and audited |
| `changelog.md` | What each version of the engine holds |
| `version.json` | The engine's version |
| `version-forms.json` | The engine's forms in that version, such as each module's options (`modules/maintenance/docs/version-forms.md`) |
| `LICENSE` | The terms under which the engine is shared |
| `.gitignore` | Leaves out of version control what the engine writes for one machine: `.local/`, Python's caches, the temporary file of an interrupted write, and the files that macOS adds to a folder |
| `.local/` | On a machine where the engine has wired a profile: the launchers, the known profiles, and the record of what was written and changed (`docs/profiles.md`). It is never shared between machines |

Each of these folders but the last and those of the tests has a `README.md`.
