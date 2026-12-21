# seed-library

The work of a community seed library: its instructions and terms for every session, the rules of cataloguing, a guide that prints labels, a check on label files, the procedure that logs returned seeds, a script that prints the seed catalogue, and the settings of its sessions.

- `module.json` declares the module, its option, and its script.
- `content/` holds the module's content of the content-types `instructions`, `glossary`, `activities`, `guides`, and `checks`.
- `procedures/` holds the procedure `seed-intake`.
- `utils/` holds the module's script code.
- `wiring/<brand>/` holds the module's settings document for one brand, `wiring/<brand>/settings.json`, and a `README.md` that says what it sets.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.

## Options

| Option | What it does |
|---|---|
| `label_style` | What a packet's label shows, as the procedure `seed-intake` says: `plain` for the plant's name, `dated` for the harvest year and the donor's initials too, and `swap` for the number of its swap table too. A profile sets it under `modules.seed-library` of its `module-config.json` |

## Scripts

| Script | What it does |
|---|---|
| `catalogue <catalogue file>` | Prints the varieties of a catalogue file, one per line, sorted. It exits with an error when the file is missing |

It starts through the engine's entry script, as `run.sh run <entry name> catalogue`.

## Procedures

- `seed-intake`, started by the architect or the agent with the member's name: logs each returned packet, sets aside a packet that cannot be lent, labels each logged packet by `label_style`, and prints the catalogue.

## Forms handed and read

This module hands and reads no form. Its content reaches a session through the modules of its content-types, and its settings document through the engine's handling of settings documents.

The instructions fill the env `SEED_LIBRARY_SITE` of the profile, the library's public page.
