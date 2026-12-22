# Maintaining statusline

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says. They sit in `__tests__/features/`, mirroring the features:

- `line/`: the renderer, the handed groups' commands, fitting to the width, and the parts file.
- `line/wiring/shared/`: the choice of the groups from the handed parts and the option.
- `line/wiring/<brand>/`: a temporary profile with a fixture module handing a part, this module, and the brand's agent module, then the status line run as the agent runs it.
- `limits/`: the text of the group, the figures read from the brand's input, and the part as a status line of a fixture module takes it.

## Generated files

The parts file, `status-line.json` in the module's folder of the wired folder, in the form that `features/line/status_parts_file.py` sets.

## Forms that others rely on

- The form `status_line_part`, which this module reads and hands.
- The variables that a group's command finds in its environment: the session's wired folder, brand, and identifier.
- The settings entry that each brand's wiring hands to that brand's settings file.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. Reading an agent's status line input stays in that brand's wiring.
