# The baseline's documents

How the code of the baseline works, for whoever changes it. The engine's `docs/` say what each mechanism is, how an architect uses it, and the forms that a module's code is written against. These documents add what a change of the code needs beyond that.

In these documents, `<engine>` stands for the engine's folder, and a path to a part of the engine is relative to it. A value that the code holds, such as an exit code or a limit, is named by its constant and its file, never typed.

The code sits in `baseline/features/`, one folder per mechanism:

| Folder | What its code does | Document |
|---|---|---|
| `entry/` | The scripts that `engine.py` runs by their words, and the helpers they share | `scripts.md` |
| `creating/` | Creates a process folder, a profile, or a module from the engine's templates, and writes a project's `.profile/` | `scripts.md` |
| `profiles/` | Reads a profile: its chain, its load order, its configuration, its envs, and the known profiles | `profiles.md` |
| `modules/` | Reads a `module.json`, checks the engine version it was written for, and imports a module's code | `profiles.md`, `connectors.md` |
| `wiring/` | Runs the loaded modules' connectors for one brand through the phases | `connectors.md` |
| `issues/` | Collects the wiring issues | `connectors.md` |
| `content/` | Gathers and routes the content, collects the texts of a session, and runs the content steps | `content.md` |
| `amendments/`, `placeholders/` | The baseline's own content steps, and the content-type `amendments` | `content.md` |
| `wired_folder/` | Places, writes, logs, and unwires a wired folder, with the places file | `wired-folder.md` |
| `outside_changes/` | Reports the changes of a wired folder that the wiring did not make | `wired-folder.md` |
| `launching/` | Makes a profile ready, writes the launchers, sets the variables of a session, and changes the machine | `launching.md` |
| `machines/` | Reads, matches, and writes the machine files of a process folder | `scripts.md` |
| `setup/` | The steps of `setup`: the first profile, this machine's file, the profiles in use, the values, the default profile, and the change to the machine | `scripts.md` |

Beside them, `baseline/file_names.py` has the names of the files and folders of the engine, a profile, and a module, `baseline/module.json` the baseline's options and features, and `baseline/audit/items.json` the questions that an audit asks of the content that the baseline handles.
