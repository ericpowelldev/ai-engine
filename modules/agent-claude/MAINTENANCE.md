# Maintaining agent-claude

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

The tests build each connector's context on a temporary folder through the shared kit `wiring_test_kit.py` beside them, import a wiring file through `wiring_file` of the baseline's `engine_test_helpers.py`, and read transcripts from the fixtures in `__fixtures__/wiring/<brand>/`. No test finds or starts the real agent.

## Generated files

None. Every file that the module writes is written into a wired folder at wiring time, through the engine's writer.

## Forms that others rely on

Handed by the module:

- The launch facts, which the baseline reads to launch the agent.
- The places where its agent writes files by itself, as claims in the form `outside_changes_claim` of `lib/forms/`. Any module that reads claims relies on them.
- The place of its transcript reader, in the form `transcript_reader` of `lib/forms/forms.md`.
- The words of the brand's product, in `wiring/<brand>/product-words.json`, in the form of `lib/forms/product_words.py` (`lib/forms/forms.md`). The audits `brand_words` and the engine's sweep read them.
- The brand's wake handoff and the written settings, whose names and shapes are constants of `wiring/<brand>/`, read only by other modules' wiring for the brand.
- The measured loads of each write: a procedure's description and body, a piece's description and body, a pointer file's line, and each piece of the always-on text, each counted to the module that brought the text, under its content-type. Modules that judge loads rely on these parts.

Read by the module:

- The handed procedures, with their `input` and their group of keys for the brand, and the handed pieces of content on demand and of the always-on text, as `lib/forms/forms.md` describes them.
- The pointers of content on demand, in the form `on_demand_pointers` of `lib/forms/forms.md`. Each `{name}` in the line is written as the name of the piece that the pointer file names.
- The settings entries that any module's wiring for the brand hands under the brand's settings handoff. A module that compares the settings file with the settings it was written from keeps its own copy of the merge, since the file is written after that module's last connector runs. The merge and the rules for which handed entry is left out (`settings_merge.py`, and `entry_problem` of `settings_file.py`) change together with that copy.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, every brand word inside `wiring/<brand>/`, and machine safety in every test.
