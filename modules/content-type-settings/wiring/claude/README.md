# The wiring of content-type-settings for Claude

For the brand `claude`, the module reads each loaded module's `wiring/claude/settings.json`, written in the words of Claude's own settings file, and hands its `enforce` groups to that file. It then watches the written settings file for changes made outside the wiring. The form of a settings document, the merge, and the comparison are the same for every brand, as the module's `README.md` describes them.

## A settings document for Claude

The settings of an `enforce` group are keys of Claude's `settings.json`, such as `permissions`, `hooks`, `env`, or `enabledPlugins`:

```json
{
  "enforce": [
    {"why": "Reading a packet list never asks first.", "settings": {"permissions": {"allow": ["Read(packets/**)"]}}},
    {"why": "Only the library's own sites.", "settings": {"permissions": {"deny": ["WebFetch"]}}, "replace": ["permissions.deny"]}
  ],
  "ignore": [
    {"why": "Claude writes the model it last used.", "patterns": ["model"]}
  ]
}
```

## The hand connector

`hand_settings_documents` of `settings_documents.py` runs in the hand phase:

1. It reads the settings document of every loaded module for this brand, in load order, and reports each problem of a document as a wiring issue that names the module and its `wiring/claude/settings.json`.
2. For each valid `enforce` group, it fills each `{{ENV:<name>}}` of the settings and hands one settings entry under `claude_settings`, the brand's handoff of entries of Claude's settings file: `{"settings": <the filled settings>}`, with `"replace": [...]` when the group has one.
3. It reports the settings changed outside the wiring (below).

The agent's wiring merges these entries with those of every other module's wiring for Claude, in the order handed, and writes `settings.json` into the wired folder in the last phase.

## The copy of the written settings

The settings file is written after this module's last connector runs, so the module keeps its own copy of what the file is written from. The last connector `write_settings_copy` reads every value handed under `claude_settings` that is a settings entry (an object under `settings`, no key but `settings` and `replace`, and a `replace` of texts with something in them), merges them by the module's own merge, and writes the result into the wired folder at `<entry name>/written-settings.json` (the constant `SETTINGS_COPY_FILE`). It writes the copy only while at least one loaded module has a settings document for Claude and at least one entry is handed.

## Settings changed outside the wiring

In the next wiring, while a settings document applies, the copy exists, and the previous wiring's log holds the fingerprint of `settings.json`:

- The module hands a claim of `settings.json` in the form `outside_changes_claim`, so no other report of outside changes covers the file.
- A settings file that was removed, or holds no JSON object, is one wiring issue.
- A settings file whose fingerprint matches the log's is unchanged, and nothing is reported.
- Otherwise each difference between the copy and the file on disk, whose dotted path no `ignore` pattern of any loaded document matches, is a wiring issue that names the setting and the change.

The settings file is then written again from the entries, so a change that Claude or a person made outside the wiring stays only in the issue.

## Claude's features in use

- The settings file `settings.json` of Claude's configuration folder, which the wired folder is.
