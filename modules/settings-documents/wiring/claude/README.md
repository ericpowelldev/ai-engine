# The wiring of settings-documents for Claude

For the brand `claude`, the module reads each loaded module's `wiring/claude/settings.json`, written in the words of Claude's own settings file, and hands its `enforce` groups to that file. It then watches the written settings file for changes made outside the wiring. The form of an agent settings document, the merge, and the comparison are the same for every brand, as the module's `docs/` describes them.

## An agent settings document for Claude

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

1. It reads the agent settings document of every loaded module for this brand, in load order, and reports each problem of a document as a wiring issue that names the module and its `wiring/claude/settings.json`.
2. For each valid `enforce` group, it fills each `{{ENV:<name>}}` of the settings and hands one settings entry under `claude_settings`, the brand's handoff of entries of Claude's settings file: `{"settings": <the filled settings>}`, with `"replace": [...]` when the group has one.
3. When the option `model` is set, it hands one more entry, `{"settings": {"model": <the option>}}`, after the groups, so that it wins over a `model` of a document. A model picked in a session with `/model` lasts until the next launch, which writes the settings from the option again and reports the change as one made outside the wiring.
4. It reports the settings changed outside the wiring (below).

The agent's wiring merges these entries with those of every other module's wiring for Claude, in the order handed, and writes `settings.json` and its copy into the wired folder in the last phase.

## The copy of the written settings

The agent module of the brand writes a copy of the settings beside the settings file, `written-settings.json`, and this module compares the file with that copy.

## Settings changed outside the wiring

In the next wiring, while an agent settings document applies, the copy exists, and the previous wiring's log holds the fingerprint of `settings.json`:

- A settings file that was removed, or holds no JSON object, is one wiring issue.
- A settings file whose fingerprint matches the log's is unchanged, and nothing is reported.
- Otherwise each difference between the copy and the file on disk, whose dotted path no `ignore` pattern of any loaded document matches, is a wiring issue that names the setting and the change.

## Claude's features in use

- The settings file `settings.json` of Claude's configuration folder, which the wired folder is.
