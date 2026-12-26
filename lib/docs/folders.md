# The library's folders

Each folder of the library's code holds the functions of one topic, imported as `lib.<folder>.<file>` (`imports.md`).

- `files/` writes a file whole in one step, waits a moment for a file that another process has open before it is moved, replaced, or removed (`once_closed`), removes a folder with all that is in it (`remove_folder`), gives a temporary folder (`temporary_folder`), reads a JSON object from a file or a text (`json_object_of`), gives an empty object for a value that is none (`object_of`), renders one, compares a text with the disk, holds a lock through a lock folder, and loads a Python file by its path.
- `documents/` reads an item that is a folder (`items.md`) and a markdown or a JSON document: its frontmatter, its code fences, its headings, its markers, the routing fields of an entry (`SESSION_ROUTING_LISTS` of `routing.py` names those of what only a main session runs), the check of its `metadata` (`metadata.py`), and the pointers to the documents beside it, and writes the copies of those documents (`copies.py`). `value_text.py` writes a stated value as the text that stands for it.
- `forms/` defines the shapes that modules share, so that neither names the other, and describes each in `forms.md`.
- `patterns/` gives a file's path relative to a folder, with `/` between its parts on every system, and tells whether it matches a file pattern.
- `runs/` gives the path of the engine's entry script and builds the shell line that starts a module's script through it, with the word that starts Python (`python_word` of `runs.py`), runs a command through a POSIX shell (`shell.py`), and runs a bash script as the script of a check (`bash_check.py`). It sets the one encoding and the line ends of the standard streams (`text_streams.py`), and stops a process with every process it started, also at a time limit (`process_tree.py`).
- `options/` checks option values, adds a headroom percent to a limit, holds the size to cut to and the warnings for a size over a soft or the hard cap (`caps.py`), reads and checks a group of a profile's limits (`limits.py`), writes and reads the settings file that a wiring writes for its script, reads a connector's options, or those of one feature's group, and adds a wiring issue of its module (`read_options` and `add_issue` of `settings_file.py`), renders a module's options table, and renders the lines of a stack.
- `names/` checks a name that builds a path and a launcher's name, and gives a path's real form, its hash, and its key, and gives modules their names (`module_names`). `system_paths.py` tells whether a path is a link, and brings the spellings of a path that Windows reads as one to one form.
- `transcripts/` defines the neutral model of a session's transcript, and loads the reader that fills it from one brand's transcripts.
- `sessions/` finds and makes a session's folder (*Session folders* below), reads a session's identifier, reads and sets a session's values, gives the session's flow (`flow.py`), runs a watcher, wires one (its settings file and its event handler, `watcher_handler_for`), reads its settings file (`read_watcher_settings`), and gives the parts that every watcher shares.

## Session folders

A session's folder is `<unix start>-<session id>` in the sessions folder: the time the folder was made, in seconds, which is the session's start unless the folder was made later, and the identifier that the agent gives the session. A caller knows only the identifier, so `lib/sessions/folders.py` finds the folder by it:

- `find_session_folder` gives the folder, or None, and makes nothing. A reader uses it, and takes None as nothing kept.
- `make_session_folder` gives the folder, and makes it when there is none, under a lock folder beside it, so that two callers at the same moment make one. A writer uses it.
- `started_of` gives the start time in a folder's name, and `session_folders` lists the folders of this form.

`is_valid_session_id` tells whether an identifier is safe in a folder's name.
