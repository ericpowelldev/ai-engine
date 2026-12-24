# An item that is a folder

```
content/<content-type>/<item>/
├── README.md     its frontmatter and its text
├── <other>.md    background documents, with no frontmatter
└── scripts/      the scripts that only this item uses
```

- The item's name is its folder's. No item and no background document has `--` in its name.
- An item that belongs to a feature of its module states `feature: <name>` in its frontmatter.
- A script that several items use sits in `features/<topic>/scripts/`.
- In its text, a placeholder stands for what the wiring fills in:

```
{{SKILL:<name>}}                       names a skill
{{SCRIPT:<file name without .py>}}     starts a script of the item's scripts/, or one that scripts of module.json names
{{FILE:<path>}}                        gives the path of a file of the item or of its module
{{ENV:<name>}}                         gives the value of an env, which the module lists under envs of its module.json
```

- The frontmatter of a **skill** has `description`, when the skill is used, and as needed:
  - `triggered_by`: `any` (the default), `agent`, `architect`, or `skills` (only another skill that opens it)
  - `input`: what the skill is started with
  - `filetypes`: file patterns that its work is recognized by
  - `wiring`: the lists that route it
- The frontmatter of a **check** has:
  - `when`: `session_start`, `prompt`, `before_write`, `after_write`, `before_shell`, `after_shell`, or `session_end`
  - `on_finding`, one of:
    - `warns`, for what is cheap to fix afterwards
    - `pauses` (`before_write`, `before_shell`), for what is worth catching before it happens while the agent may still be right: the action is stopped once, and the same one then passes
    - `corrects` (`after_write`), for a mistake with one right form: the script corrects the written file
    - `blocks`, for real harm
  - as needed:
    - `needs`: facts that the script reads as one JSON object on its standard input, each null when unknown: `new_text` and `old_text` (`before_write`), and `prompt`, the architect's latest message (not at `session_start` or `session_end`)
    - `rule`: the name of the rule it enforces
    - `filetypes` (with a write only), `enabled: false`, and `wiring`
- A check's script is `scripts/check.py`, which exits 0 when the action passes, and 2 with a message on a finding.
- That message is one or two short sentences that end with a recommendation, with any list after them, within the limit `checks.message`.
