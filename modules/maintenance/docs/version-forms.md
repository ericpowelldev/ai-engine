# The forms of a version and the changelog

A profile and a module are written against the engine's forms, so the engine records those forms with each version and lists what changed in form in each changelog entry. The scripts `forms` and `changelog` do both. Each works on the engine folder given with `--root`, else the engine's root that the session's variable names, else the engine that runs the script.

## A form

The form of a value is the name of its type, and the form of an object is the form of each of its keys, in key order. The type names are those of Python: `str`, `int`, `float`, `bool`, `list`, and `null` for a JSON null. A list's form is `list`, whatever it holds.

The forms of the declarations are computed from the `module.json` of the baseline and of each folder of `modules/`, by the folder's name:

- **`options` and `features`:** the form of each of these objects. A module with none is left out.
- **`content_types`:** for each content-type that the module declares, by its name, the form of its whole declaration.

`limits` is the form of the section `limits` of the engine's own profile: the name of each limit, and the type of its value. It is left out when the profile or the section is missing.

The code forms are read from the engine's code as text, and each row of `CODE_FORMS` in `features/engine_audit/scripts/forms.py` names one: its name in the record, its file, and its class or constant.

- **A class:** each field of the class, with the text of its type as the code writes it.
- **A constant:** each text that the constant is built from, with the form `text`. A constant is built from texts, lists of them, and names of other constants, of the same file or imported from another file of the engine.

A code form whose file is missing is left out. A file that holds no such class, or a constant built from anything else, stops the script with `USAGE_EXIT_CODE` of `baseline/features/entry/script_output.py`.

## The record

`version-forms.json` sits beside `version.json` at the engine's root:

```json
{
  "version": "<breaking>.<added>.<fixed>",
  "forms": {
    "options": { "<module>": { "<option>": "<type>", "<group>": { "<option>": "<type>" } } },
    "features": { "<module>": { "<feature>": "<type>" } },
    "content_types": { "<module>": { "<content-type>": { "<key>": "<type>" } } },
    "limits": { "<group>": { "<limit>": "<type>" } },
    "<code form>": { "<field or text>": "<type or text>" }
  }
}
```

It holds `version`, the version that `version.json` stated when the forms were recorded, and `forms`. `forms --write` records the forms of the engine as it is, and `changelog` records them after writing its entry.

## What changed in form

The recorded forms and the computed forms are compared leaf by leaf. A leaf is named by its dotted path from the top of `forms`, such as `options.<module>.<option>`, and an empty object is a leaf of its own with the form `object`. Each difference is one line, in path order:

- `added <path>: <type>`, for a leaf that the recorded forms lack.
- `removed <path>`, for a leaf that the computed forms lack.
- `changed <path>: <old type> to <new type>`, for a leaf whose type differs.

`forms` without `--write` prints these lines. It fails, with `FAILURE_EXIT_CODE` of the same file, when the forms differ and the breaking and added numbers of `version.json` are still those of the recorded version: a change of form needs a new version first. With no recorded forms, or with a new breaking or added number, it prints nothing and passes.

## A changelog entry

`changelog.md` at the engine's root starts with the line `# Changelog`, and its entries follow, the newest first. `changelog` writes the entry of the version in `version.json`:

```markdown
## <version> (<YYYY-MM-DD>)

<!-- Brief description of this version, written by an agent. -->

Changes of form:

- <one line of what changed in form>
```

The date is today, or the one `--date` gives. The list holds one line per difference, or the single line `- none` when nothing changed or no forms are recorded yet. The comment line is the place of the version's brief description, written by hand. The entry goes first, under `# Changelog`, which is added when the file lacks it. The forms are then recorded with the version. When the changelog already has an entry of the current version, the script changes nothing.
