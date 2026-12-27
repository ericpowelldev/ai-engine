# Changelog

## 2.5.0 (2026-12-27)

An atlas has a handoff, so that a new session can go on where the last one stopped:

- **Handoff:** the type of record `handoff` is the file `HANDOFF.md` at the root of an atlas, which `create` writes and `verify` checks. In an atlas, the skill `wrap` rewrites it, and creates it with its row in the atlas's `README.md` when it is missing. Until then, `verify` reports both as missing.
- **Orientation:** the part `atlas` of the orientation report says to read the handoff.
- **Log:** the log of an atlas is for decisions and findings, and where a session stopped goes in the handoff.

Changes of form:

- added options.atlas.records.handoff.path: str
- added options.atlas.records.handoff.store: str

## 2.4.0 (2026-12-26)

A session loses less when it ends, when it is compacted, and when it sits idle:

- **Wrap:** the skill `wrap` reports the state of each repo that the session touched, and ends with one offer: what to clean up, and what to commit and push. It removes nothing before the architect answers, and leaves alone what another session changed within the option `wrap.in_use_hours`. The option `wrap.leftover_patterns` names more leftovers in the system's temporary folder. Its part `Collect` can be amended.
- **Lessons:** with `engine-authoring`, the wrap offers a retro for each lesson of the session.
- **Notes:** what a wrap or an idle wrap noted shows at the start of the next session in the same folder, until `notes close`.
- **Compaction:** the feature `compaction` asks the summary to keep the open decisions and where the work stands.
- **Hang check:** a background task is judged by its output and named with its command, and a silent one is named once.
- **Idle wrap:** it no longer wakes a session after the machine slept.
- **Usage:** the orientation report says when the last run of the usage collector failed.
- **Principles:** content arrives in time, and content states only departures, each with an audit item.

The next launch of a profile wires it, which brings the instructions for a compaction and the new parts of the report.

Changes of form:

- added features.session.compaction: bool
- added options.session.wrap.in_use_hours: int
- added options.session.wrap.leftover_patterns: list

## 2.3.2 (2026-12-26)

The engine runs on Windows as it does on macOS:

- **Text:** the standard streams of every script, and of each Python it starts, are UTF-8 on every system.
- **Status line:** a group's command runs through Git's bash on Windows, so every group shows. On every system, the folder shows its git branch, with a mark while it has uncommitted changes.
- **Paths:** file patterns, the write guard, and checks match a path with backslashes, a drive, and any letter case. `{{FILE:...}}` gives a path with forward slashes.
- **Permissions:** a `Read` or `Edit` rule for a path on a drive is written in the form that the agent matches, also one of a settings document.
- **Open files:** a write, a move, a removal, and a lock wait a moment for a file that another process has open, so no session value is lost when several scripts of an event run at once.
- **Time limits:** a run over its limit is stopped with every process that it started. Outside of Windows, a run that may ask on the terminal is stopped alone.
- **Launchers:** the batch file starts the Python that wired the profile, and an agent whose batch file does nothing but pass its arguments to a program beside it gets them unchanged.
- **Links:** a junction counts as a link, so the cleanup of the sessions, the list of session folders, and the scan of a wrap never follow one.

A module no longer asks which system it runs on: the audit `system_checks` finds each place that does.

Text files keep Unix line ends in every clone. The next launch of a profile wires it, which rewrites its settings.

Changes of form:

- none

## 2.3.1 (2026-12-26)

On Windows, the shell launcher starts the Python that wired the profile by its path, so the agent has its terminal also where `python3` is an app execution alias. Wire each profile once more to rewrite its launchers.

Changes of form:

- none

## 2.3.0 (2026-12-24)

What an atlas knows sits in one folder, `knowledge/`: `log.md`, the freeform notes in `notes/`, the project's own research in `research/`, and material from outside in the new type of record `references`, in `references/`. The type of record `blueprint` is `blueprints`, in `blueprints/`.

The `README.md` that `create` writes has a table of what goes where, by the map. `verify` reports a local type whose place no table there names.

The standard that a README stays at its own level, and the audit `readme_levels`, cover only the README files of the engine itself: none outside of it, and none inside an example.

The card of a task is `task.md` in its folder, and the generated list of the tasks is the task board, `task-board.md` of the tasks folder.

An atlas has no reminders for the agent: `create` writes no file for them, and the `AGENTS.md` it writes names none.

In an atlas made with an earlier version, move the folders to these places and delete the file of reminders, or name the old places under `records` in its `.profile/profile.json`. An entry `blueprint` there becomes `blueprints`. Rename each card to `task.md`, and the `README.md` of the tasks folder to `task-board.md`: the next task action writes it again. Add a table to the atlas's `README.md` that names the place of each local type.

Changes of form:

- removed options.atlas.records.blueprint.path
- removed options.atlas.records.blueprint.store
- added options.atlas.records.blueprints.path: str
- added options.atlas.records.blueprints.store: str
- added options.atlas.records.references.path: str
- added options.atlas.records.references.store: str

