# Forms

## A flow

The content-type sits at `content/flows/` of any module, and each flow is a folder there, `<flow>/`. Each flow is one entry of the content-type, named by its folder, and a flow of a later module replaces the flow of the same name of an earlier one.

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

A guide of a flow has the guide form (`lib/docs/guide-form.md`). It is named by its file's name without `.md`.

A document of the flow points to another by its file's name, in backticks or as a link target, such as `swap-notes.md` in backticks.

A flow is left out whole, with a wiring issue, when the item is not a folder, has no README or a README with a problem in its frontmatter, or has a `start.md` or `end.md` with a frontmatter or that cannot be read. A guide with a problem in its frontmatter, and an item that is not a markdown file, are each a wiring issue, and only that item is left out.

The entry of a flow has the README's `description`, `wiring`, and `metadata`, the README's body as `readme`, the guides as `guides`, and the field `documents`: the body of `start.md`, `end.md`, and each background document, by the document's file name without `.md`.

## Changing one document of a flow

Each document of a flow is amended under the name `<flow>--<document>`, its file name without `.md`, so `content/amendments/order/start.md` amends `start.md` of the flow `order` and no other document.

| Document | Amended as | What the amendment changes |
|---|---|---|
| `README.md` | `<flow>--README` | The description and the body of the flow's procedure |
| A guide | `<flow>--<guide>` | The guide's procedure or its piece loaded on demand |
| `start.md`, `end.md`, a background document | `<flow>--start`, `<flow>--end`, `<flow>--<document>` | The document written into the wired folder |

A flow's or a document's name may not hold `--`.

An amendment changes only the parts that the document marks as amendable, in the form of the content-type `amendments`, and every other document of the flow stays as the module of the flow brings it.

## What a wiring makes of a flow

Each routed flow, with what it is handed as, each as brought by the module of the flow, so that a later module wins by that module's place in the load order and its measured loads count to that module:

| Part of the flow | Handed as | Who may start it |
|---|---|---|
| The README | The procedure `flow-<flow>`, with the README's groups of keys per brand, whose texts the content steps know as `<flow>--README`. Its body is the README, the line that says when to start it, the command that keeps the flow, the lines that point to `start.md` and `end.md` when the flow has them, and last the line that the flow wins over every other piece of content where they differ | The architect or the agent |
| A guide with the trigger `by_name` | The procedure `<flow>--<guide>`, with the guide's `input` and its groups of keys per brand | The architect or the agent |
| A guide with the trigger `manual` | The same procedure | Only the architect |
| A guide with the trigger `auto` | The piece `<flow>--<guide>` loaded on demand, of the content-type `flows`, with its `input` and its groups of keys per brand | The agent loads it when the work reaches it |

Only a guide that goes to the main session (its `agent_roles` empty or naming `main`), the brand, and the platform of the wiring is handed. The body of each guide ends with the command that keeps the flow.

`start.md`, `end.md` (each only when it holds text), and each background document are written into the wired folder at `documents/<module key>/flows/<flow>/<file>`, where `<module key>` is the key of the module that brings the flow, after the content steps. Each pointer to one of them, in the README, a guide, or another document of the flow, becomes the absolute path of that copy, and the anchor of a link stays. `start.md` and `end.md` are each measured as a load of the flow, and a background document loads only when the agent reads it.

## The orientation report and the status line

While at least one flow is routed, two parts of the orientation report are handed:

- `flows`, a text part: one line for each routed flow with its description and its procedure, and nothing else.
- `flow`, a part that names the script `current`, which prints the line `Flow:` of the session's flow, as `selecting-a-flow.md` says.

While at least one flow is routed, the part `flow` of the status line is handed too: its command starts the script `current` with `--name`.

## The amendments of `wrap` and `cold-wrap`

The files `content/amendments/wrap.md` and `content/amendments/cold-wrap.md` add the same step to the part `Records` of the procedures named `wrap` and `cold-wrap`: at the wrap, a session that follows a flow does what the flow's end document says.
