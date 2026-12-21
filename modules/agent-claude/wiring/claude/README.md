# The wiring for Claude

The wiring of the brand `claude`: what every session of Claude needs from the engine. Its connectors run when a profile that lists `claude` in its `brands` is wired. This document gives the exact start of the brand, the files that the wiring writes into the wired folder, the launch facts, and the names and shapes of the brand's own handoffs.

## Starting with Claude

Create a profile for Claude with one call, from any folder:

```
python3 "<engine>/engine.py" create-profile --folder <process folder>/profiles/<name> --brand claude --name <name>
```

The call creates the profile, wires it for Claude, and writes its launcher, named `claude-<profile name>`. Start it in any folder:

```
claude-<profile name>
```

Arguments after the launcher's name go to Claude's program.

## The launch facts

`launch_facts.py` hands the launch facts:

- **The program** is the constant `PROGRAM`, the command `claude`.
- **The configuration folder's variable** is the constant `CONFIG_FOLDER_VARIABLE`, `CLAUDE_CONFIG_DIR`. A launch sets it to the wired folder, so Claude reads its instruction file, skills, commands, rules, and settings from there.
- **The desktop app** reads the same variable, under the label of the constant `DESKTOP_APP_LABEL`.

## The product words

`product-words.json` lists the words of Claude's product (the form `product_words` of `lib/forms/forms.md`). The audits `brand_words` of the engine and of a module, and the engine's sweep, read it and report each of its words in a neutral part.

## What it writes

Every path is relative to the wired folder.

| File | Written from | By |
|---|---|---|
| `CLAUDE.md` | The always-on text, which Claude reads in every session. An empty text writes no file | `always_on_file.py` |
| `skills/<name>/SKILL.md` | Each procedure without `started_by: architect`, and each piece of content loaded on demand | `procedure_files.py`, `on_demand_files.py` |
| `commands/<name>.md` | Each procedure with `started_by: architect`, which only the architect starts | `procedure_files.py` |
| `rules/<name>.md` | A pointer file for each piece of content loaded on demand that has file patterns, while the pointers are on | `on_demand_files.py` |
| `settings.json` | The merged settings entries of every module's wiring for Claude. No entry writes no file | `settings_file.py` |
| `written-settings.json` | The same merged settings, a copy of the settings the file was last written from, which a module that reports outside changes compares the file with. No entry writes no file | `settings_file.py` |

Each file is written through the engine's writer, and each file but `settings.json` with its measured loads, as the module's `MAINTENANCE.md`, section *Forms that others rely on*, lists them.

### Procedures

The frontmatter of a procedure's file holds, in this order:

- `name`, in a skill only, since Claude names a command by its file.
- `description`.
- `argument-hint`: the procedure's `input`, when it has one.
- `disable-model-invocation: true` in a command, so only the architect starts it.
- The keys of the procedure's `brand_keys` group `claude` (the constant `BRAND_KEYS_GROUP`), in name order, each underscore written as a hyphen, so `allowed_tools` becomes `allowed-tools`. A key of the group replaces a key of the same name above it.

Each value is written in JSON's form, which is also valid frontmatter. A content step of the fill stage writes each `{{PROCEDURE:<name>}}` in a text as `/<name>`, the name by which Claude starts a skill or a command.

### Content loaded on demand

Each piece is a skill with `name`, `description`, `argument-hint` from its `input`, and its keys for Claude, as a procedure's skill has them. A piece is left out, with a wiring issue, when a file pattern holds a tab or a line break, or when an earlier piece has its name; a name outside the library's name form is refused when it is handed.

A pointer file is a rule of Claude: its frontmatter `paths` lists the piece's file patterns, and its body is the pointer line, each `{name}` written as the piece's name. Claude loads the rule whenever it works on a matching file. The line is the last one handed in the form `on_demand_pointers`; with none handed, it is the constant `DEFAULT_POINTER_LINE` of `on_demand_files.py`.

## The settings file

Any module's wiring for Claude adds to the settings file by handing a settings entry under `claude_settings` (the constant `SETTINGS_HANDOFF` of `settings_file.py`):

```json
{"settings": {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "<line>"}]}]}}, "replace": ["permissions.allow"]}
```

- `settings` is an object in Claude's own settings words. It is required.
- `replace` is optional: the dotted paths of lists that this entry sets whole, in place of the list merged so far.

In the last phase, `settings_file.py` merges the entries in the order they were handed (by phase, then by load order) onto an empty object, with the rules of `settings_merge.py`:

- Objects merge key by key, and any later value that is no object or list replaces the earlier one.
- Lists are joined, and an item already present is not added again.
- A list that an entry's `replace` names is set to that entry's own list.

Each of these is a wiring issue, and the merge goes on: a handed value that is no settings entry (it is left out), a `replace` path that names no list of its entry, a hook entry that an entry brings and a later entry removes, and `disableAllHooks` set to true while some entry brings a hook. The wiring then writes `settings.json` and hands the written settings under `claude_settings_written` (the constant `SETTINGS_WRITTEN_HANDOFF`), as `{"path": "settings.json", "settings": <the merged object>}`, for the connectors of the last phase that run after it.

### Scripts run with no permission prompt

