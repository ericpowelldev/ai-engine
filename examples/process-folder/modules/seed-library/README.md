# seed-library

The work of a community seed library: its instructions and terms for every session, the rules of cataloguing, a skill that prints labels, a skill that logs returned seeds, a check on label files, seed varieties that a session loads when it needs them, a script that prints the library's status, and the settings of its sessions.

- `module.json` declares the module, its features, its options, its envs, its content-type `varieties`, and its script.
- `content/` holds the module's content of the content-types `instructions`, `glossary`, `activities`, `skills`, `checks`, and `varieties`, the module's own, and its agent settings document in `settings/<brand>.json`.
- `features/` holds the module's code, one folder per feature.
- `audit/` holds `items.json`, what an audit of the module checks.
- `docs/` holds one document per concept.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.

## Features

| Feature | What it does |
|---|---|
| `varieties` | Reads the content-type `varieties` and hands each document as a skill |
| `status` | Holds the script `status`, one file per brand |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `label_style` | `"plain"` |
| `limits` | `{"varieties": {}}` |

<!-- /generated -->

- `label_style`: what a packet's label shows: `plain` for the plant's name, `dated` adds the harvest year and the donor's initials, `swap` adds the swap table's number.
- `limits`: by content-type, here `varieties`, which this module handles. `description_chars` is the soft cap on the characters of a variety's description: a longer one stays in, with a wiring issue.

## Scripts

| Script | What it does |
|---|---|
| `status` | Prints one line with the number of varieties the module brings. Its path holds `{brand}`, so the runner starts the file of the session's brand |

It runs as `engine.py run <module path> status`, where the module path is the path of this module's folder.

The skill `seed-intake` brings its own script, `list_catalogue.py`, which prints the varieties of a catalogue file, one per line, sorted, and exits with an error when the file is missing.

## Skills

- `seed-intake`, started only by the architect, with the member's name: logs each returned packet, sets aside a packet that cannot be lent, labels each logged packet by `label_style`, and prints the catalogue.
- `seed-label-print`: prints the labels for a batch of packets.

Both skills write a plant's name by `plant-names.md` of `content/skills/~shared/`.

## Settings

For each brand, `content/settings/<brand>.json` states them:

- Reading the catalogue never asks first.
- A session fetches no outside page.
- The env `SEED_LIBRARY_SITE` of the machine reaches the session's own environment.
- The agent writes `feedbackSurveyState` itself, so a change to it is left unreported.

## Forms handed and read

This module hands each variety as a skill, in the form `skill` of the engine's library (`lib/forms/forms.md`).

The instructions fill the env `SEED_LIBRARY_SITE`, the library's public page, which each machine states in a profile's `.local/env.json`.
