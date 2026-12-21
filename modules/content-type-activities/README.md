# content-type-activities

The content-type `activities`: one JSON document per activity, a kind of work with the rules and gotchas that hold while the agent does it. A wiring hands each activity as a piece of content loaded on demand, or as always-on text, for every brand.

- `module.json` declares the module, its content-type, its options, and its script `predict`.
- `utils/` holds the code of the module's validator and script.
- `wiring/shared/` hands the activities, for every brand.
- `docs/` explains the validation of an activity, its rendered form, and the script `predict`, one document per topic.
- `audit/` holds the questions that an audit of a module's activities asks.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it sets |
|---|---|
| `limits` | The size limits that the validator applies, in up to three groups: `activity` (`load_when_chars`), `rule` (`statement_chars`, `why_chars`, `max_parts`, `part_chars`, `example_lines`, `example_chars`, `entry_chars`), and `gotcha` (`trap_chars`, `cause_chars`, `do_chars`, `example_lines`, `example_chars`, `entry_chars`). A limit that is missing, or no whole number, means none. An entry over a limit is a wiring issue and is left out; a `load_when` over its limit is a wiring issue and the activity stays |
| `place` | The place of the always-on activities in the always-on text, a lower place first. A value that is no whole number is a wiring issue, and the always-on activities are not handed |

## Scripts

`run.sh run <entry name> predict <patterns file> <folder>` walks the folder, skipping each folder whose name starts with a dot, up to a bound on the files walked, and prints each activity whose file patterns match a file, with its first matching file and how many more match. The wiring writes the patterns file into the wired folder at `<entry name>/activity-patterns.json`.

## Forms handed and read

### An activity

The content-type sits at `content/activities/<activity>.json` of any module.

| Field | Required | Meaning |
|---|---|---|
| `name` | Yes | The activity's name, equal to the file's name without `.json` |
| `load_when` | Unless `always_on` is true | The text by which the agent decides to load the activity |
| `always_on` | No | True for an activity that every session receives whole. False when missing |
| `filetypes` | No | File patterns, relative to the folder the work is in, of the files this activity concerns |
| `rules` | No | The list of the activity's rules |
| `gotchas` | No | The list of the activity's gotchas |

An always-on activity named `global` goes to every brand of agent. Any other always-on activity is named for a brand and goes to that brand alone.

A file pattern uses `**/` for any number of folders or none, `**` for any text, `*` for any text without a slash, and `?` for one character other than a slash. Each alternative is a pattern of its own.

```json
{
  "name": "germination",
  "load_when": "Load when planning a germination test for returned seeds.",
  "filetypes": ["tests/**/*.md"],
  "rules": [
    {"name": "germination-label-trays", "statement": "Label every tray with the variety and the start date."}
  ],
  "gotchas": [
    {"name": "germination-cold-window", "trap": "Seeds on the windowsill sprout slowly at night.", "cause": "The glass is cold after sunset.", "do": "Move the trays to the shelf above the radiator at dusk."}
  ]
}
```

### Entries

Each rule and each gotcha is one entry, named by its own `name`, unique within its activity. An entry of a later module with the same name replaces the earlier one.

- A rule has a `statement` (required), `parts` (a list of `{"label", "text"}`), and a `why`.
- A gotcha has a `trap`, a `cause`, and a `do`, all required.
- Both may have `prefer` and `avoid`, each `{"type", "lines"}`: the type `text` is shown as plain text, any other type as a code block in that language.
- Both may have `wiring`, with the routing lists `agent_roles`, `agent_brands`, and `platforms`, each a list of text. Any other key of `wiring` is `<brand>`, a group for that one brand.
- Both may have `metadata`, an object of free fields that the agent never receives. A `confirmed` field is a year-month-day date, never earlier than a readable `date`.

### What a wiring makes of the activities

| Activities | Handed as |
|---|---|
| An activity that is not always on, with an entry for the main session | A piece loaded on demand of the content-type `activities`: its `load_when` as the description, its entries in name order as the body, and its file patterns |
| An always-on activity, with an entry for the main session | A piece of the always-on text of the content-type `activities`, at the option `place` |
| The always-on entries for workers | One part for a worker of the content-type `activities` |
| Each entry with `metadata` | The metadata of an entry, with its kind `rule` or `gotcha` |
| The activities loaded on demand with file patterns | A part for the orientation report, `predicted activities`, that runs the script `predict` at the start of a session |

When the entries of one activity come from several modules, the activity takes its `load_when` from the last module in load order that states one, and its file patterns from the last that states any. That module brings the activity, so its place in the load order and its measured loads are the activity's.

An entry is rendered as a heading with its name, then its statement, parts, and why, or its trap, cause, and do, then its examples. Its `wiring` and `metadata` are never rendered.
