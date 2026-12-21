# seed-library

The work of a community seed library: its instructions and terms for every session, the rules of cataloguing, a guide that prints labels, a check on label files, seed varieties loaded on demand, the procedure that logs returned seeds, scripts that print the seed catalogue and its status, and the settings of its sessions.

- `module.json` declares the module, its options, its content-type `varieties`, and its scripts.
- `content/` holds the module's content of the content-types `instructions`, `glossary`, `activities`, `guides`, `checks`, and `varieties`, the module's own, which is loaded on demand.
- `procedures/` holds the procedure `seed-intake`.
- `utils/` holds the module's script code and the validator of `varieties`.
- `wiring/<brand>/` holds the module's agent settings document for one brand, `wiring/<brand>/settings.json`, the script `status.py` that the script `status` runs for that brand, and a `README.md` that says what it sets.
- `audit/` holds `items.json`, what an audit of the module checks.
- `docs/` holds one document per concept.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `label_style` | `"plain"` |
| `limits` | `{}` |

<!-- /generated -->

- `label_style`: what a packet's label shows: `plain` for the plant's name, `dated` adds the harvest year and the donor's initials, `swap` adds the swap table's number.
- `limits`: the limits of the content-type `varieties`, which this module handles. `description_chars` is the most characters a variety's description may have.

## Scripts

| Script | What it does |
|---|---|
| `catalogue <catalogue file>` | Prints the varieties of a catalogue file, one per line, sorted. It exits with an error when the file is missing |
| `status` | Prints one line with the number of varieties the module brings. Its path holds `{brand}`, so the runner starts the file of the session's brand |

It runs as `engine.py run <module path> <script> [arguments]`, where the module path is the path of this module's folder.

## Procedures

- `seed-intake`, started only by the architect, with the member's name: logs each returned packet, sets aside a packet that cannot be lent, labels each logged packet by `label_style`, and prints the catalogue.

## Forms handed and read

This module hands and reads no form. Its content reaches a session through the modules of its content-types, and its agent settings document through the engine's handling of agent settings documents.

The instructions fill the env `SEED_LIBRARY_SITE` of the profile, the library's public page.
