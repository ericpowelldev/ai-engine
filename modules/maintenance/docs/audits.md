# The scripted audits

An audit's finding is a candidate that a person judges. Each prints as `<audit>: <file>:<line>: <what it found>`.

The option `audits.scripted_audits` leaves an audit out of a run that names none, as in `{"tests": false}`, and a run that names it with `--audit` runs it anyway. `machine_paths` and `personal_data` run in every such run on the engine, whatever the option says.

## Exceptions

A finding that is right to leave is listed in the `audit/exceptions.json` of the audited module or engine, in the form that `lib/forms/forms.md` gives under *The exceptions of an audit*. A run leaves out each finding that an exception covers, and `audits` says on standard error how many those are. With `--with-exceptions`, it prints each of them after the findings, with the reason in square brackets.

A reason that starts with `Open:` marks a problem that is still to be settled. Such a finding is printed in that way in every run.

The baseline and a module in `examples/` are read by an audit of the engine too, so a finding there is listed once, in the engine's file. An audit of a target that lies in the engine, and in no module of its `modules/`, also takes the exceptions of the engine's file whose path lies under the target, with that part of the path removed. A run on such a target reports none of them. A finding of an audit that judges modules only is listed in that module's own file, since an entry of the engine's file that names such an audit is a finding.

A finding named `exceptions` is about the target's own file:

- An exception that covers nothing, though its audit judged its file in this run.
- In a run with no `--audit` and no `--path`, an exception that names no audit of the target.
- In the engine's file, an entry that is not in the form. In a module's file, `layout` reports it.

Only `machine_paths` and `personal_data` read the text of `audit/exceptions.json` and `audit/planted.json`.

## Of a module and of the engine

