# Forms

## A flow

The content-type sits at `content/flows/` of any module, and each flow is a folder there, named for the flow. A flow of a later module replaces the flow of the same name of an earlier one.

A flow is made to be shared with others who use the engine. Its texts name only its own parts, the engine, and what the engine's own modules bring, never an architect's own content, such as a rule or a skill. What ties a flow to such content goes in an amendment (*Amending a flow*).

```
<flow>/
├── README.md             what the flow is for and how its parts fit together
├── start.md              what the agent does when the flow is selected
├── end.md                what the agent does before a session of the flow closes
├── <other>.md            a background document
└── skills/<skill>/       a skill of the flow
```

Only `README.md` is required. The flow has the form of an item that is a folder, and each of its skills the form of a skill (the engine's `docs/content.md`).

| Key of the README | Required | Meaning |
|---|---|---|
| `description` | Yes | What the flow is for, which the architect reads when choosing a flow |
| `wiring` | No | The routing lists `agent_brands` and `platforms`, and a group of keys for each brand. A flow goes to the main session, so it has no `agent_roles` |
| `metadata` | No | What is recorded about the flow (the engine's `docs/content.md`, section *Metadata*). A problem of it is a wiring issue, and the flow stays |

A flow is left out whole, with a wiring issue, when its folder is named `default`, which is the name of the default flow, when its README has a problem, or when its `start.md` or `end.md` exists and cannot be read. Any other document, or a skill, with a problem is left out alone.

## What a wiring makes of a flow

Everything is handed as brought by the module of the flow, so a later module wins by that module's place in the load order.

| Part of the flow | What it becomes |
|---|---|
| The README | The skill `flow-<flow>`. After the README's text come the line that says when to start it, the command that keeps the flow, the lines that name the copies of `start.md` and `end.md` when they hold text, and last the line that the flow wins over every other piece of content where they differ |
| A skill | The skill `<flow>-<skill>`, ending with the command that keeps the flow, when it goes to the main session, the brand, and the platform |
| `start.md`, `end.md`, a background document, a document of a skill | A copy in the wired folder, to which every pointer leads (`lib/docs/items.md`, section *The copies of background documents*). Each is measured as a body of the flow's module |

While at least one flow is routed, the module hands the skill `flow-default`, which tells the agent to stop following the flow that it is leaving and to keep the default flow with `select`. It also hands two parts of the orientation report, `flows` with one line that names the flows, the form of their skills' names, and `flow-default`, and `flow` with the line of the script `current`, and the part `flow` of the status line, which runs `current --status-line`. For other modules, it hands the checked option `starting_flow` in the form `starting_flow` of the engine's library.

## Amending a flow

Each text of a flow is amended on its own, by a file in `content/amendments/<flow>/` of another module. A text of a skill of a flow is named `<flow>--<skill>`, while the skill itself is `<flow>-<skill>`.

| File | What it changes |
|---|---|
| `README.md` | The description and the body of the skill `flow-<flow>` |
| `<skill>.md` | The skill `<flow>-<skill>` |
| `start.md`, `end.md`, `<document>.md` | The copy of that document |

A skill and a document of one flow must not share a name, since an amendment of that name would change both.

## The amendments of `wrap` and `idle-wrap`

The module adds one step to the part `Records` of the skills `wrap` and `idle-wrap`: a session that follows a flow does what the flow's end document says.
