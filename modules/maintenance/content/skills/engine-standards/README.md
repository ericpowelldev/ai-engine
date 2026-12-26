---
description: How the engine's files, modules, code, documents, and tests are written. Read before changing any file of the engine.
triggered_by: agent
feature: engine_audit
---

# Engine standards

How the engine's own files are written. The scripted audits of the skill `audit-engine` find what a script can find, and its readers judge the rest.

## Files

- **A file speaks only of the engine.** A file of the engine speaks only of the engine and what it does.
- **A file holds nothing personal.** It holds nothing personal: no person's name, mail address, home folder, or user name in a remote address.
- **Invented names in examples and tests.** Examples and tests use invented names, and mail addresses at a domain reserved for examples.
- **No places of one machine.** No file holds a host name or a folder path that one machine records, and a path in code is built from where the code runs.
- **No other engine or product is named.** The engine names no other engine and no other product.
- **A brand stays in its wiring.** Code or words of one brand of agent sit only in a module's `wiring/<brand>/` and the tests and fixtures that mirror it, and no brand is a default anywhere. A brand's own module, `agent-<brand>`, is named where a path or a profile needs it.
- **One name for each concept.** Each concept has one name.
- **No trace of an older form.** A part that is renamed or removed leaves no trace of its old name, and nothing supports an older name or form: no shim, alias, fallback, or migration.
- **No em-dash.** No file holds an em-dash.

## Modules

- **The shape of a module.** A module is a folder with a `module.json`, with its content in `content/<type>/`, its code in `features/<topic>/`, and a switch for each feature in `features` of `module.json`.
- **One place for a default.** A default value is stated once, in the `module.json` of its module, and code reads it from there. A limit is stated in the section `limits` of the engine's own profile, and nowhere else.
- **Options and envs are declared.** A module with several features holds each option under the feature that owns it, as `options.<feature>.<option>`, and `envs` lists each env that a text of the module names.
- **Only a profile loads a module.** Whether a module loads is said only by a profile, in `load_order` and `configuration`.
- **Naming a module without depending on it.** A module may name another module, for example to amend its skill or carry a marker for it, without depending on it; it imports no other module's code.
- **Sharing through forms and the library.** What modules share goes through the forms of the library's `forms/` and through the library.
- **The two documents of a module.** Each module has a `README.md` in the shape that `templates/module/` gives, and a `MAINTENANCE.md` that says how its tests run, which of its files are generated and how, which forms it hands or reads that others rely on, and which parts of the engine's maintenance apply to it.
- **A skill names a script by its placeholder.** A skill names a script of its own `scripts/`, or of the module's `scripts`, by the script placeholder and the script's name.

## Code

- **Python at the minimum version.** Python is written for the version that `MINIMUM_PYTHON_VERSION` of `baseline/features/entry/python_version.py` states, and uses only the standard library.
- **Scripts start through the entry script.** A script of a module starts through the engine's entry script, `engine.py run`.
- **The engine's folder is an argument.** A script that works on the engine takes the engine's folder as an argument, so that a test can point it at a temporary engine root.
- **Nothing built into the baseline.** The baseline brings no content-type, brand, or module of its own: a content-type belongs to its module, and a brand to its wiring.
- **The library runs no job.** The library holds functions with an input and an output, and runs no whole job of its own.
- **Only the library and the baseline ask for the system.** Code is written to run alike on macOS, Windows, and Linux. Where the systems differ, one function of the library or the baseline holds the difference, and a module calls it without asking which system it runs on.
- **A description, then sections in one order.** A file opens with a description of what it does, and is split into sections, each opening with a separator: the comment mark, the label in capitals, the dashes that `SEPARATOR_DASHES` of `features/audits/rules/code_form.py` sets, and the comment mark. The labels come in the order of `SECTION_ORDER` of the same file, each only where the file needs it, and a section `CORE` carries a name.
- **One-line docstrings and telling names.** Each function has a docstring of one line, and a name says what the thing is.
- **One job each, with helpers reused.** Each function does one job, and an existing helper is reused before a new one is written, the library's first.
- **No unused function.** Every function is called somewhere.
- **A problem never stops a session.** A problem found while wiring is a wiring issue, and a session goes on.

## Documents

- **A document describes the present.** A document describes how a thing is now: no history, plan, progress, or work list.
- **A document defines its subject.** It defines what a thing is and what it does, and says what a thing is not only where clarity needs it.
- **A document names a value by its key.** A value that code or configuration holds is named by its key and where it lives.
- **A README stays at its own level.** A README of the engine names only what sits directly beneath it. The rule covers no README outside of the engine, nor one inside a folder of `examples/`, which shows such a place.
- **Tables of options are generated.** A table of options in a README is written by the script that `{{SCRIPT:options-table}} <module folder>` runs.
- **Sound fences and references.** A code fence opens at the start of its line, and every path, skill, script, and placeholder that a document names exists.

## Tests

- **A module's tests mirror the module.** A module's tests sit in `__tests__/` at its root and its fixtures in `__fixtures__/`, each in the module's own folder structure.
- **The places of the engine's own tests.** The tests of the baseline and the library sit in `baseline/__tests__/` and `lib/__tests__/`, and the tests that check the whole engine in `__tests__/` at the engine's root.
- **Test files named after what they test.** A test file is named `test_<name>.py` after what it tests.
- **Made-up data in tests.** A test uses made-up data.
- **Temporary homes and fake agents.** A test that wires, launches, or creates uses a temporary home and a temporary engine root, and only a fake agent program.
- **Tests that run the real code and can fail.** A test swaps out only time, randomness, input, and the network, reads a value from where it is defined, and can fail.
- **A test for each script and brand wiring.** Each script of a module has a test, and each brand wiring of a module has a test of it.
- **One test file at a time.** The tests run from the engine's root with `python3 -m unittest`, one test file at a time, each under a time limit, as the engine's `MAINTENANCE.md` says.

## Versions and the changelog

- **The version and its forms are recorded together.** `version.json` states the engine's version as `<breaking>.<added>.<fixed>`, and `version-forms.json` records the engine's forms with it.
- **Only the engine states its version.** No module inside the engine, a fixture or an example included, states an `engine_version`: that field is for a module outside of it.
- **A changed form brings a new version.** A change of a recorded form comes with a new version: the breaking number when a profile written for the old version needs a change, the added number otherwise.
- **Scripts find the changes and write the changelog.** `{{SCRIPT:forms}} --root <engine folder>` lists each change of form, and `{{SCRIPT:changelog}} --root <engine folder>` writes the entry of a new version into `changelog.md` and records the forms. The entry's brief description is then written in place of its comment line.
