# The library's folders

Each folder of the library's code holds the functions of one topic, imported as `lib.<folder>.<file>` (`imports.md`).

- `files/` writes a file whole in one step, reads a JSON object from a file or a text (`json_object_of`), renders one, compares a text with the disk, holds a lock through a lock folder, and loads a Python file by its path.
- `documents/` reads an item that is a folder (`items.md`) and a markdown or a JSON document: its frontmatter, its code fences, its headings, its markers, the routing fields of an entry (`SESSION_ROUTING_LISTS` of `routing.py` names those of what only a main session runs), the check of its `metadata` (`metadata.py`), and the pointers to the documents beside it, and writes the copies of those documents (`copies.py`). `value_text.py` writes a stated value as the text that stands for it.
- `forms/` defines the shapes that modules share, so that neither names the other, and describes each in `forms.md`.
- `patterns/` tells whether a relative path matches a file pattern, and renders and reads a pattern file, the file patterns of each name (`render_patterns` and `read_patterns` of `pattern_files.py`).
- `runs/` gives the path of the engine's entry script and builds the shell line that starts a module's script through it, runs one test file alone within a time limit, and runs a bash script as the script of a check (`bash_check.py`).
- `options/` checks option values, adds a headroom percent to a limit, holds the hard cap on content, the size to cut to, and the warnings for a size over a soft or the hard cap (`caps.py`), writes and reads the settings file that a wiring writes for its script, reads a connector's options, or those of one feature's group, and adds a wiring issue of its module (`read_options` and `add_issue` of `settings_file.py`), renders a module's options table, and renders the lines of a stack.
- `names/` checks a name that builds a path and a launcher's name, and gives a path's real form, its hash, and its key.
- `transcripts/` defines the neutral model of a session's transcript, and loads the reader that fills it from one brand's transcripts.
- `sessions/` reads a session's identifier, reads and sets a session's values, gives the session's flow (`flow.py`), runs a watcher, wires one (its settings file and its event handler, `watcher_handler_for`), reads its settings file (`read_watcher_settings`), and gives the parts that every watcher shares.
- `audits/` gives the parts of a scripted audit: the inventory of a module's files, its split into areas, a finding, the gate's checks, the run folder, the neutral parts of a module, the scan for brand words, and the checks of an audit runner's settings.
