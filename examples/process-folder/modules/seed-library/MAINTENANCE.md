# Maintaining seed-library

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

`__tests__/utils/catalogue/test_list.py` runs the script on a temporary catalogue file: its lines come out sorted, and a missing file or a call without one fails.

`__tests__/content/checks/label-year/test_check.py` runs the check `label-year` with a file name in its variable: a name with a four-digit year passes, and a name without one, or with a longer number, is a finding that names the file.

`__tests__/utils/varieties/test_validate.py` runs the validator of `varieties` through the baseline's validator runner: a document with a description and a body is one entry named by its file, each document of the module's content is valid, and a document with no frontmatter, an empty description, no body, a description over the limit `description_chars`, or a file that is no markdown is refused.

## Generated files

None.

## Forms that others rely on

None is handed or read.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. A change to the guide `seed-label-print` keeps its amendable part `Checks`, which other modules' amendments name. A new value of `label_style` needs its own `when` stretch in the procedure `seed-intake` and in the instructions, and a line in the README's table of options.
