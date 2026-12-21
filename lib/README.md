# lib

The engine's library: the functions that the baseline and the modules share. Each function takes an input and gives an output. The library has no wiring, no content, and no word of any brand of agent. It uses neither the baseline nor any module, so the baseline, every stock module, and a module of an architect's own all import it the same way, as `lib.<folder>.<file>` with the engine's root on the path. `docs/library.md` explains how a module's code and a module's script reach it.

- `files/` writes a file whole in one step, reads and renders a JSON object, compares a text with the disk, holds a lock through a lock folder, and loads a Python file by its path.
- `documents/` reads a markdown or a JSON document: its frontmatter, its code fences, its headings, its markers, the routing fields of an entry, and the pointers to the documents beside it.
- `forms/` defines the neutral forms that one module hands and another reads, each with a function that builds a value and one that gives what is wrong with it, and describes each form.
- `patterns/` tells whether a relative path matches a file pattern.
- `handoffs/` reads a value that one module handed to another, by its name and the keys it must hold.
- `runs/` builds the shell line that starts a module's script through the engine's entry script.
- `options/` checks option values, writes and reads the settings file that a wiring writes for its script, renders a module's options table, and renders the lines of a stack.
- `names/` checks a name that builds a path, and a launcher's name.
- `transcripts/` defines the neutral model of a session's transcript, and loads the reader that fills it from one brand's transcripts.
- `sessions/` reads a session's identifier, reads and sets a session's values, runs a watcher, and gives the parts that every watcher shares.
- `audits/` gives the parts of a scripted audit: the inventory of a module's files, its split into areas, a finding, the gate's checks, the run folder, the neutral parts of a module, the scan for brand words, and the checks of an audit runner's settings.
- `MAINTENANCE.md` says how the library is tested and changed, and the rule that each of its functions follows.

Each folder has its tests in `__tests__/` beside its code.
