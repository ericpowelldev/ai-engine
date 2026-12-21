# Baseline

The baseline is the code of the engine's mechanisms: it reads a profile, orders its modules, collects what they bring, runs their wiring for one brand of agent, and launches that agent.

- `scripts/` has the entry script `run.sh` and the scripts it runs by their words.
- `profiles/` reads a profile: its chain, its load order, its settings, and the profiles this machine knows.
- `modules/` reads a module's `module.json` and checks the engine version it was written for.
- `content/` gathers the content of each type from the loaded modules, and runs the content steps.
- `contributions/` collects the procedures, the always-on text, and the content loaded on demand.
- `connectors/` runs the loaded modules' connectors for one brand through the phases of a wiring.
- `wired_folder/` writes into a wired folder, with the wiring's log and the places file, and unwires it.
- `launching/` writes the launchers, the entry on the machine's path, and the desktop-app setting, and sets the variables of a session.
- `creating/` creates a profile or a module from the engine's templates, and writes a project's `.profile/`.
- `issues/` collects the wiring issues and warnings.
- `file_names.py` states the names of the files and folders of the engine, a profile, and a module.
- `__tests__/` has the tests of `file_names.py` and the helpers that the engine's tests share. Each folder of code has its own tests beside it.
- `docs/` explains each mechanism in the detail that a person needs who maintains the baseline or writes a module's wiring against it.
- `MAINTENANCE.md` says how the baseline is tested, and what modules rely on that a change keeps.
