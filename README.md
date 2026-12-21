# Engine

The engine turns an architect's content into the files that an agent reads, and launches the agent on them. The architect keeps the content in modules, lists the modules in a profile with their order and their settings, and starts the profile's launcher. The engine then wires the profile for one brand of agent: it runs the code of each module and writes a wired folder that the agent of that brand reads.

The engine is agent-agnostic. Its code and its documents name a brand of agent only in a module's `wiring/<brand>/` folders, and each brand it wires for has a module of its own, named `agent-<brand>` (`docs/brands.md`). The engine comes with stock modules and the engine's own profile, which every profile builds on. An architect adds profiles and modules of their own, outside the engine's folder. `docs/principles.md` names the rules of its design.

## What sits here

- `engine.py` is the engine's entry script: every call of the engine, from creating a profile to running a module's script, starts it.
- `baseline/` is the engine's core: it reads a profile, orders its modules, collects what they bring, wires them for a brand, and launches an agent. It has its own README.
- `lib/` is the engine's library of functions that the baseline and the modules share. It has its own README.
- `modules/` holds the stock modules, the modules that come with the engine. It has its own README.
- `profiles/` holds the engine's own profile. It has its own README.
- `templates/` holds the starting points of a new profile and of a new module. It has its own README.
- `examples/` holds examples to learn from, a filled-in process folder, a project with its own profile, and an atlas. It has its own README.
- `docs/` explains the engine and how an architect uses it, one document per topic, listed in its README.
- `__tests__/` holds the tests that check something across the whole engine: end-to-end sessions, the examples, the audit items of every module, and the sweep.
- `__fixtures__/` holds the made-up data that the tests of `__tests__/` read.
- `MAINTENANCE.md` says how the engine as a whole is maintained, tested, and audited.
- `changelog.md` says what each version of the engine changes.
- `version.json` states the engine's version.
- `version-forms.json` records the forms of the modules' options and content-types with the version (`modules/maintenance-engine/docs/version-forms.md`).
- `LICENSE` states the terms under which the engine is shared.
- `.gitignore` keeps what the engine writes for one machine out of version control: `.local/`, Python's caches, the temporary file of an interrupted write, and the files that macOS adds to a folder.
- `.local/`, on a machine where the engine has wired a profile, holds what the engine needs on that machine: the launchers, the list of known profiles, and the record of the launchers it wrote (`docs/profiles.md`). It is never shared between machines.

## How to start

`docs/getting-started.md` goes from a cloned engine to a first session in six steps.