| Audit | Finds |
|---|---|
| `brand_words` | The name of a brand, or a product word or a product name that its agent module lists, in a part that names none. In Python, a product name, such as a tool's or an event's, counts only in a text value or a comment. `features/audits/rules/neutral_parts.py` lists those parts, and the brands are those that the target, the loaded modules, and the engine's modules wire for |
| `code_form` | A Python or shell file with no description, with section separators or labels out of form or order, with a section `CORE` that has no name, or with a function that has no docstring of one line |
| `content_cuts` | Code that makes content smaller for its size: that cuts it to a cap, which is a name or a key for one or a typed size, or that leaves it out where it is over one, by a condition, a loop, or an empty value in its place. A text that is shortened in a message or to show it is left out, by the name of the cap or of the function |
| `dead_code` | A function that no other code of the target or the engine reaches, or that only tests reach. Code reaches it by an import from its file, as an attribute, or by a text that looks it up. A method that the standard library calls is left out: one that overrides a member of its class's base, or a `visit_` method of a syntax tree visitor |
| `engine_words` | In a document, a comment, or a docstring, a word used in place of the engine's own word for a concept, and a word that tells what was or will be. Words of an older form that something still serves count in the names and the texts of code too. A code span and the engine's `changelog.md` are left out, and the parts of a brand may use the words of its product. On a module outside the engine's folder, its `content/`, whose words are the architect's own, is left out, and the check `fast-audits` does not run the audit |
| `file_name_literals` | A file or folder name of the engine, or a key of a profile, typed in code in place of its constant in `baseline/file_names.py`. The library may not import that file, so it is left out |
| `fixed_engine_root` | A script that uses the engine's folder, by `ENGINE_ROOT`, the session's variable, or its own path, with no argument for a place and no parameter of its main function for the engine's folder. The entry script, and a use for the import of code, for the entry script, or for a question about another path, are left out |
| `import_layers` | An import that breaks the order of the engine's parts: of an installed package, or of what the standard library of the minimum Python version lacks, of anything but the library in the library, of a module in the baseline, or in a circle. An import that only a type checker reads makes no circle |
| `machine_paths` | The path of a home folder, or the name of the machine that runs the audit, fixtures included |
| `markdown_fences` | A code fence that opens after indentation |
| `module_names` | In code, the label of a known module, which identifies nothing, and in the baseline and the library, a content-type that belongs to a module |
| `named_parts` | A constant, a function, or a section that a document names and its file lacks, and a document of a `docs/` folder that no other document of the target or the engine points to. In a `docs/` folder with no `README.md` of its own, the module's `README.md` may point to the whole folder |
| `named_paths` | A path in backticks that exists relative to neither its document, the folders that hold it, nor an example, and that no code names as a file it writes |
| `names_of_tests` | A test file whose name shares no word with what its code imports, loads, uses, or states as a text, and is no name of a file or a folder of the place that it mirrors |
| `newer_python` | A line of Python that the version in `MINIMUM_PYTHON_VERSION` of `baseline/features/entry/python_version.py` cannot read or run: a newer form of the language, a union of types written with a vertical bar where the code evaluates it, and a name, a method, or an argument of the standard library that `features/audits/rules/newer_names.py` lists as newer. Code behind a check of the version, or in a `try` that handles the absence, is left out. A whole module that is newer is reported by `import_layers` |
| `older_forms` | A second name for one thing, as support for an older form takes it: code that reads one key of an object and falls back to another key of it, or that moves a value from one key to another, an option of a script with two long names, a command of one with an alias, and a script that a `module.json` declares under two names. A condition that only asks whether either key is there, two attributes, and a choice by a third value are left out |
| `outside_places` | A line of code that reaches the home folder, by a call or by its variable, that names a shell startup file, or that writes to a fixed place outside the engine. A text that is only shown to a person is left out |
| `passing_functions` | A function that only passes its call on: its one call hands on all that the function was given, and nothing else, to a function that its callers could call, or to a private method of the same object. Left out are one that states a default of its own, has a decorator, is a method of a class with a base or of several classes, or is used as a value, as in a table or by its name in a text, and a call on a value, such as a pattern or a table of the file |
| `personal_data` | A mail address outside the domains kept for examples, a person's name after an author label, or an account in a remote address, fixtures included |
| `places_of_tests` | A `__tests__/` or `__fixtures__/` that is not at the top of a module, of the library, or of the engine, a folder in one that mirrors no folder of what it tests, an `__init__.py` in a tests folder, and for the engine, such a folder that its root, its baseline, or its library lacks |
| `python_commands` | A document that runs `python` and names no other way to start Python |
| `readme_levels` | A line of a `README.md` of the engine that names what sits deeper than directly beneath it: by its path from there, in a code fence and a drawn tree too, or by a name that only one place below has. Left out are a pointer to a `.md` file, a folder with a `<placeholder>`, a name for one of a kind ("a `profile.json`"), the folder of a content-type that the module handles, the `README.md` of an item of `content/`, and each `README.md` outside of the engine or inside a folder of `examples/` |
| `real_places` | A line of a test that touches something real: that asks for the home folder where the file sets none of its own, writes to a fixed place or into the engine's own folder, starts or looks for a program with the name of a brand, or reaches the network by a package or a program. Left out are a program that is started with an environment of the test's own, what the file swaps, and an address of the machine itself |
| `repeated_functions` | A function whose body another file repeats, whatever the two name their arguments, their locals, and constants of one value: a file of the target, and for a module, of `baseline/` or `lib/` |
| `repeated_lines` | A long line that another place repeats: for the engine, among its documents, and for a module, among its text files that are no code, or also in a document of the engine or of a stock module. In the code of either, a constant whose value is stated twice, and a stretch of shell code that comes twice. Left out are the metadata of an entry, a code fence, an example, a pointer to a text kept elsewhere, and a line that the module template asks for |
| `restated_defaults` | A value that code types for an option of the module's `module.json`, or for the engine's code, of the baseline's: as the fallback where it reads the option, or as the default itself. Also a sentence, a table row, or a comment that names an option and states its default, or a limit of the engine's own profile that is not 0 and states its value, as a number, a text, or in words. The generated table of options, a code fence, and a value given as an example are left out |
| `session_exits` | A line that ends the process in code that is no script: neither in a `scripts/` folder, named in `scripts` of `module.json`, behind the engine's entry script, nor in the wiring for a brand |
| `swallowed_errors` | Code that catches every error, does nothing with it, and gives no reason in a comment |
| `tests` | A test file that fails, runs no test, or runs over the option `audits.test_timeout_seconds`. On the engine it runs only with `--path`, for the test files under those paths, or with `--audit tests`, for all of them. Any other run of the engine says on standard error that it did not run |
| `typed_caps` | The number of a cap on content typed in code: given to a function that takes a cap, itself, through a constant, or as the fallback of an option, as the default of a parameter for a cap, or held against the length of a content. A cap is a limit of a profile, so code states none |
| `weak_tests` | A test that asserts nothing, itself or through a helper, or whose every assertion holds whatever the code does, and any other assertion that compares a value with itself |
| `work_markers` | A marker of unfinished work, as a whole upper case word |
| `writing` | An em-dash, fixtures included |

