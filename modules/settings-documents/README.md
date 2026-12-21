# settings-documents

Handles the agent settings documents of every loaded module, a `wiring/<brand>/settings.json`: the settings of an agent that must hold, and the settings that the agent changes by itself, which are left unreported. A document is written in one brand's words, and a wiring for a brand hands the settings of every loaded module's document, in load order, to that brand's settings file.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `model` | `null` |

<!-- /generated -->

- `model`: the name of the model that the agent's settings carry, written as the settings document's `model` key only when it is set. A model picked in a session lasts until the next launch, which writes the settings from this option again.

`docs/` holds one document per concept.
