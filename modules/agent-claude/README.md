# engine-agent-claude

The wiring of the brand of agent that this module is named for: the files that a session of that agent reads, its merged settings, and what the engine needs to launch it. It does nothing until a profile is wired for that brand.

## Features

Each feature with something of the brand to know has a `README.md` in its `wiring/<brand>/`.

| Feature | What it does |
|---|---|
| `launching` | Hands the facts that the agent is launched with, and lists the words of the brand's product |
| `always_on` | Writes the always-on text |
| `skills` | Writes each skill by who may start it, the pointers to skills by file pattern, and each name of a skill in a text |
| `settings` | Merges the settings that modules hand, then the settings documents over them (`docs/settings-documents.md`), and lets the agent start the modules' scripts without asking |
| `addons` | Installs the add-ons that the written settings enable |
| `transcripts` | Hands the reader of the agent's transcripts |
| `waking` | Hands what a module needs to wake an idle session |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `addons.plugin_install_seconds` | `30` |
| `settings.model` | `null` |
| `features.launching` | `true` |
| `features.always_on` | `true` |
| `features.skills` | `true` |
| `features.settings` | `true` |
| `features.addons` | `true` |
| `features.transcripts` | `true` |
| `features.waking` | `true` |

<!-- /generated -->

- `settings.model`: the name of the model that a session starts with. It wins over a model of a settings document.
- `addons.plugin_install_seconds`: the time budget, in seconds, of all add-on installs in one wiring.

`docs/` holds one document per concept.
