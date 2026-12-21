# content-type-guides

The module of the content-type `guides`: a guide in one markdown file, or a guide folder that holds guides and the background documents they share. A wiring turns each guide into a procedure or into a piece of content loaded on demand, for every brand.

- `module.json` declares the module, its content-type, and its options.
- `utils/` holds the code of the module's validator.
- `wiring/shared/` holds the wiring for every brand.
- `audit/` holds the questions that an audit asks of every module with guides.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it sets |
|---|---|
| `limits` | A group with one limit, `description_chars`: the most characters a guide's description may have. The validator checks it, and a guide over it is a wiring issue and is left out. Without a whole number, there is no limit |

## Forms handed and read

### A guide

The content-type sits at `content/guides/` of any module. Each item there is a guide file `<guide>.md`, or a guide folder `<folder>/`. A guide is named by its file's name without `.md`, and a guide of a later module replaces the guide of the same name of an earlier one.

A guide opens with a frontmatter between two lines of `---`, then its body:

```markdown
---
description: Print the labels for a batch of packets. Use by name before a swap.
input: the batch name
trigger: by_name
---

# Seed label print

Count the packets first, then print one label for each.
```

| Key | Required | Meaning |
|---|---|---|
| `description` | Yes | What the guide is for and when it fits |
| `input` | No | What the guide is started with, shown as a hint |
| `trigger` | No | How the guide starts: `auto`, `by_name`, or `manual`. `auto` when missing |
| `wiring` | No | The routing lists `agent_roles`, `agent_brands`, and `platforms`, and a group of keys for each brand |
| `metadata` | No | A group of free keys |
| `filetypes` | No | A list of file patterns that the guide's work is recognized by |

Each line of the frontmatter is `key: value`. A value is a plain text, a quoted text, a list in brackets in JSON's form, or a list of `- item` lines indented below its key. A key with no value opens a group, whose keys are indented by two spaces more.

A key of `wiring` that is not a routing list is the group of keys for the brand of that name, which only that brand's wiring reads. Its name is lowercase letters and digits joined by single hyphens.

### A guide folder

In a guide folder, a markdown document with a frontmatter is a guide, and one without is a background document that every guide of the folder carries. A guide points to a background document by its file's name, in backticks or as a link target. Any other item of the folder is a wiring issue and is left out, and a folder with no guide is a wiring issue.

### What a wiring makes of a guide

Only a guide that goes to the main session is used: one whose `agent_roles` is empty or names `main`.

| Trigger | Handed as | Who may start it |
|---|---|---|
| `by_name` | A procedure, with the guide's `input` and its groups of keys per brand | The architect or the agent |
| `manual` | A procedure, with the guide's `input` and its groups of keys per brand | Only the architect |
| `auto` | A piece of content loaded on demand of the content-type `guides`, with its file patterns, its `input`, and its groups of keys per brand | The agent loads it when the work reaches it |

Each procedure and piece is handed as brought by the module of the guide, so a later module wins by that module's place in the load order, and its measured loads count to that module.

Each background document is written into the wired folder at `documents/<module>/<folder>/<file>`, where `<module>` is the entry's name of the module that brings the guide folder. Each pointer to a background document, in a guide or in another background document of the folder, becomes the absolute path of that copy, and the anchor of a link stays. The documents are written after the content steps, so their placeholders and amendable parts are handled like those of the guides.
