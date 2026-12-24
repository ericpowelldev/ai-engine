# The worker tiers for Claude

For Claude, a worker is a Claude Code subagent. Each worker is a definition file in the folder `agents/` of the wired folder, which Claude Code reads as its configuration folder. This folder sets the model and the reasoning effort of each tier for Claude, and writes those files in the last phase.

## The model and effort of each tier

`tier_models.py` holds the defaults of each tier in `DEFAULT_TIER_MODELS`: a `model`, given as a Claude Code model alias, and an `effort`. The group `claude` of the option `tiers.brand_tiers` is laid over them tier by tier, so a profile sets, for example, `tiers.brand_tiers.claude.lg.model` and keeps the rest of the defaults.

- `model` is a text with something in it, written as it stands into the subagent's `model` field, so it takes what Claude Code takes there.
- `effort` is one of `EFFORTS` of `tier_models.py`. An empty effort leaves the field out, so the worker runs at Claude Code's own default.
- A tier whose entry cannot be used gets no worker, with a wiring issue. A group that is no object keyed by tiers is a wiring issue and every tier keeps its default.

## The files it writes

`worker_definitions.py` writes, under `agents/` of the wired folder:

| File | Subagent name | Tools it may not use |
|---|---|---|
| `worker-<tier>.md`, one per tier that has a model and a usable entry of the option `tiers.tier_content_types` | `worker-<tier>` | `LAUNCH_TOOL` of `features/limits/wiring/claude/limit_hooks.py`, which starts a subagent, while the feature `limits` and its option `limits.guard` are on, and `FINDINGS_TOOL`, which reports the findings of a code review |
| `explore.md`, when the smallest tier has a model and a usable entry of the option `tiers.tier_content_types` | `Explore` | The same, and `EXPLORER_DISALLOWED_TOOLS`: the tools that write files |

Each file has the frontmatter `name`, `description`, `model`, `effort` (left out when empty), `omitClaudeMd`, and `disallowedTools`, then the body: its lead (the feature's shared `worker_leads.py`), then the text of each part for a worker that the tier carries, in the order handed. The description of a tier's worker states its tier and the tier's purpose, from the feature's shared wiring, and that of the explorer names its tier, so that the main agent picks a worker by it. The explorer carries the parts of the smallest tier and takes its model and effort.

`omitClaudeMd` is true in each file, so a worker starts without the `CLAUDE.md` of the wired folder, which is the main agent's always-on text, and without those of a project. The brief names each instruction file of a project that the worker needs.

A worker has the body of its definition in its context from its first call to its last, so each file states that body, without the frontmatter, as one load of always-on text. A budget of loads judges each definition by itself, apart from the main agent's always-on text.

The explorer takes the name `Explore`, so it replaces the explorer subagent that Claude Code has built in, and a session's searches run with the parts and the model of the smallest tier.

## Claude Code features used

- Subagents defined as Markdown files with YAML frontmatter in the folder `agents/` of the configuration folder, with the frontmatter fields `name`, `description`, `model`, `effort`, `omitClaudeMd`, and `disallowedTools`.
- The built-in subagent `Explore`, which a definition of the same name replaces.
