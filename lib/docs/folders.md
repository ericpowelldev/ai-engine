# The library's folders

Each folder of the library's code holds the functions of one topic, imported as `lib.<folder>.<file>` (`imports.md`).

- `files/` writes a file whole in one step, reads and renders a JSON object, compares a text with the disk, holds a lock through a lock folder, and loads a Python file by its path.
- `documents/` reads a markdown or a JSON document: its frontmatter, its code fences, its headings, its markers, the routing fields of an entry, and the pointers to the documents beside it.
- `forms/` defines the neutral forms that one module hands and another reads, each with a function that builds a value and one that gives what is wrong with it, and describes each form in `forms.md`.
- `patterns/` tells whether a relative path matches a file pattern.
- `runs/` gives the path of the engine's entry script and builds the shell line that starts a module's script through it, and runs one test file alone within a time limit.
- `options/` checks option values, adds a headroom percent to a limit, writes and reads the settings file that a wiring writes for its script, renders a module's options table, and renders the lines of a stack.
- `names/` checks a name that builds a path and a launcher's name, and gives a path's real form, its hash, and its key.
- `transcripts/` defines the neutral model of a session's transcript, and loads the reader that fills it from one brand's transcripts.
- `sessions/` reads a session's identifier, reads and sets a session's values, gives the session's flow (`flow.py`), runs a watcher, wires one (its settings file and its event handler), and gives the parts that every watcher shares.
- `audits/` gives the parts of a scripted audit: the inventory of a module's files, its split into areas, a finding, the gate's checks, the run folder, the neutral parts of a module, the scan for brand words, and the checks of an audit runner's settings.

A new topic gets a new folder and a line here (`../MAINTENANCE.md`).
