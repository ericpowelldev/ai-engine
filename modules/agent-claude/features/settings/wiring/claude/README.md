# The settings of Claude

A module adds to Claude's settings through `content/settings/claude.json` (`docs/settings-documents.md` of this module), or its wiring hands a settings entry under `claude_settings`:

```json
{"settings": {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "<line>"}]}]}}, "replace": ["permissions.allow"]}
```

`settings` holds keys of Claude's `settings.json`, and the optional `replace` names lists that the entry sets whole.

## The merge

The last phase merges the entries in the order handed: by phase, then by load order. In that phase, this module hands the settings documents, in load order, and then the option `settings.model` (`docs/settings-documents.md` of this module gives the precedence). Objects merge key by key, lists are joined without repeats, and any other later value wins.

A wiring issue reports a value that is no settings entry, a `replace` path that names no list of its entry, a hook that a later entry removes, and `disableAllHooks` while an entry brings a hook.

The result, with the changes made in it that the `ignore` groups keep, is written to `settings.json`. The wiring's log keeps the result without those changes, which the next wiring compares the file with. The written settings are handed on as `claude_settings_written`, for a connector of the last phase that runs later.

## Long shell output

The limit `general.shell_output` of the profile (the engine's `docs/load-order-and-settings.md`, section *Limits*) is written as `bashOutputMaxChars`: a shell command that succeeds with a longer output gets it written to a file, and Claude gets a short preview and the path. The entry is handed in the first phase, so a settings document wins over it.

At 0, nothing is written, and Claude Code's own limit holds. For a value outside of the range that Claude Code takes (`SHELL_OUTPUT_RANGE` of `shell_output.py`), the engine's own value is written, with a wiring issue.

## What runs without a prompt

- **Scripts:** one rule for the start of a run line, up to `--wired` and the wired folder. It covers each script that `engine.py` starts for this wired folder, with any arguments, as `{{SCRIPT:<name>}}` writes its line.
- **Places:** reading the engine, the wired folder, the profiles, the sessions folder, the folder of all module data, and the modules, and writing only in the folder of all module data.
- **Paths on a drive:** a rule of `Read` or `Edit` for a path on a drive, here or in a settings document, is written in the form that Claude matches: `D:/work` as `//d/work` (`permission_paths.py`).
- **Covered places:** a place gets no rule of its own when a rule of the same tool covers its folder or a parent folder: the rule of another of these places, or an allow rule `<tool>(//<path>/**)` of a loaded settings document.
