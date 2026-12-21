# Maintaining session-stack

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

The test of the script resolves a temporary profile on a temporary engine root with a temporary home.
## Generated files

None.

## Forms that others rely on

None is handed. The script reads three forms that other modules keep: the session value `flow`, through `lib/sessions/flow.py`, the option `default_flow` in the settings of the loaded module that handles the content-type `flows`, and each loaded module's agent settings document `wiring/<brand>/settings.json`, through `lib/forms/settings_document.py`, from which it shows the `settings` of each `enforce` group and the `patterns` of each `ignore` group. It prints the lines of a stack in the form of the library's `options` folder, which builds the sections and the lines of settings with their sources.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. The script reads the profile through the baseline's resolving, so a change to how a profile resolves shows in the stack with no change here.
