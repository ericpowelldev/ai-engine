# Maintaining agent-claude

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says. `__tests__/wiring_test_kit.py` builds the context of one connector on a temporary folder. The test of the skills `test_wired_profile.py` wires a small profile whole, with the fixture module `bakery-day`. No test finds or starts the real agent.

## Generated files

The table of options in `README.md` is generated from `module.json`. In the wired folder, the wiring writes the files of the brand, as the `README.md` of each `wiring/<brand>/` says.

## Forms that others rely on

- **Handed in a neutral form:** the launch facts, the place of the transcript reader, and the claims of the places where the agent writes files by itself.
- **Handed in the brand's own form:** the wake handoff, and the settings entries that other modules' wiring for the brand hands to this one. The names and shapes are in the `README.md` of `waking` and of `settings`.
- **Measured loads:** a skill's description, as written, and its body; the line of a pointer file; and each piece of the always-on text. Each counts to the module that brought the text, under its content-type.
- **Found by name:** `always_on_file.py` with `INSTRUCTION_FILE`, which the baseline's test helpers read, and `product-words.json` in a feature's `wiring/<brand>/`, which the audits of brand words read.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. The order of the features matters: `settings` comes before `addons`, which reads the settings that `settings` has written. The settings are merged in the last phase, so a settings entry that a module loaded after this one hands in that phase is not in the merge. The stock order lists the module last.
