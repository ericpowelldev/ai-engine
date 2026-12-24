# engine-agent-claude

The wiring of the brand of agent that this module is named for: the files that a session of that agent reads, its merged settings, and what the engine needs to launch it. It does nothing until a profile is wired for that brand.

## Features

Each feature with something of the brand to know has a `README.md` in its `wiring/<brand>/`.

| Feature | What it does |
|---|---|
| `launching` | Hands the facts that the agent is launched with, and lists the words of the brand's product |
| `always_on` | Writes the always-on text |
| `skills` | Writes each skill by who may start it, the pointers to skills by file pattern, and each name of a skill in a text, and hides skills of the agent's program (*Hidden skills*, below) |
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
| `skills.hidden` | `[]` |
| `features.launching` | `true` |
| `features.always_on` | `true` |
| `features.skills` | `true` |
| `features.settings` | `true` |
| `features.addons` | `true` |
| `features.transcripts` | `true` |
| `features.waking` | `true` |

<!-- /generated -->

- `settings.model`: the name of the model that a session starts with. It wins over a model of a settings document.
- `skills.hidden`: the names of the skills that the agent does not see (*Hidden skills*, below).
- `addons.plugin_install_seconds`: the time budget, in seconds, of all add-on installs in one wiring.

## Hidden skills

The agent's program and the architect's account bring skills of their own, whose names and descriptions the agent gets in every session. The agent does not see a skill that `skills.hidden` names, and the architect can still type its name to start it. The option is stated per profile, a name that is no skill does nothing, and a settings document wins over it. The option is for these skills only: who starts a module's own skill is said by its `triggered_by`, and a hidden one stays closed to the agent also where a check waits for the agent to load it.

**Recommended:** start with every such skill hidden, then take out of the list the ones that the agent should see. This command prints each skill with its size, and the whole list, ready for the option:

```
python3 "<engine>/engine.py" run --profile <profile folder> --brand <brand> engine:modules/agent-claude agent-skills
```

`<brand>` is the brand that this module is named for. The command reads the list of a session, so start one session of the profile before it. The list holds the names that the profile hides already, so it replaces the option's value as it is. A skill that a new version of the program adds shows to the agent until it is in the option, and the command then prints it.

`docs/` holds one document per concept.
