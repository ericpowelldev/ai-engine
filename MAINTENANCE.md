# Maintaining the engine

What is common to maintaining and auditing every part of the engine. The baseline, the library, and each module have a `MAINTENANCE.md` for what is particular to them. A path here is relative to the engine's folder.

## Tests

Every module, the baseline, and the library keep their tests in one `__tests__/` folder and their fixtures in one `__fixtures__/` folder, both at the top of the part and both mirroring its folders from there down. The tests of the engine as a whole sit in `__tests__/` at the engine's root, with their fixtures in `__fixtures__/` beside it. A test file is `test_<name>.py`, and no `__tests__/` folder has an `__init__.py`.

Run one test file from the engine's root, under a time limit:

```
timeout <seconds> python3 -m unittest <path of a test file>
```

The option `audits.test_timeout_seconds` of `modules/maintenance` is the limit that its audit of tests uses.

One command runs every test in one process, from the list of every test file in a `__tests__/` folder and outside a `__fixtures__/` folder:

```
python3 -m unittest $(find . -name 'test_*.py' -not -path '*/__fixtures__/*' -path '*/__tests__/*' | sort)
```

Every test file passes alone and in the one process, so a script is always found by its path, never by a bare name.

**On every system.** At every push, the jobs of `.github/workflows/tests.yml` run every test on macOS and on Windows, with the oldest Python that the engine runs on and with a new one. Push a change to a branch of its own first, and bring it to the main branch, which the machines update from, only once they pass on that branch. A test holds on both systems: it makes a link with `lib/__tests__/links.py` and a program with `write_program` of `baseline/__tests__/engine_test_helpers.py`, and is skipped on a system only for what that system does not have.

**Off the machine's own files.** A test that wires or launches uses a temporary home, a temporary engine root of links to the real engine's parts, and only a fake agent program on its path. No test writes the real home folder, a real shell startup file, or the engine's own `.local/`, and none finds or starts a real agent. The helpers for this are in `baseline/__tests__/` (`baseline/MAINTENANCE.md`).

## Generated files

The feature `engine_audit` of `modules/maintenance` has the scripts that write these:

- **The table of a module's options,** in a `README.md` that has it between two marker lines, is written by `options-table` from the `options` of the module's `module.json`. With `--check`, the script writes nothing and reports a table that differs.
- **The entry of a version** in `changelog.md` is written by `changelog`, which also records the forms of that version. Whoever maintains the engine then writes the entry's brief description in place of its comment line.

## Forms that others rely on

- **A module's form:** a folder with a `module.json`, whose fields and folders `docs/modules.md` describes. Every module of the engine has a `README.md` that says what it is, and a `MAINTENANCE.md` with four parts: how its tests run, which of its files are generated and how, which forms it hands or reads that others rely on, and which parts of the engine's maintenance apply to it. `templates/module/` holds both documents with their parts to fill in.
- **The handed forms** between modules are in `lib/forms/` (`lib/MAINTENANCE.md`). **The baseline's forms,** such as the launch facts and a connector's context, are in `baseline/MAINTENANCE.md`.
- **The forms of a version:** the keys of the `options`, `features`, and `content_types` of each module with the type of each value, and the forms that the code states (`modules/maintenance/docs/version-forms.md`).

## The engine's maintenance

`modules/maintenance/MAINTENANCE.md` gives the engine's versions, its changelog, and its sweep. The skill `engine-standards` of the same module states how the engine's files, code, documents, and tests are written.

## Auditing

An audit judges a module, or the engine, in two parts: scripted audits find candidate problems mechanically, and readers answer questions about pieces of it with quoted evidence, with a second reader who checks their findings and a gate that refuses the report until the reading is proven. An audit changes nothing: each fix is decided after its report. `modules/maintenance/docs/register.md` says what checks each principle, and how to add a check.

`__tests__/test_principles.py` runs the scripted audits, all but `tests`, `validity`, and `name_clashes`, on the engine, the baseline, each module of `modules/`, and each module of an example, one test for each. A test fails on a new finding until it is fixed, or listed with its reason in an `audit/exceptions.json` (`modules/maintenance/docs/audits.md`, *Exceptions*). A finding listed as open does not fail it. Run one target at a time:

```
python3 -m unittest __tests__.test_principles.PrinciplesTest.test_engine
```

The other tests are `test_baseline`, `test_module_<name>`, and `test_example_<example>_<name>`, with each hyphen of a name written as `_`.

- **Audit items.** A module's items are in its `audit/items.json`, in the form that `lib/forms/forms.md` gives. A module without the file has none. `__tests__/test_audit_items.py` checks the items of every module and the baseline against the form, and that each judged one has a planted pair.
- **A module.** The skill `audit-module` of `modules/maintenance` audits one module, whichever it is. Only the architect starts it, with the module to audit. After the report, and as separate work, the skill drafts a cut for each piece of the module that is over a cap, and writes only those that the architect approves. The module's documents say which audit items judge a module.
- **The engine.** The skill `audit-engine` of the same module audits the engine as a whole. A profile turns on its feature `engine_audit` in its `configuration`:

```json
{ "configuration": { "engine-maintenance": { "features": { "engine_audit": true } } } }
```
