# content-type-settings

Settings documents: the settings of an agent that must hold, and the settings that the agent changes by itself and that are left unreported. A settings document is written in one brand's words, so it is no content-type: it lives in the wiring folder of that brand, `wiring/<brand>/settings.json`, of any module. A wiring for a brand reads the document of every loaded module in load order and hands its settings to that brand's settings file.

- `module.json` declares the module. It has no options, no content-type, and no script.
- `wiring/shared/` holds the reading of a settings document, the filling of env placeholders, the merge of settings, and the comparison of two settings objects.
- `wiring/<brand>/`, one folder per supported brand, reads that brand's settings documents, hands their settings to that brand's settings file, and reports the settings changed outside the wiring. Its `README.md` documents that wiring for the brand.
- `docs/` explains how settings are merged and how settings changed outside the wiring are reported, one document per topic.
- `audit/` holds the questions that an audit asks of every module with settings documents.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

This module has no options.

## Forms handed and read

### A settings document

```json
{
  "enforce": [
    {"why": "Reading a packet list never asks first.", "settings": {"tools": {"allow": ["read packets"]}}},
    {"why": "Only the library's own tools.", "settings": {"tools": {"deny": ["fetch pages"]}}, "replace": ["tools.deny"]}
  ],
  "ignore": [
    {"why": "The agent writes this itself.", "patterns": ["surveyState"]}
  ]
}
```

`enforce` is a list of groups, each with:

- `why`: the reason for the group. Required. It is never written into the settings file.
- `settings`: an object in the agent's own format of settings. Required.
- `replace`: a list of dotted paths, such as `tools.deny`, of lists that this group sets whole in place of joining them with earlier settings.

`ignore` is a list of groups, each with:

- `why`: the reason for the group. Required.
- `patterns`: a list of at least one dotted path of a setting that the agent writes by itself, where `*` stands for any text, dots included.

Both lists are optional. A text of the settings may hold `{{ENV:<name>}}`, which is filled with the value of that env of the session. An env that is not set, and a secret env, whose value never goes into a settings file, leave the placeholder as written, with a wiring issue.

A document that cannot be read or holds no object is one wiring issue, and nothing of it is used. A group with a problem (a missing `why`, `settings` that is no object, a `replace` that is no list of dotted paths, `patterns` that is no list of at least one text) and an `enforce` or `ignore` that is no list are each a wiring issue, and only that group or list is left out.
