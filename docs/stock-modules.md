# The stock modules

The stock modules come with the engine, in `modules/`. Each is an ordinary module (`modules.md`), and it works alone in a load order. Every profile builds on the engine's own profile, which names them and lists them in its load order, so every profile loads them with their default settings until it states otherwise.

This document gives what helps to choose and combine them: what each is for, and what is lost when it is off. The `README.md` of a module, such as `modules/content/README.md`, lists its features and its options. `load-order-and-settings.md` says how a profile turns off a module or one of its features.

## The engine's own profile

`profiles/stock/profile.json` names every stock module by its path, `engine:modules/<folder>`, and the baseline, and its `load_order` lists the stock modules in alphabetical order, as the table below does. Their order among themselves decides only the order in which what they add shows, such as their parts of the orientation report and their amendments of one skill. Your own modules go after them, so that yours win where two bring the same thing. Each name is `engine-` and the folder's name, which sets it apart from the names that an architect gives. The baseline comes before all of them. A stock module that a later engine version adds is listed there, so every profile whose load order has `"..."`, or that states none, gets it by itself. Its section `limits` states every limit on content (`load-order-and-settings.md`, *Limits*). The profile sets no env and gets no launcher.

## The modules

| Module | What it is for | Lost when it is off |
|---|---|---|
| `engine-agent-claude` | The wiring of the brand that its name gives (`brands.md`) | The profile gets no launcher for the brand, and is not wired for it by `register` or `create-profile` |
| `engine-atlas` | Atlases (`project-profiles.md`): their script, their skills, their status in the orientation report, and amendments of `wrap` and `idle-wrap`, so that records go where the map says | A session in an atlas knows nothing of its map, and no atlas can be created |
| `engine-authoring` | What an architect uses to write and care for profiles, modules, and content: the skills `entry`, `retro`, `study`, `doctor`, `create-profile`, and `create-module`, the script `pull` (`upkeep.md`), and an amendment of `wrap` that offers a retro for each lesson | All of this is done by hand, with the calls of `engine.py` and the documents here. The script of the doctor and `pull` still start by their module path |
| `engine-checks` | It handles the content-type `checks`: scripts that each answer one yes-or-no question about the action at hand, at one time of a session, and on a finding warn the agent, stop the action once or each time, or correct the written file | Every module's checks |
| `engine-content` | What an agent reads. It handles the content-types `activities`, `glossary`, `skills`, and `instructions`, reports the loads over a soft cap or the hard cap, looks up the definition of a name, and loads skills when the work reaches them, with a guard before a file write | Every module's skills, activities, terms, and instructions, so also `orient`, `wrap`, and `doctor`. Only the skills that another module hands itself remain: those of flows, and those of a content-type declared `on_demand` |
| `engine-flows` | It handles the content-type `flows`: ways of working, one of which the architect selects for a session, by an option or in the session | Every flow and its skills |
| `engine-maintenance` | The skill `audit-module` and two checks, and, in a feature that is off by default, the tools for whoever maintains the engine or a copy of it | No audit can be run from a session, and the two checks are gone |
| `engine-request-reminders` | It handles the content-type `request-reminders`: a few short lines that the agent gets again after each request of the architect, before it reasons | Every module's request reminders |
| `engine-session` | The life of one session: its named values, the orientation report at its start, what the summary of its compaction keeps, the skill `wrap`, the idle wrap, the notes that reach the next session in the same folder, and the cleanup of long unused session folders | The orientation report, so what others hand for it is not shown: the glossary, the predicted activities, the flows, an atlas's status, a failure of the usage collector, and the changes from outside. No values are kept, so a flow selected in a session is not kept. A compaction's summary is asked to keep nothing, so an open decision can be lost. The session folders that other modules make are never removed |
| `engine-statusline` | The status line, with the parts that loaded modules hand, and the group of the context and the rate limits in use | The engine's status line, with the flow of a session in it |
| `engine-usage` | The ledger of the token use of each session and worker, two reports on it, and a line in the orientation report while the ledger could not be filled. It only monitors | Nothing is recorded, and use from that time cannot be reported later |
| `engine-workers` | One worker for each tier and one explorer, each with rules, terms, and instructions, the guidance on which tier fits a task and on how a brief is written, the check of a brief, the limits of a worker, and a watcher for a worker or a background task that has hung | A session has only the workers that the agent itself brings, without rules, terms, instructions, tiers, or limits from the engine |

## What depends on what

No module needs another to load. This table names what does nothing, or only a part, without another. A row whose need is a feature is lost with that feature alone.

| What | Needs | Without it |
|---|---|---|
| Every skill in a `content/skills/`, of `engine-session`, `engine-atlas`, `engine-authoring`, `engine-maintenance`, and the architect's modules | `engine-content`, feature `skills` | The skill is not wired |
| The checks `fast-audits` and `names-in-step`, and the architect's checks | `engine-checks`, and for these two its option `each`, which turns them on | They never run |
| The parts of the orientation report, from the baseline, `engine-content`, `engine-flows`, `engine-session`, `engine-atlas`, and `engine-usage` | `engine-session`, feature `orientation` | They are not shown |
| The part `flow` of the status line | `engine-statusline`, feature `line` | It is not shown |
| Selecting a flow in a session | `engine-session`, feature `values` | A command has no session's identifier, so the flow is not kept |
| Rules, terms, and instructions for a worker | `engine-content`, features `activities`, `glossary`, and `instructions`, and `engine-workers`, feature `tiers` | The workers carry none |
| The place for temporary files, for a worker | `engine-session`, feature `wrap`, and `engine-workers`, feature `tiers` | The workers are not told it |
| The amendments of `wrap` and `idle-wrap` by `engine-flows` and `engine-atlas`, and of `wrap` by `engine-authoring` | `engine-session`, features `wrap` and `idle_wrap` | They change nothing |
| The amendment of `entry` by `engine-content`, which measures a draft with the skill `measure-loads` | `engine-authoring`, feature `entry` | It changes nothing |
| The file pointers of a brand's wiring | `engine-content`, feature `on_demand` | No pointer is written, so nothing names the skill when its files are opened |
| The turn limit and the soft token limit | A transcript reader | Only the guard against a worker's own workers and the check of a brief are wired |
| The usage ledger | A transcript reader | Nothing is recorded |
| The fact `prompt` of a check | A transcript reader, but for a check at `prompt` | The fact is not known, and the check runs without it |
| The idle wrap and the hang check | A transcript reader and a wake adapter | They are not wired |
| Whatever runs at an event of the agent, and the settings documents | The brand's module, feature `settings` | It never reaches the agent |

A transcript reader and a wake adapter come from the brand's module, in `engine-agent-claude` from its features `transcripts` and `waking`.
