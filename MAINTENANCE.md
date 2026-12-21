# Maintaining the engine

What is common to maintaining and auditing every part of the engine. The baseline and the library each have a `MAINTENANCE.md` of their own, for what is particular to them, and so does each module. A path here is relative to the engine's folder.
## Tests

Each part of the engine (every module, the baseline, and the library) keeps its tests in one `__tests__/` folder and its fixtures in one `__fixtures__/` folder at the top of the part, each mirroring the part's structure from that level down. A test file is `test_<name>.py`, and no `__tests__/` folder has an `__init__.py`. The tests that check something across the whole engine are in `__tests__/` at the engine's root, with their fixtures in `__fixtures__/` beside it.

From the engine's root, one command runs every test of the engine in one process, from the list of every test file outside a `__fixtures__/` folder:

```
python3 -m unittest $(find . -name 'test_*.py' -not -path '*/__fixtures__/*' | sort)
```

`python3 -m unittest <path of a test file>` runs one test file. Run it under a time limit, as `timeout <seconds> python3 -m unittest <path of a test file>`; the option `test_timeout_seconds` of `maintenance-module` holds the limit that its audit of tests uses. Every test file passes alone and in the one process, so a script is always found by its path, never by a bare name.

**Off the machine's own files.** A test that wires or launches uses a temporary home, a temporary engine root of links to the real engine's parts, and only a fake agent program on its path. No test writes the real home folder, a real shell startup file, or the engine's own `.local/`, and no test finds or starts a real agent. The helpers for this are in `baseline/__tests__/` (`baseline/MAINTENANCE.md`).

## Generated files

- **The table of a module's options**, in a module's `README.md` that holds it between two marker lines, is written by the script `options-table` of `maintenance-engine`, from the `options` of the module's `module.json`. With `--check`, the script writes nothing and reports a table that differs.
- **The entry of a version** in `changelog.md` is written by the script `changelog` of `maintenance-engine`, which also records the forms of that version. The owner then writes the entry's brief description in place of its comment line.

## Forms that others rely on

- **A module's form:** a folder with a `module.json`, whose fields and folders `docs/modules.md` describes. Every module has a `README.md` that says what it is, and a `MAINTENANCE.md` with four parts: how its tests run, which of its files are generated and how, which forms it hands or reads that others rely on, and which parts of the engine's maintenance apply to it. `templates/module/` holds both documents with their parts to fill in.
- **The forms that modules hand each other** are in `lib/forms/` (`lib/MAINTENANCE.md`). **The forms that the baseline defines,** such as the launch facts and a connector's context, are in `baseline/MAINTENANCE.md`.
- **The engine's forms of a version:** the form of the `options` and of the `content_types` of each module, its keys and the type of each value.

## The engine's maintenance

The engine's versions and changelog, its sweep, and its standards are in `modules/maintenance-engine/MAINTENANCE.md`.

## Auditing

An audit reads a module, or the engine, in full and judges it, in two parts: scripted audits that find candidate problems mechanically, and readers who answer a list of questions with quoted evidence, with a second reader who checks their findings and a gate that refuses the report until the reading is proven. An audit changes nothing: each fix is decided after its report.

- **Audit items.** A module's questions are its audit items, a list in its `audit/items.json`, each with a `name`, a `question`, and the `evidence` that answers it. A module without the file has none. `lib/forms/audit_items.py` defines the form, and `__tests__/test_audit_items.py` checks every module's items against it.
- **A module.** The stock module `maintenance-module` audits one module, whichever it is, through its procedure `audit-module`, which the architect starts with the module to audit. Its documents say which audit items judge a module.
- **The engine.** The stock module `maintenance-engine` audits the engine as a whole (`modules/maintenance-engine/docs/audit.md`). It is off in the engine's own profile. A profile turns it on with one line in its `load-order.json`:

```json
{ "path": "engine:modules/maintenance-engine", "enabled": true }
```

`docs/load-order-and-settings.md` says how such a line is laid over the inherited load order.
