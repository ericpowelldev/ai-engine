# Forms

## An activity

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

## Entries

Each rule and each gotcha is one entry, named by its own `name`, unique within its activity. An entry of a later module with the same name replaces the earlier one.

- A rule has a `statement` (required), `parts` (a list of `{"label", "text"}`), and a `why`.
- A gotcha has a `trap`, a `cause`, and a `do`, all required.
- Both may have `prefer` and `avoid`, each `{"type", "lines"}`: the type `text` is shown as plain text, any other type as a code block in that language.
- Both may have `wiring`, with the routing lists `agent_roles`, `agent_brands`, and `platforms`, each a list of text. Any other key of `wiring` is `<brand>`, a group for that one brand.
- Both may have `metadata`, an object of free fields that the agent never receives. A `confirmed` field is a year-month-day date, never earlier than a readable `date`.

## What a wiring makes of the activities

| Activities | Handed as |
|---|---|
| An activity that is not always on, with an entry for the main session | A piece loaded on demand of the content-type `activities`: its `load_when` as the description, its entries in name order as the body, and its file patterns |
| An always-on activity, with an entry for the main session | A piece of the always-on text of the content-type `activities`, at the option `place` |
| The always-on entries for workers | One part for a worker of the content-type `activities` |
| Each entry with `metadata` | The metadata of an entry, with its kind `rule` or `gotcha` |
| The activities loaded on demand with file patterns | A part for the orientation report, `predicted activities`, that runs the script `predict` at the start of a session |

When the entries of one activity come from several modules, the activity's `load_when` is the one of the last module in load order that states one, and its file patterns are those of the last that states any. That module brings the activity, so its place in the load order and its measured loads are the activity's.
