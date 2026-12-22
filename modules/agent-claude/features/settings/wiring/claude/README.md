# The settings of Claude

A module adds to Claude's settings through `content/settings/claude.json` (`docs/settings-documents.md` of this module), or its wiring hands a settings entry under `claude_settings`:

```json
{"settings": {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "<line>"}]}]}}, "replace": ["permissions.allow"]}
```

`settings` holds keys of Claude's `settings.json`, and the optional `replace` names lists that the entry sets whole.

## The merge

The last phase merges the entries in the order handed: by phase, then by load order. In that phase, this module hands the settings documents, in load order, and then the option `model` (`docs/settings-documents.md` of this module gives the precedence). Objects merge key by key, lists are joined without repeats, and any other later value wins.

A wiring issue reports a value that is no settings entry, a `replace` path that names no list of its entry, a hook that a later entry removes, and `disableAllHooks` while an entry brings a hook.

The result is written to `settings.json` and, as the copy that the next wiring compares it with, to `written-settings.json`. It is handed on as `claude_settings_written`, for a connector of the last phase that runs later.

## What runs without a prompt

- **Scripts:** each script that a `module.json` names, each Python file in the `scripts/` folder of a skill, and each one in the `scripts/` folder of a feature that is on. A rule holds one script's start line, alone or with arguments, as `{{SCRIPT:<name>}}` writes it or with its paths in double quotes.
- **No rule:** a feature's script that a hook or another setting starts, since Claude Code starts it, and the baseline's scripts, which the words of `engine.py` start.
- **Places:** reading the engine, the wired folder, the profiles, the state folder, the modules' data folder, and the modules, and writing only in the modules' data folder.