`script_allow_rules.py` hands one settings entry with the `permissions.allow` rules of every script that the `module.json` of every loaded module declares under `scripts`. For each script it allows the run line that the engine writes into content (the paths as a shell quotes them, from `run_line` of `lib/runs/runs.py`) and the same line with the paths in double quotes, as an agent often types it (`double_quoted_run_line`), each as `Bash(<line>)` and as `Bash(<line> *)` for any arguments. No other module's wiring allows a script, so a script that a procedure or content names never asks for approval. The same entry allows `Read` on everything under the engine's root, the wired folder, the profile folders, the state folder, the modules' data folder, and each loaded module's folder, and `Edit` (which covers every tool that writes a file) on everything under the modules' data folder only, in the form `Read(//<absolute path>/**)`. A command or a tool use that none of these rules covers still asks, so a procedure states only these.

## Plugins

After the settings file, `plugins.py` installs each plugin that `enabledPlugins` of the written settings sets to true (an identifier `<plugin>@<marketplace>`) and that the wired folder's list of installed plugins (the constant `INSTALLED_FILE`) lacks. It installs only outside a dry run, and while the option `install_plugins` is true.

- When `extraKnownMarketplaces` of the settings declares the plugin's marketplace, the wiring runs `claude plugin marketplace add <source>` once, before the first plugin of that marketplace. The source is the `repo` of a `github` source, the `path` of a `directory` source, the `url` of a `git` or a `url` source, or a source given as text.
- It then runs `claude plugin install <identifier>`, with `CLAUDE_CONFIG_DIR` set to the wired folder and standard input closed.
- All installs of one wiring share one time budget, the option `plugin_install_seconds`. Each run's time limit is what remains of it, and when it is spent, the plugins left are named in one wiring issue.
- A failed run (no `claude` program, a run over its time limit, an exit code other than 0, or a marketplace with no usable source) is a wiring issue that names the plugin, and the next plugin goes on. Claude also tries an install again by itself once the session starts.
- Each plugin that failed or was left for the budget is recorded with the day of the attempt in the file `<module key>/<FAILURES_FILE>` of the wired folder (the constant `FAILURES_FILE` of `plugins.py`), written through the engine's writer, so that the wiring log lists it and unwiring removes it. A plugin recorded with today's date is not tried again that day, and a wiring issue says so. A record is dropped once its plugin is installed or no longer enabled. A wiring that leaves no record writes no file, and the writer removes the file of the run before. A dry run writes the record back as it is.

A value of either option out of its form is a wiring issue, and no plugin is installed.

## Places the agent writes by itself

Claude Code writes some files by itself inside the skills folder of the wired folder, so a change there is no change of the wiring's to report. `claimed_places.py` hands, in the hand phase, one claim in the form `outside_changes_claim` for each pattern of `CLAIMED_PATTERNS`, built with `build_pattern_claim`. The patterns cover the folder where Claude Code keeps the skills it removed, and the folder where it records the skills synced from the account.

## Transcripts

`transcript_reader_handoff.py` hands, in the form `transcript_reader`, the brand `claude` and the path of `transcripts.py`, the reader of Claude's transcripts into the neutral model of the engine's library. A session's transcript is `<wired folder>/projects/<project>/<session id>.jsonl`, and the transcripts of its subagents are in `<session id>/subagents/` beside it, each with a `.meta.json` file. The transcript's format is Claude's own and undocumented, so the reader skips a line that does not parse and counts a missing field as nothing.

## Waking an idle session

`wake_handoff.py` hands, as an offer, `claude_wake` (the constant `WAKE_HANDOFF`):

```json
{"command": "<the line that starts the script wake>", "handler": {"type": "command", "asyncRewake": true}}
```

- `command` starts the module's script `wake` through the engine's entry script, with `--wired` and the wired folder, each part quoted for a shell.
- `handler` holds the fields of a hook handler that runs in the background and wakes the session when its command exits with the constant `WAKE_EXIT_CODE` of `wake.py`.

A module that watches a session builds its hook from it: its watcher's line is `command`, then the watcher file's path, the wired folder's path, and the module key of the watcher's module, each quoted for a shell. It adds `command` (that line) and `timeout` (seconds above its watcher's longest run, since Claude stops such a handler at its timeout) to `handler`, and hands the hook under `claude_settings`:

```json
{"settings": {"hooks": {"<event>": [{"hooks": [{"type": "command", "asyncRewake": true, "command": "<watcher's line>", "timeout": <seconds>}]}]}}}
```

`wake.py` reads the hook's input on standard input and runs the watcher on it. With a message, it prints the message on standard error and exits with `WAKE_EXIT_CODE`, which wakes the session with that message. In every other case it exits 0, so a broken watcher or bad input never disturbs a session.

In a print-mode run (`claude -p`), `wake.py` exits 0 at once and starts no watcher: Claude waits for a handler that runs in the background and wakes the session before it starts the first turn, so a long watcher would stall the run. `is_print_mode_run` recognizes the run by the value `PRINT_MODE_ENTRYPOINT` of the environment variable `ENTRYPOINT_VARIABLE`.

## The brand's own handoffs

| Handoff | Handed by | Read by |
|---|---|---|
| `claude_settings` | Any module's wiring for Claude | `settings_file.py` |
| `claude_settings_written` | `settings_file.py` | `plugins.py`, and any connector for Claude of the last phase that runs after `settings_file.py` |
| `claude_wake` | `wake_handoff.py`, as an offer | Any module's wiring for Claude that wakes a session |