## Of the engine only

| Audit | Finds |
|---|---|
| `library_users` | A file of the library that no part or only one part of the engine uses, a part being the baseline or a module of its `modules/`, and one that runs a job of its own |

## Of a module only

| Audit | Finds |
|---|---|
| `foreign_scripts` | A line of the module's content or code that names a script which only another known module has, by its name or its placeholder in an amendment, or a path into such a module. The module's own scripts, another module's name, and the names of its skills are left out |
| `layout` | What breaks the shape of a module: a missing or unknown file or folder at its root, a field of `module.json` that no module has, a problem that the engine finds when it reads that file, a module inside the engine that states an `engine_version`, a script it names that is no file, a feature with no item, script, or code, a feature that is not listed, an item or a content-type that states no `feature` where its siblings state theirs (the other items of its folder, or for a stock module, every item of the stock modules), a content-type whose `validator` is in the folder of another feature than its own, a feature with code outside its `wiring/` and no test, a loose file in `features/` or in a `wiring/`, an item with no `README.md` (the `content/skills/~shared/` folder of the documents that skills share is no item), a script outside `scripts/` and `wiring/`, a heading of the template's `MAINTENANCE.md` that is missing, sections of the `README.md` that are not in the order of the template's or that follow one the template does not have, the line about `docs/` that the template's `README.md` gives when the module has that folder and its `README.md` lacks it, and an audit item, an exception, or a planted pair that is not in its form |
| `loads_by_path` | A use of `sys.path` or `sys.modules`, and an import of a file of the module by its bare name. In the baseline, which loads the code of the modules, only such an import counts |
| `missing_tests` | A `wiring/<brand>/` with no test, and a script that no test of its feature or its item, or of the feature that its item states, names or is named for, as `test_<script>.py`. A Python script that only runs a shell script beside it as a bash check is proven with that shell script |
| `module_imports` | A line that loads code of another module |
| `name_clashes` | A name of the module's content, what is off included, that another loaded module defines for the same content-type |
| `option_owners` | A line of a feature's code that reads an option which `module.json` holds under another feature: by its name from an object that is named for options or settings, or by a constant that is named for an option. A group of options that has the name of no feature belongs to the whole module |
| `options_table` | A generated table of options in the `README.md` that differs from `module.json` |
| `references` | A placeholder of a text in `content/`, whatever the profile loads, that names nothing: a `SKILL` that names no skill of a loaded module with every feature on, for any of the session's brands on any platform, a text name with `--` included, a `SCRIPT` that is no script of the item or the module, a `FILE` or an `INCLUDE` that is no file of them or has no such heading, an `ENV` that is not set for the profile, that `envs` of the module's own `module.json` does not list, or that is a secret, and any of these inside an included section. A code fence is passed over. The files and scripts that an amendment names are left to `validity`, since they are those of the text it changes. Without a session, the skills are not judged, and of the envs only the listing is, and one line says so |
| `scripts_by_path` | A line of a text of `content/`, or of a document of the module (`docs/`, a README, `MAINTENANCE.md`), that starts a script of a known module by its path or its file name: with a program that runs it, as a command of its own, or as what a step has the reader run. In a document, the script is one that the engine's entry script can start, only a program starts a bare file name, and a code span with more than the script counts only after a step, as a list of scripts with their arguments is none. A name with a placeholder counts in a `scripts/` folder. A line that only speaks of the script or says not to run it, a run of a test, and the engine's entry script are left out |
| `system_checks` | A place where a module's code asks for the operating system, by `os.name`, `os.uname`, `platform.system`, `sys.getwindowsversion`, or `sys.platform`. In the baseline, which describes the machine, none counts |
| `unnamed_forms` | A form of `lib/forms/` that the module's code imports and that neither the section of `MAINTENANCE.md` on the forms nor a document that the section points to names, by its name or by a word of its name that no other form has. A helper that the forms share is no form |
| `unused_options` | An option that no code of the module names, itself or by a constant of `lib/` that holds its name, and no `when` marker in the markdown of its content names |
| `validity` | Each wiring issue about the module, and a brand that cannot be wired, in a dry run of a temporary profile that extends the session's, for each brand: with the profile's settings, or the module's defaults when the profile does not load it, and then with every feature of it on. An issue that only the second wiring gives says so |

`name_clashes` and `validity` need the session's profile. The baseline is audited as a module too, by its folder.
