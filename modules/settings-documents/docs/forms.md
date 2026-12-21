# Forms

## An agent settings document

The library's `lib/forms/settings_document.py` holds the form and its reading.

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
