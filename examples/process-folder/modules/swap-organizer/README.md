# swap-organizer

The seed library's spring swap day: the term of the swap host, the flow that prepares and runs the day, an amendment that adds the table sign to the label guide, a reminder of the swap day's order at the start of every session, and a count of the swap tables in the status line.

- `module.json` declares the module, its features, and its script.
- `content/` holds the module's content of the content-types `glossary`, `flows`, and `amendments`.
- `features/` holds the module's code: `reminder/` hands the reminder, and `tables/` holds the script `tables` and the connectors that hand the status line part and write the tables file.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.

## Features

| Feature | What it does |
|---|---|
| `reminder` | Reminds a session of the swap day's order in its orientation report |
| `tables` | Counts the swap tables in the status line |

## Scripts

| Script | What it does |
|---|---|
| `tables <tables file>` | Prints one line with the number of tables that the tables file lists. It exits with an error when the file is missing or has no list of tables |

## Forms handed and read

- It hands the part `swap day` of the orientation report, a text, in the form `orientation_report_part` of the engine's library (`lib/forms/forms.md`).
- It hands the part `tables` of the status line in the form `status_line_part`, whose command runs the script `tables` on `tables.json`, the file that the module writes in its folder of the wired folder.
- Its amendment `seed-label-print` changes the part `Checks` of a skill of that name. When no loaded module brings that skill, the amendment passes silently.
