# worker-tiers: the wiring for Claude

For Claude, each worker is a Claude Code subagent: a definition file in the folder `agents/` of the wired folder, which Claude Code reads as its configuration folder. This folder sets the model and the reasoning effort of each tier for Claude, and writes those files in the write phase.

## The model and effort of each tier

`tier_models.py` holds the defaults of each tier in `DEFAULT_TIER_MODELS`: a `model`, given as a Claude Code model alias, and an `effort`. The group `claude` of the option `brand_tiers` is laid over them tier by tier, so a profile sets, for example, `brand_tiers.claude.lg.model` and keeps the rest of the defaults.

- `model` is a text with something in it, written as it stands into the subagent's `model` field, so it takes what Claude Code takes there.
- `effort` is one of `EFFORTS` of `tier_models.py`. An empty effort leaves the field out, so the worker runs at Claude Code's own default.
- A tier whose entry cannot be used gets no worker, with a wiring issue. A key of the group that names no tier is a wiring issue and is ignored, and a group that is no object is a wiring issue and every tier keeps its default.

## The files it writes

`worker_definitions.py` writes, under `agents/` of the wired folder:

| File | Subagent name | Tools it may not use |
|---|---|---|
| `worker-<tier>.md`, one per tier that has a model | `worker-<tier>` | `WORKER_DISALLOWED_TOOLS`: the tool that starts a subagent |
| `explore.md`, when the smallest tier has a model | `Explore` | `EXPLORER_DISALLOWED_TOOLS`: the tool that starts a subagent, and the tools that write files |

Each file has the frontmatter `name`, `description`, `model`, `effort` (left out when empty), and `disallowedTools`, then the body: a short lead (`WORKER_LEAD` or `EXPLORER_LEAD`), then the text of each part for a worker that the tier carries, in the order handed. The description states the tier's purpose, from the module's shared wiring, so that the main agent picks a worker by it. The explorer carries the parts of the smallest tier and takes its model and effort.

The explorer takes the name `Explore`, so it replaces the explorer subagent that Claude Code has built in, and a session's searches run with the parts and the model of this module's smallest tier.

## Claude Code features used

- Subagents defined as Markdown files with YAML frontmatter in the folder `agents/` of the configuration folder.
- The frontmatter fields `name`, `description`, `model`, `effort`, and `disallowedTools`.
- The built-in subagent `Explore`, which a definition of the same name replaces.
- The tool `Agent`, which starts a subagent, left out of every worker so that no worker starts a worker.
