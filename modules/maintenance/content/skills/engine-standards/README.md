---
description: How the engine's files, modules, code, documents, and tests are written. Read before changing any file of the engine.
triggered_by: agent
feature: engine_audit
---

# Engine standards

How the engine's own files are written. The scripted audits of the skill `audit-engine` find what a script can find, and its readers judge the rest.

## Files

A file of the engine speaks only of the engine and what it does. It holds nothing personal: no person's name, mail address, home folder, or user name in a remote address. Examples and tests use invented names, and mail addresses at a domain reserved for examples. No file holds a host name or a folder path that one machine records, and a path in code is built from where the code runs.

The engine names no other engine and no other product. Code or words of one brand of agent sit only in a module's `wiring/<brand>/` and the tests and fixtures that mirror it, and no brand is a default anywhere. A brand's own module, `agent-<brand>`, is named where a path or a profile needs it.

Each concept has one name. A part that is renamed or removed leaves no trace of its old name, and nothing supports an older name or form: no shim, alias, fallback, or migration. No file holds an em-dash.

## Modules

A module is a folder with a `module.json`, with its content in `content/<type>/`, its code in `features/<topic>/`, and a switch for each feature in `features` of `module.json`. A default value is stated once, in the `module.json` of its module, and code reads it from there. A module with several features holds each option under the feature that owns it, as `options.<feature>.<option>`, and `envs` lists each env that a text of the module names. Whether a module loads is said only by a profile, in `load_order` and `configuration`.

A module may name another module, for example to amend its skill or carry a marker for it, without depending on it; it imports no other module's code. What modules share goes through the forms of the library's `forms/` and through the library.

Each module has a `README.md` in the shape that `templates/module/` gives, and a `MAINTENANCE.md` that says how its tests run, which of its files are generated and how, which forms it hands or reads that others rely on, and which parts of the engine's maintenance apply to it. A skill names a script of its own `scripts/`, or of the module's `scripts`, by the script placeholder and the script's name.

## Code

Python is written for the version that `MINIMUM_PYTHON_VERSION` of `baseline/features/entry/python_version.py` states, and uses only the standard library. A script of a module starts through the engine's entry script, `engine.py run`. A script that works on the engine takes the engine's folder as an argument, so that a test can point it at a temporary engine root.

The baseline brings no content-type, brand, or module of its own: a content-type belongs to its module, and a brand to its wiring. The library holds functions with an input and an output, and runs no whole job of its own.

A file opens with a description of what it does, and is split into sections, each opening with a separator: the comment mark, the label in capitals, the dashes that `SEPARATOR_DASHES` of `lib/audits/code_form.py` sets, and the comment mark. The labels come in the order of `SECTION_ORDER` of the same file, each only where the file needs it, and a section `CORE` carries a name. Each function has a docstring of one line, and a name says what the thing is. Each function does one job, and an existing helper is reused before a new one is written, the library's first. Every function is called somewhere.

A problem found while wiring is a wiring issue, and a session goes on.

## Documents

A document describes how a thing is now: no history, plan, progress, or work list. It defines what a thing is and what it does, and says what a thing is not only where clarity needs it. A value that code or configuration holds is named by its key and where it lives. A README names only what sits directly beneath it. A table of options in a README is written by the script that `{{SCRIPT:options-table}} <module folder>` runs. A code fence opens at the start of its line, and every path, skill, script, and placeholder that a document names exists.

## Tests

A module's tests sit in `__tests__/` at its root and its fixtures in `__fixtures__/`, each in the module's own folder structure. The tests of the baseline and the library sit in `baseline/__tests__/` and `lib/__tests__/`, and the tests that check the whole engine in `__tests__/` at the engine's root. A test file is named `test_<name>.py` after what it tests.

A test uses made-up data. A test that wires, launches, or creates uses a temporary home and a temporary engine root, and only a fake agent program. A test swaps out only time, randomness, input, and the network, reads a value from where it is defined, and can fail. Each script of a module has a test, and each brand wiring of a module has a test of it.

The tests run from the engine's root with `python3 -m unittest`, one test file at a time, each under a time limit, as the engine's `MAINTENANCE.md` says.

## Versions and the changelog

`version.json` states the engine's version as `<breaking>.<added>.<fixed>`, and `version-forms.json` records the engine's forms with it. A change of a recorded form comes with a new version: the breaking number when a profile written for the old version needs a change, the added number otherwise. `{{SCRIPT:forms}} --root <engine folder>` lists each change of form, and `{{SCRIPT:changelog}} --root <engine folder>` writes the entry of a new version into `changelog.md` and records the forms. The entry's brief description is then written in place of its comment line.
