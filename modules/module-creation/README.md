# module-creation

The questions that settle what a new module is, before the engine creates it with its layout only.

- `module.json` declares the module.
- `procedures/` holds the module's procedures.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.

## Options

This module has no options.

## Procedures

- `create-module`, which only the architect starts, with the module's name and what it is for as its input. It settles the module's name, folder, and the profile that loads it, and creates it from the engine's template with `run.sh create-module --folder <folder> [--name <name>] [--profile <profile folder>]`.
