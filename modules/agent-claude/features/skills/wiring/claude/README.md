# Skills for Claude

Each skill is written to `skills/<name>/SKILL.md`, with `name`, `description`, and `argument-hint` from its `input`.

| `triggered_by` | In the frontmatter | `{{SKILL:<name>}}` becomes |
|---|---|---|
| `any` | Nothing more | `/<name>` |
| `architect` | `disable-model-invocation: true` | `/<name>` |
| `agent` | `user-invocable: false` | `the skill <name>` |
| `skills` | `user-invocable: false`, and the description starts with "Only another skill opens this one." | `the skill <name>` |

A skill's own keys for Claude (its `brand_keys` group `claude`) come last and win over the ones above. Each underscore of a key becomes a hyphen, so `allowed_tools` is `allowed-tools`.

A skill with file patterns that the agent may load by itself (`any` or `agent`) also gets `rules/<name>.md`, whose line Claude reads when it works on a matching file. The line and whether the files are written come from the form `on_demand_pointers`. With none handed, no such file is written.

Claude Code writes `skills/.trash/` and `skills/synced/` by itself, so both are claimed against outside changes.
