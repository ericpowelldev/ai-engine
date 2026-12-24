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

## Hidden skills

Each name of the option `skills.hidden` is written as `user-invocable-only` under `skillOverrides` in the settings: Claude does not see the skill, and the architect can still type `/<name>`. Claude Code takes no such entry for a skill of a plugin.

The script `agent-skills` (`agent_skills.py`) reads the newest list of skills that a session of the profile got: of the present session, else of the latest one with a list, from the transcripts in the wired folder. From it, the script leaves out:

- the skills and command files of the wired folder, of the home folder's `.claude/`, and of the `.claude/` of the session's working folder and each folder above it, up to the repository's root,
- the skills of each plugin that the wired folder's `plugins/installed_plugins.json` names, or that Claude Code brings from the account into `plugins/synced/`.

What is left comes with Claude Code or with the account, such as `anthropic-skills:pdf`. A skill of another source, such as an MCP server, is left too. `COSTLIER_HIDDEN_SKILLS` names each skill that costs more tokens when it is hidden, which the script keeps out of the list it prints.

## Claimed places

Claude Code writes `skills/.trash/` and `skills/synced/` by itself, so both are claimed against outside changes.
