# Reaching the library

Every function of the library is imported by its folder and its file:

```python
from lib.<folder>.<file> import <function>
```

The import works because the engine's root is on the path of every Python program that the engine starts. A module's code needs no setup of its own to reach the library:

| Code of a module | How the engine's root reaches its path |
|---|---|
| A feature's connectors file, and the files it imports | The wiring runs inside the engine's entry script, `engine.py` at the engine's root, and Python puts the folder of the file it starts first on its path |
| A content-type's validator | The wiring loads it, so it runs inside the same program |
| A script named in `module.json` | The entry script's command `run` runs it with the import path set as a Python started with the engine's root on `PYTHONPATH` has it (`../../baseline/docs/scripts.md`) |
| A test | Each test file runs from the engine's root (`../../MAINTENANCE.md`), so the root is on the path |

A wiring builds the line that starts a module's script with `run_line` of `lib/runs/runs.py`, which states the wired folder and the module's folder, and `entry_script_path` of the same file gives the path of the entry script (`../../docs/modules.md`, *Scripts*).

The import path reaches the library only. A module's own files are imported in another way (`own-files.md`).
