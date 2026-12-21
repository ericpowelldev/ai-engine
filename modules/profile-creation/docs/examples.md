# Examples

The script `examples` lists or removes the example entries in the `content/` folders of modules. It runs as `engine.py run engine:modules/profile-creation examples list|remove [--module <folder>...]`.

The modules it searches are the folders given with `--module`, else the loaded modules that the places file of the session's wired folder names, leaving out each module inside the engine's root. A module is shown by its module key.

`list` prints `Example: <module>: <file>` for a markdown example, and `Example: <module>: <file>: <entry>` for a JSON one, where the entry is its `name`, else its `term`, else its position in its list. `remove` deletes each markdown example, and writes each JSON document whole again without its examples, keeping every other entry. It prints `Removed:` with the same labels, and a second `remove` changes nothing. With no example, both print `No examples.` A JSON document that does not parse is left alone. The script exits 0, and with `USAGE_EXIT_CODE` of `baseline/scripts/script_output.py` for a command line it cannot read or when no module is known.

The form of an example entry is in `forms.md`.
