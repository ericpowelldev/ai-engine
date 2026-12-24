# Settings documents

A module states settings of an agent in `content/settings/<brand>.json`, in the words of that brand's own settings:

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

`enforce` and `ignore` are both optional.

## What wins

The wiring merges the settings in this order, and a later value wins over an earlier one:

1. The settings that the wiring of any module hands, those of an architect's own module and of the option `skills.hidden` included.
2. The `enforce` groups of every module's document, in load order, so the document of a module loaded later wins over one loaded earlier.
3. The option `settings.model`.

Objects merge key by key and lists are joined, so a document adds to a list and drops nothing from it. A group drops items only from a list that its `replace` names. An event's command that a group drops is a wiring issue.

## The groups

- **`enforce`:** groups of settings that hold. Each has a `why`, which is never written into the settings, the `settings`, and an optional `replace`: the dotted paths of lists that the group sets whole, in place of joining them with earlier ones.
- **`ignore`:** groups of settings that the agent changes by itself. Each has a `why` and `patterns`: dotted paths, where `*` stands for any text, dots included. Such a setting keeps the change over every module's settings.
- **Envs:** a text of the settings may hold `{{ENV:<name>}}`. A secret env stays as written, with a wiring issue. An env without a value becomes `not on this machine`, with a wiring issue when it is not set, and none when it is empty. An env that no loaded module lists in `envs` is a wiring issue.
- **Problems:** a group or a list that is out of this form is a wiring issue and is left out, and the rest holds. So is a document that cannot be read.

## Settings changed outside the wiring

The wiring's log keeps the settings as the modules gave them. The next wiring compares the file with them: objects key by key, lists as sets, and any other value by its JSON form. Each difference that no `ignore` pattern matches is a wiring issue that names the setting, and the file is written again from the modules' settings. To keep such a change, move it into a settings document. A difference that an `ignore` pattern matches stays in the file, at every wiring, until the setting on disk is again what the modules gave.
