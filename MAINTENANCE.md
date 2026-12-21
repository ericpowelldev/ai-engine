# Maintaining the engine

What is common to maintaining and auditing every part of the engine. The baseline and the library each have a `MAINTENANCE.md` of their own, for what is particular to them, and so does each module. A path here is relative to the engine's folder. The owner is the person who maintains the engine, or a copy of it.

## Tests

The baseline and the library keep their tests in a `__tests__/` folder beside each topic. A module keeps its tests in `__tests__/` and its fixtures in `__fixtures__/` at its root, each in the module's own folder structure. A test file is `test_<name>.py`, and no `__tests__/` folder has an `__init__.py`. The tests that check something across the whole engine are in `__tests__/` at the engine's root.

From the engine's root, run each test file alone, as its own command, with a time limit:

```
timeout <seconds> python3 -m unittest <path of the test file>
```

- **One file per command.** A whole folder, a whole suite, or a loop over files is never one run. The tests that a change needs are those of the code that changed, and those of each script and procedure it touches.
- **The time limit** is the setting `test_timeout_seconds` of the stock module `maintenance-engine`, stated in its `module.json`. A test that goes over it is a failure to fix, and the limit stays.
- **Off the machine's own files.** A test that wires or launches uses a temporary home, a temporary engine root of links to the real engine's parts, and only a fake agent program on its path. No test writes the real home folder, a real shell startup file, or the engine's own `.local/`, and no test finds or starts a real agent. The helpers for this are in `baseline/__tests__/` (`baseline/MAINTENANCE.md`).

The procedures `engine-tests` and `engine-standards` of `maintenance-engine` state how the tests run and what every test keeps to.

## Generated files

- **The table of a module's options**, in a module's `README.md` that holds it between two marker lines, is written by the script `options-table` of `maintenance-engine`, from the `options` of the module's `module.json`. With `--check`, the script writes nothing and reports a table that differs.
- **The entry of a version** in `changelog.md` is written by the script `changelog` of `maintenance-engine`, which also records the forms of that version. The owner then writes the entry's brief description in place of its comment line.

## Forms that others rely on

- **A module's form:** a folder with a `module.json`, whose fields and folders `docs/modules.md` describes. Every module has a `README.md` that says what it is, and a `MAINTENANCE.md` with four parts: how its tests run, which of its files are generated and how, which forms it hands or reads that others rely on, and which parts of the engine's maintenance apply to it. `templates/module/` holds both documents with their parts to fill in.
- **The forms that modules hand each other** are in `lib/forms/` (`lib/MAINTENANCE.md`). **The forms that the baseline defines,** such as the launch facts and a connector's context, are in `baseline/MAINTENANCE.md`.
- **The engine's forms of a version:** the form of the `options` and of the `content_types` of each module, its keys and the type of each value.

## The engine's maintenance

### Versions and the changelog

`version.json` states the engine's version, as `<breaking>.<added>.<fixed>`, and the `engine_version` of every stock module's `module.json` states the same version. A change of the engine's forms comes with a new version: the breaking number changes when a profile's settings written for the old version need a change, and the added number otherwise. The script `forms` of `maintenance-engine` lists each change of form since the forms recorded with the version, and the script `changelog` writes the entry of the new version. The procedure `engine-standards`, section *Versions and the changelog*, gives the steps, and `docs/maintenance.md` says what a new breaking version means for an architect's profiles and modules.

### The sweep

`__tests__/test_engine_is_neutral.py` is the engine's sweep. It checks that only a module's `wiring/<brand>/`, `__tests__/wiring/<brand>/`, and `__fixtures__/wiring/<brand>/` folders name a brand of agent, tests and fixtures included (the parts that are scanned come from `lib/audits/neutral_parts.py`, the same list that the brand audits of the maintenance modules read), that no module names another module, that no file of the engine names a person, and that every module is in its form and listed by the engine's own profile. A change to any part of the engine keeps the sweep passing.

### The standards

The procedure `engine-standards` of `maintenance-engine` states the standards that every file, piece of code, document, and test of the engine keeps.

## Auditing

An audit reads a module, or the engine, in full and judges it, in two parts: scripted audits that find candidate problems mechanically, and readers who answer a list of questions with quoted evidence, with a second reader who checks their findings and a gate that refuses the report until the reading is proven. An audit changes nothing: each fix is decided after its report.

- **Audit items.** A module's questions are its audit items, a list in its `audit/items.json`, each with a `name`, a `question`, and the `evidence` that answers it. A module without the file has none. `lib/forms/audit_items.py` defines the form, and `__tests__/test_audit_items.py` checks every module's items against it.
- **A module.** The stock module `maintenance-module` audits one module, whichever it is, through its procedure `audit-module`, which the architect starts with the module to audit. Its README says which audit items judge a module.
- **The engine.** The stock module `maintenance-engine` audits the engine as a whole through its procedure `audit-engine`, which the owner starts, and applies the fixes accepted from its report with its script `fixes`. It is off in the engine's own profile. A profile turns it on with one line in its `load-order.json`:

```json
{ "name": "maintenance-engine", "enabled": true }
```

`docs/load-order-and-settings.md` says how such a line is laid over the inherited load order.
