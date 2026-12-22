# The generated table of options

A module's README can hold a table of the module's options and features with their defaults, written from its `module.json` so that it never goes stale. The script `options-table <module folder>` writes it, and `--check` compares it without writing. The table is rendered by the engine's library, in `lib/options/options_table.py`.

## The marker lines

The table sits between two marker lines of the README, each alone on its line, named by `START_LINE` and `END_LINE` of `lib/options/options_table.py`:

```markdown
<!-- generated: options -->

| Option | Default |
|---|---|
| `<option>` | `<default as JSON>` |

<!-- /generated -->
```

Everything from the first marker line to the second is replaced whole, the marker lines included, and the rest of the README stays as it is. Each marker line must be there once, the start before the end, or the script stops with nothing written.

## The rows

Each option is one row, in the order of `options` in `module.json`, and then each feature, as `features.<name>`, since a profile sets it as an option too:

- An option whose default is an object with keys is walked, and each of its keys is a row of its own, named by the dotted path, such as `audits.tiers.reader`.
- Every other default, an empty object or a list included, is one row with the whole value.
- A default is written as JSON in a code span, with each `|` escaped so that it stays in its cell.

A module with no options and no features gets the sentence `NO_OPTIONS_TEXT` of the same file in place of the table.

## Checking

With `--check`, the script compares the README with what it would write. It exits 0 when they match, and with `FAILURE_EXIT_CODE` of `baseline/features/entry/script_output.py` and a line on standard error when they differ. A `module.json` or a README that cannot be read, options or features that are no object, or marker lines out of place give `USAGE_EXIT_CODE` of the same file, in both forms of the call.
