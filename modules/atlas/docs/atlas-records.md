# The records of an atlas

An atlas is a folder with a profile of its own, its entry documents, and the places of its local records. This document gives the form of each: the folder that `create` writes, an entry of the map, the tasks and their cards, the generated task board, the log, and the handoff.

## The folder

`create` writes into the folder that `--folder` names, which is new or an existing empty folder whose parent exists, and makes no other folder. It writes it in this form, each place of a record at the `path` that the map gives its type. The tree below follows the map of `module.json`'s defaults:

```
<atlas>/
  .profile/
    profile.json            the atlas's name, a description that names its project, this module's name,
                            and its configuration, whose options name the project
  .module/                  only with `--module`: a module of its own, from the engine's template
  README.md                 an overview of the project, to fill in, and what goes where
  AGENTS.md                 the short entry document for the agent
  HANDOFF.md                where the work stands now, and what comes next
  blueprints/
  work/                     the tasks, and the plans beside them
    task-board.md           generated: the task board
  knowledge/
    log.md
    notes/                  freeform notes, in no set form
    research/               the project's own research
    references/             material from outside, kept in the atlas
  assets/
```

A local type gets its folder, except `handoff` and `log`, whose `path` is a file that starts from its template. The task board is written into the place of `tasks`. Each is written only when the map keeps its type in the atlas. `README.md` and `AGENTS.md` are filled from the files of `features/atlas/template/`, with the project and, in `README.md`, a table of the places that the map gives. No folder of records gets a README of its own. The project is the one that `--project` gives, and the name is the one that `--name` gives: a label, which is never compared with the name of another atlas or profile.

A folder is an atlas when its `.profile/` has a `profile.json` that, laid over the profile the script runs under, sets this module's option `project` to a text with something in it. Its names and envs resolve as those of any profile do. With `--module`, the atlas's profile also names `.module/` and lists it in a `load_order` after the inherited modules. The atlas script works on the folder that `--atlas` names, else on the working folder, and refuses when that folder is not an atlas.

When writing fails, what `create` wrote is removed, and nothing of the atlas is left.

## An entry of the map

The map is the option `records`: one entry per type of record, by the type's name. It resolves like every option, with the atlas's own profile laid over the launched profile, so an atlas adds or changes entries in the `options` of this module's `configuration` in its `.profile/profile.json`. Objects merge key by key there: an entry that the atlas names keeps each key it does not state, so an entry moved from `local` to `outside` still carries its `path`, which the script then leaves unused.

| Key | Meaning |
|---|---|
| `store` | `local` for a type kept in the atlas, `outside` for one kept elsewhere |
| `path` | Where a local type sits in the atlas, relative to the atlas's folder. It stays inside the atlas |
| `where` | Where an outside type lives, a text with something in it |
| `form` | How an outside type is stored there, a text with something in it |
| `tooling` | Optional, for an outside type: the script that reaches the outside store, written `{"module": <path>, "script": <script name>}`: the folder of a module, its path resolved from the atlas's `.profile/` folder, and a script that the module's `module.json` names |

The script acts on three types by their names: `tasks` (the actions `task`, `status`, and `show`), `log` (the action `log`), and `handoff` (the action `orientation`, which only points to it). Every other type is a place where the agent keeps or finds records by the map, and the script checks only its entry.

When the type of an action is stored outside, the action goes to its tooling: the script is started with the same action and arguments, and the atlas's folder in `--atlas`. Its output is printed, and it exits with `LACKS_EXIT_CODE` of `features/atlas/scripts/atlas.py` when it lacks the action. A tooling that does not finish within `TOOLING_TIMEOUT_SECONDS` of `features/atlas/scripts/atlas.py` counts as failed.

## Tasks, epics, and cards

The tasks folder holds numbered folders, each named `<n> <name>`, where `<n>` is a whole number, then one space, then `<name>` in lowercase kebab case: lowercase letters and digits joined by single hyphens, such as `1 prepare-the-swap-day`. The script refuses any other name, and a card's title and the generated task board show the name as it is. A numbered folder with a `task.md` is a task, and that file is its card. A numbered folder with no card is an epic, which holds tasks and epics in the same form. A new task or epic, and one that moves, gets the number after the highest one in its new parent. A task or an epic is named in the script by its numbers from the top, joined by slashes, such as `2/1`.

A card is filled from `features/atlas/template/task.md`:

```markdown
# <name>

- **Status:** <status>
- **Goal:** <goal>
- **Scope:** <scope>
- **Where it stands:** Not started.
```

The status is read from the line `- **Status:** <status>`, and `status` rewrites that line only. A new task gets the first of the option `statuses`, and the tasks with the first status are the tasks that are next.

## The task board

After each task action, the script writes `task-board.md` of the tasks folder whole: a heading, a line that says the file is generated, the section *Next* with the tasks that are next, and the section *All tasks* with every task and epic, indented by depth, each task with its status. `verify` reports the file when it differs from what the script would write.

## The log

The log is a markdown file that starts from `features/atlas/template/log.md`. Each `log` appends one entry, never changing the ones before:

```markdown
- <YYYY-MM-DD HH:MM> <text>
  <a further line of the text>
```

## The handoff

The handoff is a markdown file that starts from `features/atlas/template/HANDOFF.md`. It says only what holds now, in the four sections of that file. The skill `wrap` rewrites it whole, by the amendment `content/amendments/wrap.md`, which says what goes in each section. While the file exists, `orientation` prints a line that says to read it.

## What `verify` checks

- `README.md` and `AGENTS.md` are in the atlas's folder.
- Each entry of the map: a local type has a `path` inside the atlas, an outside type has `where` and `form`, and every `store` is `local` or `outside`.
- A table in `README.md` names the `path` of each local type, with or without a slash at its end.
- Each named tooling can start.
- The tasks folder exists, every folder in it is numbered with a name in lowercase kebab case, no number repeats within a parent, each card has a status that the option `statuses` lists, and the task board is current.
- The log file and the handoff file exist.

Then it hands `verify` to each distinct tooling of the outside types.
