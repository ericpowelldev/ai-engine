# content-type-flows

The module of the content-type `flows`: a flow is a way of working that the architect selects for a session, such as preparing a seed swap day. A flow is a folder with a README, guides, `start.md`, `end.md`, and background documents. A wiring turns each flow into a procedure, its guides into procedures or pieces of content loaded on demand, and the flows into two parts of the orientation report and a part of the status line, for every brand. The flow a session works in is a value of the session.

- `module.json` declares the module, its content-type, its options, and its scripts.
- `content/` holds the module's amendment of a procedure, described under *Forms handed and read*.
- `utils/` holds the code of the module's validator and scripts.
- `wiring/shared/` holds the wiring for every brand.
- `audit/` holds the questions that an audit asks of every module with flows.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it sets |
|---|---|
| `default_flow` | The name of the flow that a session works in when it has selected none, empty for none. A project sets it in the `module-config.json` of its profile. A name that is no known flow is a wiring issue and is ignored |
| `limits` | A group with one limit, `description_chars`: the most characters the description of a README or a guide may have. The validator checks it: a README over it leaves the flow out, and a guide over it is left out. Without a whole number, there is no limit |

## Scripts

Each starts through the engine's entry script, as `run.sh run <entry name> <script> [arguments]`, in a session, where the session's identifier and its wired folder are set.

| Script | What it does |
|---|---|
| `select <flow>` | Keeps the flow as the session's value `flow`, and prints the line `Flow:` |
| `select --default` | Keeps that the session works with the default behavior, and prints the line `Flow:` |
| `current [<folder>]` | Prints the line `Flow:`: the session's flow, else the default flow marked as the default, else the default behavior chosen or no flow selected. A flow that the session selected wins over the default flow, and so does the choice of the default behavior. Without a wired folder, no flow is selected. The folder is not read |
| `current --name [<folder>]` | Prints only the name of the session's flow or of the default flow, or nothing when no flow applies or the default behavior was chosen |

## Forms handed and read

### A flow

The content-type sits at `content/flows/` of any module, and each flow is a folder there, `<flow>/`. Each flow is one entry of the content-type, named by its folder, and a flow of a later module replaces the flow of the same name of an earlier one. To change one document of a flow, an architect copies the whole flow folder into a later module and changes that document there. No flow may be named `none`, the word the session's flow holds when the default behavior was chosen.

A flow folder holds markdown documents only:

| Document | Frontmatter | What it is |
|---|---|---|
| `README.md` | Required | The flow itself: what it is for and how its documents fit together |
| `start.md` | None | What the agent does when the flow is selected |
| `end.md` | None | What the agent does before a session of the flow closes |
| Any other document with a frontmatter | Required | A guide of the flow |
| Any other document without a frontmatter | None | A background document |

`README.md` is required, and `start.md` and `end.md` are optional.

```markdown
---
description: Prepare and run a seed swap day. Use when the swap is near.
---

# Swap day flow

Read `swap-notes.md` for the table layout, then work with the guide `prepare-tables`.
```

| Key of the README | Required | Meaning |
|---|---|---|
| `description` | Yes | What the flow is for, which the architect reads when choosing a flow |
| `wiring` | No | The routing lists `agent_brands` and `platforms`, and a group of keys for each brand. A flow goes to the main session, so it has no `agent_roles` |
| `metadata` | No | A group of free keys |

A guide of a flow has the keys `description` (required), `input`, `trigger` (`auto`, `by_name`, or `manual`, `auto` when missing), `wiring` (the routing lists `agent_roles`, `agent_brands`, and `platforms`, and a group of keys for each brand), and `metadata`. It is named by its file's name without `.md`.

A key of `wiring` that is not a routing list is the group of keys for the brand of that name, which only that brand's wiring reads. Its name is lowercase letters and digits joined by single hyphens.

A document of the flow points to another by its file's name, in backticks or as a link target, such as `swap-notes.md` in backticks.

A flow is left out whole, with a wiring issue, when the item is not a folder, has no README or a README with a problem in its frontmatter, or has a `start.md` or `end.md` with a frontmatter or that cannot be read. A guide with a problem in its frontmatter, and an item that is not a markdown file, are each a wiring issue, and only that item is left out.

### What a wiring makes of a flow

Each routed flow, with what it is handed as, each as brought by the module of the flow, so that a later module wins by that module's place in the load order and its measured loads count to that module:

| Part of the flow | Handed as | Who may start it |
|---|---|---|
| The README | The procedure `flow-<flow>`, with the README's groups of keys per brand. Its body is the README, the line that says when to start it, the command that keeps the flow, and the lines that point to `start.md` and `end.md` when the flow has them | The architect or the agent |
| A guide with the trigger `by_name` | The procedure `<flow>:<guide>`, with the guide's `input` and its groups of keys per brand | The architect or the agent |
| A guide with the trigger `manual` | The same procedure | Only the architect |
| A guide with the trigger `auto` | The piece `<flow>:<guide>` loaded on demand, of the content-type `flows`, with its `input` and its groups of keys per brand | The agent loads it when the work reaches it |

Only a guide that goes to the main session (its `agent_roles` empty or naming `main`), the brand, and the platform of the wiring is handed. The body of each guide ends with the command that keeps the flow.

`start.md`, `end.md` (each only when it holds text), and each background document are written into the wired folder at `documents/<module>/flows/<flow>/<file>`, where `<module>` is the entry's name of the module that brings the flow, after the content steps. Each pointer to one of them, in the README, a guide, or another document of the flow, becomes the absolute path of that copy, and the anchor of a link stays. `start.md` and `end.md` are each measured as a load of the flow, and a background document loads only when the agent reads it.

While at least one flow is routed, two parts of the orientation report are handed:

- `flows`, a text part: one line for each flow with its description and its procedure, the question the agent asks the architect once when the session has no flow, and the command that keeps the default behavior.
- `flow`, a part that names the script `current`, which prints the line `Flow:` of the session's flow, or of the default flow when the session has selected none.

While at least one flow is routed, the part `flow` of the status line is handed too: its command starts the script `current` with `--name`, which prints the name of the session's flow or of the default flow, or nothing when no flow applies or the default behavior was chosen.

The wiring also writes the settings file `flows.json` into the module's folder of the wired folder, named for the module's entry. It holds the option `default_flow`, which the scripts read, and is written while at least one flow is routed.

### The amendment of `wrap`

The file `content/amendments/wrap.md` adds a step to the part `Records` of a procedure named `wrap`: when the session follows a flow, it reads the end document that the flow's procedure names, if it has one, and does what it says. A module that handles the content type `amendments` applies it.

When no loaded module brings a procedure named `wrap`, the wiring reports the amendment as an issue of an absent target, and nothing is added. When no loaded module handles the content type `amendments`, the wiring reports the content as ignored, and the end document is read only where the flow's procedure points to it.
