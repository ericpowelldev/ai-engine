# The guide form

A guide is a markdown document with a frontmatter, then its body. `lib/documents/guide_form.py` reads it for every module whose content holds guides.

| Key | Required | Meaning |
|---|---|---|
| `description` | Yes | What the guide is for and when it fits |
| `input` | No | What the guide is started with, shown as a hint |
| `trigger` | No | How the guide starts: `auto`, `by_name`, or `manual`. `auto` when missing |
| `wiring` | No | The routing lists `agent_roles`, `agent_brands`, and `platforms`, and a group of keys for each brand |
| `metadata` | No | A group of free keys |

A key of `wiring` that is not a routing list is the group of keys for the brand of that name, which only that brand's wiring reads. Its name is lowercase letters and digits joined by single hyphens.

## What a wiring makes of a guide by its trigger

| Trigger | Handed as | Who may start it |
|---|---|---|
| `by_name` | A procedure, with the guide's `input` and its groups of keys per brand | The architect or the agent |
| `manual` | A procedure, with the guide's `input` and its groups of keys per brand | Only the architect |
| `auto` | A piece of content loaded on demand, with the guide's `input` and its groups of keys per brand | The agent loads it when the work reaches it |
