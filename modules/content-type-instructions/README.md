# content-type-instructions

The content-type `instructions`: what every session of the agent needs before anything else. A module brings it as markdown documents in `content/instructions/`, and each document's body becomes a piece of the always-on text.

- `module.json` declares the module, its content-type, and its options.
- `utils/` holds the code of the module's validator.
- `wiring/shared/` hands the instructions as always-on text, for every brand.
- `audit/` holds the questions that an audit of a module's instructions asks.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it does |
|---|---|
| `limits` | The limits that the validator checks. `max_chars` is the most characters a body may have, a whole number. When it is missing or no whole number, a body has no limit |
| `place` | The place of the instructions in the always-on text, a whole number. A lower place comes first, and the documents of one place come in load order |

## Forms handed and read

### A document

```markdown
---
description: How every session of the seed library starts.
---

# Seed library

Every packet carries its variety, its harvest year, and its donor.
```

- Each document is one entry, named by its file name without `.md`. A document of a later module replaces the document of the same name of an earlier one.
- `description` says what the instructions are for. It is required, and it is never written for the agent.
- The body is required, and is kept without the spacing around it.

A document that cannot be read, has no frontmatter, has no `description`, has an empty body, or has a body over the limit `max_chars` is a wiring issue, and is left out.
