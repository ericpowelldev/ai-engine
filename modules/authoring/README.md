# engine-authoring

What an architect uses to write and care for profiles, modules, and content.

## Features

| Feature | What it brings |
|---|---|
| `entry` | The skills `entry`, which adds or changes one piece of content, and `retro`, which traces a problem to its cause in the content, and an amendment of `wrap` that offers a retro for each lesson of the session |
| `study` | The skill `study`, which reads how the engine and its modules work before they are judged or changed |
| `doctor` | The skill `doctor`, which checks a profile on this machine and mends what it can |
| `creation` | The skills `create-module` and `create-profile` |
| `update` | The script `pull`, which moves the engine to its newest stable version |
| `engine_words` | The script `engine-word`, which runs the engine's words for a skill. The skills `entry`, `create-module`, and `create-profile` need it |
| `mentions` | The script `find-mentions`, which prints each mention of a name. The skills `study`, `entry`, and `retro` need it |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `features.entry` | `true` |
| `features.study` | `true` |
| `features.doctor` | `true` |
| `features.creation` | `true` |
| `features.update` | `true` |
| `features.engine_words` | `true` |
| `features.mentions` | `true` |

<!-- /generated -->

The module's limits are in the group `script_output` of the profile's section `limits` (the engine's `docs/load-order-and-settings.md`, section *Limits*), for what `find-mentions` prints.

`docs/` holds one document per concept.
