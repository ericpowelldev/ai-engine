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
- The frontmatter of a **check** has `when` (`session_start`, `prompt`, `before_write`, `after_write`, `before_shell`, `after_shell`, or `session_end`) and `on_finding` (`blocks` or `warns`), and as needed `rule` (the name of the rule it enforces), `filetypes` (with a write only), `enabled: false`, and `wiring`. Its script is `scripts/check.py`, which exits 0 when the action passes, and 2 with a message on a finding.
