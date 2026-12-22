# The stock modules

The stock modules are the modules that come with the engine, in `modules/`, and the engine's own profile, in `profiles/stock/`, lists them in their tested order. A stock module is an ordinary module: it is loaded by its path, and it works alone in a load order (`modules.md`). Every profile builds on the engine's own profile, so every profile loads the stock modules that it turns on, with its settings, until the profile states otherwise (`profiles.md`).

This document lists the stock modules as a set. Each module's `README.md`, at `modules/<folder>/README.md`, says what it is and lists its options, and its `docs/` holds one document per concept, from its scripts and procedures to the forms it hands and reads.

## Folder names

A stock module's folder name has two parts: what the module acts on, then what it does there, as in `session-wrap`. The first word is one of `agent`, `content`, `session`, `worker`, `project`, `profile`, `module`, `engine`, `maintenance`, and `settings`.

- `content-type-<name>` is the module of one content-type.
- `agent-<brand>` is the wiring of one brand of agent, and the only folder name with a brand in it (`brands.md`).
- `engine-<name>` acts on the engine itself.
- `maintenance-<name>` maintains what its name says.

## The engine's own profile

`profiles/stock/` holds three files:

- `profile.json` names the profile and gets no launcher.
- `load-order.json` lists every stock module by its path in the form `engine:modules/<folder>`, so the list holds on every machine. The order of the list is the tested order, and the sections below follow it. Three entries state `options` that name an item another module brings, since a module's own defaults name no other module's items: `exempt_procedures` of `content-budgets`, `see_content_type` of `content-type-glossary`, and `tier_content_types` of `worker-controls`. Each module's documents say what its option means.
- `envs.json` sets no env.

A stock module that a later engine version adds is listed in `load-order.json`, so every profile gets it by itself. Turning a stock module off, moving it, and removing it are each one line in a profile's load order (`load-order-and-settings.md`).

## Placeholders in texts

- `content-placeholders` (`modules/content-placeholders/README.md`): placeholders and markers in the texts that modules bring, filled and resolved as two content steps of every wiring.

## Content-types

The forms of content that a module brings, each turned by its module into what the agent reads.

- `content-type-activities` (`modules/content-type-activities/README.md`): activities, each a kind of work with the rules and gotchas that hold while the agent does it, loaded on demand or always on.
- `content-type-checks` (`modules/content-type-checks/README.md`): checks, each a Python script that answers one yes-or-no question about the action at hand at one `when` of a session, such as before or after a shell command (`before_shell`, `after_shell`).
- `content-type-flows` (`modules/content-type-flows/README.md`): flows, each a way of working that the architect selects for a session, turned into procedures, content loaded on demand, parts of the orientation report, and a part of the status line.
- `content-type-glossary` (`modules/content-type-glossary/README.md`): the glossary, the terms of a profile with the meaning each is given.
- `content-type-guides` (`modules/content-type-guides/README.md`): guides, each turned into a procedure or a piece of content loaded on demand, with the background documents a guide folder shares.
- `content-type-instructions` (`modules/content-type-instructions/README.md`): instructions, what every session needs before anything else, as pieces of the always-on text.
- `content-type-amendments` (`modules/content-type-amendments/README.md`): amendments, which change the marked parts of a text that another module brings without copying it. It loads last of the content-types.

## Care of content

- `content-budgets` (`modules/content-budgets/README.md`): limits on the size of each load that an agent receives, with a headroom held in the option `headroom_percent`, reported as wiring issues.
- `content-entry` (`modules/content-entry/README.md`): adding or changing one piece of content in the place where the agent has it in context before the work it governs.
- `content-lookup` (`modules/content-lookup/README.md`): looking up each module that brings the entry of a name in a session, by its folder and its label, with the definition in effect marked, and what each holds.
- `content-on-demand` (`modules/content-on-demand/README.md`): loading content when the work reaches it, with its pointers, a line added to each prompt, the loaded log, and the guard that stops a file write until the content that governs the file is loaded.
- `content-outside-changes` (`modules/content-outside-changes/README.md`): changes made to a wired folder from outside, reported at each wiring so each can be moved into the module it belongs in.
- `content-retro` (`modules/content-retro/README.md`): tracing one problem from the work back to the content that caused it, and proposing the smallest fix, or none.
- `content-scoring` (`modules/content-scoring/README.md`): flags on entries by their scores, reported as wiring issues.
- `settings-documents` (`modules/settings-documents/README.md`): agent settings documents, which live in `wiring/<brand>/settings.json` of any module and are handed to that brand's settings file.

## Workers

- `worker-controls` (`modules/worker-controls/README.md`): the controls of a worker: one worker for each tier and one explorer, each carrying the parts for a worker of the content-types that its tier lists, and the limits on a worker: the guard that stops a worker from starting a worker of its own, a soft token limit, and a turn limit, with a headroom held in the option `headroom_percent`.

## Sessions

- `session-values` (`modules/session-values/README.md`): named values that a session keeps in its own folder, which its scripts and procedures read and write.
- `session-hang-check` (`modules/session-hang-check/README.md`): a watcher that wakes a session when one of its workers or background commands has hung.
- `session-orientation` (`modules/session-orientation/README.md`): the orientation report at the start of a session, and the procedure `orient` that prints it again.
- `session-stack` (`modules/session-stack/README.md`): which modules and settings are in effect for a profile, as the engine resolves it.
- `session-status-line` (`modules/session-status-line/README.md`): the status line, a row of built-in groups followed by the parts that loaded modules hand.
- `session-usage` (`modules/session-usage/README.md`): the usage ledger of a profile, its two reports, and a part of the status line.
- `session-wrap` (`modules/session-wrap/README.md`): the procedure `wrap`, which brings a session's records up to date, the text that names the folder for temporary files, and the cold wrap, a watcher that wakes an idle session that changed files since its last wrap.

## Projects

- `project-atlas` (`modules/project-atlas/README.md`): atlases, project folders whose own profile names a project, with a map of where each type of record is stored (`project-profiles.md`).

## Setting up and understanding the engine

- `profile-creation` (`modules/profile-creation/README.md`): the questions that settle what a new profile is, before the engine creates it.
- `profile-doctor` (`modules/profile-doctor/README.md`): checks that a profile is set up and wired correctly on this machine, and with `--repair` makes the profile ready again where a failing point allows it, then checks again.
- `module-creation` (`modules/module-creation/README.md`): the questions that settle what a new module is, before the engine creates it.
- `engine-study` (`modules/engine-study/README.md`): studying how the engine and its modules work before judging or changing them.
- `engine-update` (`modules/engine-update/README.md`): pulling a later version of the engine into its own folder (`upkeep.md`).

## Maintenance

- `maintenance-module` (`modules/maintenance-module/README.md`): auditing one module, with scripted checks and a judged reading by workers, behind a gate.
- `maintenance-engine` (`modules/maintenance-engine/README.md`): maintaining the engine as a whole, for its owner or the owner of a copy. It is off in the engine's own profile, and a profile turns it on with one line in its load order.

## Brands

A module named `agent-<brand>` is the wiring of one brand of agent. The engine's own profile lists it last, and every profile gets a launcher for its brand unless its load order turns the module off (`brands.md`).

- `agent-claude` (`modules/agent-claude/README.md`): the wiring of the brand that its name gives.
