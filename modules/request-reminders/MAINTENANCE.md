# Maintaining request-reminders

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says. `__tests__/` and `__fixtures__/` follow the folders of the module. The tests of a brand's wiring run the written action as that brand's agent runs it, with a request and with each kind of turn that gets no note.

## Generated files

The script `options-table` of `modules/maintenance` writes the options table of `README.md` from `module.json`.

## Forms that others rely on

- The form `always_on_text`, in which this module hands the piece that says what the note is.
- The document of the content-type `request-reminders` and its fields.
- The action at a request, which each brand's wiring hands to the settings of that brand's agent.
- The note in the wired folder, `reminders.txt` in the module's folder, which only this module's script reads.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand, and a change to an option is a change of form (`version-forms.json`).

## A new brand

A brand gets a folder `features/reminders/wiring/<brand>/` with a hand connector for the agent's event at a request, and the script `remind` at the path that `module.json` names. The script decides which turns of that agent are no request. Without the folder, a wiring for the brand reports that the reminders do not reach the agent.
