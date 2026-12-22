# Engine

The engine turns an architect's content into the files that an AI agent reads, and launches the agent on them.

The architect writes content in modules, lists the modules in a profile with their order and settings, and starts the profile's launcher. The engine then wires the profile for one brand of agent: it runs the code of each module and writes a wired folder, which the agent of that brand reads. The engine comes with stock modules and with its own profile, which lists them and on which every profile builds. The architect's own profiles and modules sit outside the engine's folder.

The engine is agent-agnostic. Only a module's `wiring/<brand>/` folders hold code or words of one brand, and each brand that the engine wires for has a module of its own, named `agent-<brand>` (`docs/brands.md`). `docs/principles.md` gives the rules of the design.

`docs/getting-started.md` goes from a clone to a first session.

## What sits here

| Place | What it is |
|---|---|
| `engine.py` | The entry script: every call of the engine starts it, from creating a profile to running a module's script |
| `baseline/` | The core: it reads a profile, orders its modules, collects what they bring, wires them for a brand, and launches an agent |
| `lib/` | The functions that the baseline and the modules share |
| `modules/` | The stock modules |
| `profiles/` | The engine's own profile |
| `templates/` | The starting points of a new profile and of a new module |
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
| `.local/` | On a machine where the engine has wired a profile: the launchers, the known profiles, and the record of the launchers written (`docs/profiles.md`). It is never shared between machines |

Each of these folders but the last and those of the tests has a `README.md`.
