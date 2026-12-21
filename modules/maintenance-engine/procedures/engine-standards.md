---
name: engine-standards
description: The standards that the engine's own files, code, documents, and tests follow. Use when writing, changing, or reviewing any file of the engine.
started_by: both
---

# Engine standards

Each standard is a rule that the owner can check against a file. The scripted audits of the procedure `audit-engine` check what a script can, and its readers check the rest. How the tests run is in the procedure `engine-tests`.

## What every file keeps

- Nothing personal: no person's name, address of mail, home folder, or user name in a remote address. Examples and tests use invented names and addresses at a domain reserved for examples.
- No path of a machine: no host name and no folder path that a machine records, and no absolute path of a folder in a document. A path in code is built from where the code runs.
- The engine names only itself: no other engine and no other product. Only a folder `wiring/<brand>/` of a module holds code or words of one brand of agent, and no brand is a default anywhere. The name of a brand's own module, `agent-<brand>`, may be stated where a path or a load order needs it.
- A thing is described by what it does now, never by what it does not do or by how it was.
- One name for each concept, and one concept for each name. When a part is renamed or removed, no file keeps its old name.
- A default value is stated once, in the `module.json` of its module. Code reads it from there, and no document or test restates it.
- No support for anything older: no shim, alias, fallback, or migration for a former name or form.
- No em-dash.

## Modules

- A module is a folder with a `module.json`, whose fields are `name`, `engine_version`, `options`, `content_types`, and `scripts`, each only when it is needed. A module has no type, role, dependencies, version of its own, or flag that turns it on.
- The `engine_version` of each module of the engine is the version that `version.json` states.
- A module names no other module in its code, its defaults, or its documents, and imports no other module's code. Modules meet only through the neutral forms of the library's `forms/` and through the library.
- `module.json`, `content/`, `procedures/`, `utils/`, `wiring/shared/`, `audit/`, `README.md`, and `MAINTENANCE.md` name no brand of agent and use no word of one brand's product.
- Each module has a `README.md` that says what it is, and a `MAINTENANCE.md` with four parts: how its tests run, which of its files are generated and how, which forms it hands or reads that others rely on, and which parts of the engine's maintenance apply to it.
- A procedure is a document in `procedures/` with a `name`, a `description`, and `started_by`. It names another procedure only by its name, and a script of its own module by the script placeholder below, with the script's name in the module's `scripts`:

```text
{{SCRIPT:<name>}}
```

## Code

- Python is written for version 3.9 and uses only the standard library. Shell is written for Bash 3.2.
- A script of a module starts only through the engine's entry script, `baseline/scripts/run.sh`, with the word `run`. A script that works on the engine takes the engine's root as an argument, else from the session's variable, so that a test can point it at a temporary engine root.
- The baseline names no content-type, no brand of agent, and no module. A content-type belongs to its module, and a brand to its wiring.
- The library holds functions with an input and an output, and does no work of its own: no wiring, no content, and no script that runs a whole job.
- A file opens with a description of what it does: the module docstring in Python, a comment block after the `#!` line in shell.
- A file is split into sections, and each opens with a separator: the comment mark, the label in capitals, exactly 64 dashes, and the comment mark. The labels come in this order, each only where the file needs it: `IMPORTS`, `TYPES`, `CONSTANTS`, `VARIABLES`, `HELPERS`, `CORE`, `EXPORTS`, `EXECUTE`, and a section `CORE` carries a name.
- Imports are grouped as the standard library first and the engine's own code after, each group in alphabetical order.
- Each function and method has a docstring of one physical line. A name says what the thing is, with no type suffix.
- One job for each function, and one helper for each job: before a helper is written, the existing ones are searched, the library's first.
- No dead code: every function and method is named somewhere else in the code.
- A problem found while wiring is a wiring issue and never stops a session.

## Documents

- A document describes how a thing is now: no history, no plan, no progress, and no work list.
- A value that code or configuration owns is named by its key and where it lives, never by the value.
- A README names only what sits directly beneath it, and never the contents of those folders.
- A README that holds the generated table of options has it written by `{{SCRIPT:options-table}} <module folder>`, never typed.
- A code fence opens at the start of its line. A document that tells the reader to run Python says which command to run when `python` is missing.
- Every pointer resolves: each path, each procedure and script named, and each placeholder.

## Tests

- A module's tests sit in the `__tests__/` folder at the module's root and its fixtures in the `__fixtures__/` folder at the module's root, each mirroring the module's folders (the tests of `utils/<topic>/` are in `__tests__/utils/<topic>/`). The tests of the baseline and of the library sit in the `__tests__/` folder beside the code they test, and their fixtures in `__fixtures__/`. A test file is `test_<name>.py`, named after what it tests. There is no `__init__.py`.
- A test uses made-up data only. Every test that wires, launches, or writes a home folder uses a temporary home and a temporary engine root, and no test finds or starts the real agent: only a fake program is on its path.
- Each module has a test of its wiring for each brand it wires for, and a test of every script it names.
- A test swaps out only what is unpredictable: time, randomness, input, and the network. The rest runs as it is.
- A test pins no default, setting, or constant. It supplies its own input, reads the value from its owner, or checks how values relate.
- A test never weakens to pass, and no test is one that cannot fail.

## Versions and the changelog

`version.json` at the engine's root states the engine's version, as `<breaking>.<added>.<fixed>`. The forms of the engine are the form of the `options` and of the `content_types` of each module: the keys, and the type of each value. `version-forms.json` at the engine's root records them with the version they belong to.

- A change of form comes with a new version: the breaking number changes when a profile's settings written for the old version need a change, and the added number otherwise.
- `{{SCRIPT:forms}} --root <engine folder>` lists each change of form and fails when the forms differ while the breaking and added numbers are the recorded ones.
- Write the changelog entry of a new version with `{{SCRIPT:changelog}} --root <engine folder>`. It puts the entry first in `changelog.md` with the date and the list of what changed in form, and records the new forms. Then write the entry's brief description in place of its comment line.
