# Maintaining seed-library

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

`__tests__/content/skills/seed-intake/scripts/test_list_catalogue.py` runs the script on a temporary catalogue file: its lines come out sorted, and a missing file or a call without one fails.

`__tests__/content/checks/label-year/scripts/test_check.py` runs the check `label-year` with a file name in its variable: a name with a four-digit year passes, and a name without one, or with a longer number, is a finding that names the file.

`__tests__/features/varieties/test_validate.py` runs the validator of `varieties` through the baseline's validator runner: a document with a description and a body is one entry named by its file, each document of the module's content is valid, and a document with no frontmatter, an empty description, no body, or a file that is no markdown is refused. A document with a description over the cap `description_chars` stays, with a warning.

The test of the status script, in the folder of `__tests__/features/status/wiring/` for its brand, runs it: it prints the number of the module's variety documents.

## Generated files

None.

## Forms that others rely on

It hands the form `skill`, one per variety document. A change to that form in the library is a change to the connector of `features/varieties/`.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. A change to the skill `seed-label-print` keeps its amendable part `Checks`, which other modules' amendments name. A new value of `label_style` needs its own `when` stretch in the skill `seed-intake` and in the instructions, and a line in the README's table of options.
