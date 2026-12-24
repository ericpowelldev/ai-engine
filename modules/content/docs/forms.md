# Forms of the content

## Activities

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

```json
{
  "name": "germination",
  "load_when": "Load when planning a germination test for returned seeds.",
  "filetypes": ["tests/**/*.md"],
  "rules": [
    {"name": "germination-label-trays", "do": "Label every tray with the variety and the start date, such as `Rainbow chard, 4 March`.", "never": "Rely on the order of the trays."}
  ],
  "gotchas": [
    {"name": "germination-cold-window", "trap": "Seeds on the windowsill sprout slowly at night.", "cause": "The glass is cold after sunset.", "do": "Move the trays to the shelf above the radiator at dusk."}
  ]
}
```

### Entries

Each rule and each gotcha is one entry, named by its own `name`, unique within its activity. An entry of a later module with the same name replaces the earlier one.

| Text of a rule | Required | What it says |
|---|---|---|
| `when` | No | The moment the rule applies. Left out when it always does |
| `do` | Yes | The action, with a short example inside the sentence where it helps |
| `never` | No | The mistake to avoid |
| `except` | No | When the rule does not hold |
| `why` | No | The reason, where it changes how the agent applies the rule. Any other reason goes in the `background` of the `metadata` |

| Text of a gotcha | Required | What it says |
|---|---|---|
| `trap` | Yes | The problem that someone meets |
| `cause` | Yes | Why it happens |
| `do` | Yes | How to avoid it or get out of it |

The agent gets each text that an entry has as one line after its name, in the order of these tables.

- Both may have `wiring`, with the routing lists `agent_roles`, `agent_brands`, and `platforms`, each a list of text. Any other key of `wiring` is `<brand>`, a group for that one brand.
- Both may have `metadata` (the engine's `docs/content.md`, section *Metadata*).
- Both may have `example: true`, the mark of an entry that only shows the form.
- Any other field is a wiring issue, and the entry stays in without it.

### What a wiring makes of the activities

| Activities | Handed as |
|---|---|
| An activity that is not always on, with an entry for the main session | The skill `activity-<activity>` of the content-type `activities`: its `load_when` as the description, its entries in name order as the body, and its file patterns |
| An always-on activity, with an entry for the main session | A piece of the always-on text of the content-type `activities`, at the option `place.activities` |
| The always-on entries for workers | One part for a worker of the content-type `activities` |
| The activities that are skills and have file patterns | A part for the orientation report, `predicted activities`, that runs the script `predict` at the start of a session |

An amendment of an activity's skill and a `{{SKILL:activity-<activity>}}` link both name it `activity-<activity>`.

When the entries of one activity come from several modules, the activity's `load_when` is the one of the last module in load order that states one, and its file patterns are those of the last that states any. That module brings the activity, so its place in the load order and its measured loads are the activity's.

## The glossary

### A document

```json
{
  "terms": [
    {"term": "packet", "also": ["packets"], "meaning": "One paper envelope of seeds of a single variety and harvest year."},
    {"term": "swap day", "meaning": "The day each spring when members trade packets.", "wiring": {"agent_roles": ["main"]}}
  ]
}
```

| Field | Required | What it is |
|---|---|---|
| `term` | Yes | The word or phrase, and the entry's name. A term of a later module replaces the same term of an earlier one |
| `meaning` | Yes | What the term means |
| `also` | No | Other forms of the same word, such as a plural |
| `wiring` | No | The group that routes the term: `agent_roles` (`main`, `workers`), `agent_brands`, and `platforms` |
| `metadata` | No | As the engine's `docs/content.md`, section *Metadata*, says |

A document that cannot be read, or is not an object with a list under `terms`, is one wiring issue. A term with a missing field, a field of the wrong form, or a term used twice in one document is a wiring issue, and only that term is left out. A meaning over the soft cap `glossary.meaning` is a wiring issue, and the term stays.

The soft cap `glossary.total` limits the text of all the terms handed to one agent role: the main session's and the workers' are each measured as a whole. A text over it is a wiring issue, and every term stays. When both roles are handed the same text, the two give one issue.

## Instructions

### A document

```markdown
---
description: How every session of the seed library starts.
---

# Seed library

Every packet carries its variety, its harvest year, and its donor.
```

- Each document is one entry, named by its file name without `.md`.
- `description` says what the instructions are for. It is required, and it is never written for the agent.
- The body is required, and is kept without the spacing around it.
- `wiring` is optional and routes the document: the lists `agent_roles` (`main`, `workers`), `agent_brands`, and `platforms`. A document that names no role goes to the main session and to workers.

Only the last loaded module that brings any instructions is used, whatever the roles of its documents. For the main session, each of its documents is a piece of the always-on text, at the option `place.instructions`. For workers, their bodies together are one part for a worker of the content-type `instructions`.

A document that cannot be read, has no frontmatter, has no `description`, has a `wiring` of the wrong form, or has an empty body is a wiring issue, and is left out. A body over the soft cap `instructions.always_on` is a wiring issue, and the document stays.