## 2.2.1 (2026-12-24)

The skill `orient` is a quick study of the project: the orientation report, the entry documents, the current work, and at most 3 more documents, closed with a short summary. Only the architect starts it, by its name, and it goes on when the report cannot be printed.

The part `entry documents` of the orientation report asks the agent to read each document that is not already in view before the first work that depends on the place.

Changes of form:

- none

## 2.2.0 (2026-12-24)

A project can carry its own engine, profile, and launchers. The word `create-launchers` writes `launch_<brand>_cli`, and `launch_<brand>_desktop` for a brand with a desktop app, into a project folder, each as `.command` and `.cmd`, with paths relative to their own folder. Run it from an engine that sits inside the project. It adds `**/.local/` to the project's `.gitignore`.

Each of these launchers first calls the new word `sync-engine`, which brings the engine's submodule to the version that the project records. It leaves a version that the project never recorded, with a line that says how to record or drop it, and never stops the launch.

`launch --wired-only` starts nothing when the profile is missing or cannot be wired for the brand. `launch --desktop` wires the profile and starts the brand's desktop app on the wired folder, on macOS and Windows. The launch facts can name the app in `desktop.mac_app` and `desktop.windows_program`.

Changes of form:

- none

## 2.1.0 (2026-12-24)

A machine file names one default profile, `default_profile`, in place of `cloud_profile` and `desktop_app_profile`. An agent uses it when it starts with no launcher, as its desktop app does. The option `--default-profile` of `setup` takes the place of `--desktop-app-profile`. In each machine file, put `default_profile` in place of the two fields: `setup` reports them as unknown and ignores them.

An agent's own command, typed in a terminal, starts the launcher of the default profile, so that the profile is wired first. `setup` writes what does it, a function for zsh and bash and an alias for PowerShell, and `unwire --all` takes it back. A launcher whose profile is missing starts the program with no profile, after a line that says so.

A machine file can name the profiles that the machine uses, in `profiles_used`. `setup` leaves every other profile alone.

`setup` states in the machine file what the machine runs on: `system_os`, `system_os_version`, and `system_processor`.

The script `engine-word` accepts the word `setup`. `create-module` writes no `engine_version` for a module inside the engine, and no module inside the engine states one.

Changes of form:

- none

## 2.0.0 (2026-12-24)

The default flow, named `default`, is working in no special flow. `select default` chooses it, `select` refuses a name that is no flow, the skill `flow-default` leaves a flow, and no flow folder may have the name. The option that names the flow a session starts in is `starting_flow`, so a profile that sets `default_flow` renames that option. The status line shows the flow's name capitalized, with the label `(Flow)`, by `current --status-line`, which takes the place of `current --name`, the usage ledger records the flow in effect, so a session that selected none counts under its starting flow, and the usage report counts every line with no flow under the default flow. A flow is made to be shared, so its texts name no content of an architect's own.

The skill `entry` adds as little as possible: it cuts or changes content before it adds any. The study around a place, which `entry`, `retro`, and `study` share, also reads what the documents say about the content-type and, for a place inside the engine's root, the engine's own standards.

The default of the limit `workers.definition` is higher, so a worker can carry more of the architect's content.

Changes of form:

- added features.baseline.machines: bool
- added features.baseline.setup: bool
- added options.flows.starting_flow: str
- removed options.flows.default_flow

## 1.0.0 (2026-12-21)

The engine turns an architect's content into the files that an agent reads, and launches the agent on them. This version holds:

- The baseline, which reads a profile, orders its modules by the profile's load order, collects what each module brings, amends the texts and fills their placeholders, wires the result for one brand of agent into a wired folder, reports the changes made to that folder from outside, and launches the agent.
- The library: the functions that the baseline and the modules share, and the forms that modules hand each other.
- The stock modules, each with features that a profile switches: `engine-content` (skills, activities, the glossary, instructions, budgets with soft caps and a hard cap, lookup, and loading on demand), `engine-checks`, `engine-flows`, `engine-request-reminders`, `engine-session` (values, the orientation report, the wrap, the idle wrap, and the cleanup of unused session folders), `engine-statusline`, `engine-usage`, `engine-workers` (tiers, limits, and the hang check), `engine-atlas`, `engine-authoring` (entry and retro, the study, the doctor, creating profiles and modules, and the update), `engine-maintenance` (the audits of a module and of the engine), and the brand module `engine-agent-claude`.
- The engine's own profile, which lists every stock module in alphabetical order and on which every profile builds.
- The word `setup`, which sets up a process folder on a machine, for a person or an agent: it makes a first profile, fills in the values from the machine files of the folder, wires each profile and writes its launchers, and puts the launchers on the path, which `unwire --all` takes back.
- The templates of a new process folder, profile, and module, and the creating that copies them, fills them in, and wires a new profile.
- The examples: a filled-in process folder, a project with its own profile, and an atlas.

Changes of form:

- none
