# swap-organizer

The seed library's spring swap day: the term of the swap host, the flow that prepares and runs the day, an amendment that adds the table sign to the label guide, and a reminder of the swap day's order at the start of every session.

- `module.json` declares the module.
- `content/` holds the module's content of the content-types `glossary`, `flows`, and `amendments`.
- `wiring/shared/` holds the connector that hands the reminder, for every brand.
- `MAINTENANCE.md` says how the module is maintained.

## Options

This module has no options.

## Forms handed and read

- It hands the part `swap day` of the orientation report, a text, in the form `orientation_report_part` of the engine's library (`lib/forms/forms.md`).
- Its amendment `seed-label-print` changes the part `Checks` of a procedure of that name, so a profile that loads this module also loads a module that brings that procedure.
