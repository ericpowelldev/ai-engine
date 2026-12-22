# The scripted audits

An audit's finding is a candidate that a person judges. Each prints as `<audit>: <file>:<line>: <what it found>`.

The option `audits.scripted_audits` leaves an audit out of a run that names none, as in `{"tests": false}`, and a run that names it with `--audit` runs it anyway. `machine_paths` and `personal_data` run in every such run on the engine, whatever the option says.

## Of a module and of the engine

| Audit | Finds |
|---|---|
| `brand_words` | The name of a brand, or a product word that its agent module lists, in a part that names none. `lib/audits/neutral_parts.py` lists those parts, and the brands are those that the target, the loaded modules, and the engine's modules wire for |
| `code_form` | A Python or shell file with no description, with section separators or labels out of form or order, or with a function that has no docstring of one line |
| `dead_code` | A function that no other line of the target's or the engine's code names. A method that the standard library calls is left out: one that overrides a member of its class's base, or a `visit_` method of a syntax tree visitor |
| `file_name_literals` | A file or folder name of the engine typed in code in place of its name in `baseline/file_names.py` |
| `machine_paths` | The path of a home folder, or the name of the machine that runs the audit, fixtures included |
| `markdown_fences` | A code fence that opens after indentation |
| `named_paths` | A path in backticks that exists relative to neither its document, the module, nor the engine's root |
| `outside_places` | A line of code that reaches the home folder or a shell startup file |
| `personal_data` | A mail address outside the domains kept for examples, a person's name after an author label, or an account in a remote address, fixtures included |
| `python_commands` | A document that runs `python` and names no other way to start Python |
| `repeated_functions` | A function whose body another file repeats: one of the target, and for a module, of `baseline/` or `lib/` |
| `repeated_lines` | A long line that another place repeats: for the engine, among its documents, and for a module, among its text files that are no tests, or also in a document of the engine or of a stock module. The metadata of an entry is left out, and so is a line that the module template asks for |
| `work_markers` | A marker of unfinished work, as a whole upper case word |
| `writing` | An em-dash, fixtures included |

## Of a module only

| Audit | Finds |
|---|---|
| `layout` | What breaks the shape of a module: a missing or unknown file or folder at its root, a field of `module.json` that no module has, a problem that the engine finds when it reads that file, a script it names that is no file, a feature with no item, script, or code, a feature that is not listed, a feature with code outside its `wiring/` and no test, a loose file in `features/` or in a `wiring/`, an item with no `README.md` (the `content/skills/~shared/` folder of the documents that skills share is no item), a script outside `scripts/` and `wiring/`, a `__tests__/` or `__fixtures__/` below the root, a heading of the template's `MAINTENANCE.md` that is missing, the line about `docs/` that the template's `README.md` gives when the module has that folder and its `README.md` lacks it, and an audit item that is not in the form |
| `missing_tests` | A `wiring/<brand>/` with no test, and a script that no test of its feature or its item names or is named for, as `test_<script>.py`. A Python script that only runs a shell script beside it as a bash check is proven with that shell script |
| `module_imports` | A line that loads code of another module |
| `name_clashes` | A name of the module's content, what is off included, that another loaded module defines for the same content-type |
| `options_table` | A generated table of options in the `README.md` that differs from `module.json` |
| `references` | A placeholder of a text in `content/`, whatever the profile loads, that names nothing: a `SKILL` that names no skill of a loaded module with every feature on, for any of the session's brands on any platform, a text name with `--` included, a `SCRIPT` that is no script of the item or the module, a `FILE` or an `INCLUDE` that is no file of them or has no such heading, an `ENV` that is not set for the profile, that no loaded module lists in its `envs`, or that is a secret, and any of these inside an included section. A code fence is passed over. The files and scripts that an amendment names are left to `validity`, since they are those of the text it changes. Without a session, the skills and the envs are not judged, and one line says so |
| `tests` | A test file that fails or runs over the option `audits.test_timeout_seconds` |
| `unused_options` | An option that no code of the module names, itself or by a constant of `lib/` that holds its name, and no `when` marker in the markdown of its content names |
| `validity` | Each wiring issue about the module, and a brand that cannot be wired, in a dry run of a temporary profile that extends the session's, for each brand: with the profile's settings, or the module's defaults when the profile does not load it, and then with every feature of it on. An issue that only the second wiring gives says so |

`name_clashes` and `validity` need the session's profile. The baseline is audited as a module too, by its folder.
