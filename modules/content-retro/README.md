# content-retro

Tracing one problem from the work back to the content that caused it, and proposing the smallest fix, or none. A retro diagnoses and proposes, and changes no file.

- `module.json` declares the module.
- `procedures/` holds the module's procedures.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.

## Options

This module has no options.

## Procedures

- `retro`: the architect or the agent starts it, with the problem as its input. It traces the problem back to the content that caused it and proposes the smallest fix, or none. It changes no file.
