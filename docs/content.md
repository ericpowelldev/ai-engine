# Content

What an agent reads or a session uses: the items in `content/<type>/` of a module. This document gives what every content-type has in common. The documents of the module that handles a type give the rest of its form (`stock-modules.md` names that module).

An item of a later module replaces an item of the same name of an earlier one. An item with a problem is left out, with a wiring issue, and the rest goes on.

## An item that is a folder

Skills, flows, and checks have this form:

```
<name>/
├── README.md     its frontmatter and its text
├── <other>.md    background documents, with no frontmatter
└── scripts/      the scripts that this item uses
```

- **Its name** is its folder's. No item and no background document has `--` in its name, which joins an item's name with a part's (*Amendments*, below), and no item's name starts with `~`.
- **Background documents** sit directly beside `README.md`. A text of the item points to one by its name in backticks or as a link, and the agent gets the path of the finished copy in the wired folder. A text of another item points to it only by `{{FILE:<path>}}`, and must not when that item may be routed elsewhere or replaced, since it then has no copy.

The items of the other stock types are one file each: a JSON object for an activity, a glossary, request reminders, and settings, and a markdown document for instructions and amendments.

**An item's feature:** an item that belongs to a feature of its own module states `feature: <name>`, in its frontmatter or at the top of its JSON object, and is left out while that feature is off.

## Metadata

A rule, a gotcha, a glossary term, a request reminder, a skill, a flow, and a check may each have `metadata`, which says when and why the item exists. It is for whoever judges or changes the item, and the agent never receives it. It is an object in JSON, and a group in the frontmatter of a `README.md`:

| Field | Required | What it is |
|---|---|---|
| `date_created` | Yes | The day the item was added, year-month-day |
| `date_modified` | Yes | The day the item last changed, never earlier than `date_created` |
| `enforced_by` | No | The check that enforces the item, or several joined by `+` |
| `background` | No, recommended | The full reasoning: where the item comes from, and what it protects |

A `metadata` of another form, or with another field, is a wiring issue, and the item stays.

## The frontmatter

A document opens with it between two lines of `---`. Each line is `key: value`. A value is a plain text, a quoted text, a list in brackets in JSON's form, or a list of `- item` lines indented below its key. A key with no value opens a group, whose keys are indented by two spaces more. A line whose first character after its indent is `#` is a comment and is skipped, at any depth. A `#` inside a value is part of the value.

## A skill

A skill is a text that an agent loads by its name: a set of steps to follow, or knowledge that some work needs.

```markdown
---
description: Log the seeds that a member returns from their harvest, and label each packet.
triggered_by: architect
input: the member's name
---

# Seed intake

1. For each packet, note its variety, its harvest year, and its donor.
2. Print the catalogue with `{{SCRIPT:list_catalogue}} <catalogue file>`.
```

| Field | What it is |
|---|---|
| `description` | When the skill is used, which tells the agent when to load it. Required |
| `triggered_by` | Who starts it (below) |
| `input` | What it is started with |
| `filetypes`, `wiring` | *Routing*, below |
| `metadata`, `feature` | As above |

| `triggered_by` | Who starts the skill | Use it for |
|---|---|---|
| `any`, the default | The architect and the agent | An action that both may start |
| `agent` | The agent alone | Background knowledge that is no action |
| `architect` | The architect alone | An action that only the architect may start |
| `skills` | Another skill that opens it | A step of a larger skill |

How a brand's wiring writes each value, and which of them its agent can enforce, is in that brand's documents.

## Documents that skills share

A document that several skills of a module need sits once, in `content/skills/~shared/` beside them:

```
content/skills/
├── ~shared/
│   └── plant-names.md
├── seed-intake/
└── seed-label-print/
```

- **The folder** is no skill. It holds markdown documents with no frontmatter, directly in it. Another file is a wiring issue and is left out.
- **A pointer:** a skill or one of its documents writes `{{FILE:~shared/plant-names.md}}`, and the agent gets the path of the finished copy. `{{INCLUDE:~shared/plant-names.md#<heading>}}` puts a section into the text itself.
- **Among themselves,** shared documents point to one another in the same way, or by their names in backticks or as links.
- **The copy** is written once, and only when a text of the session points to it.
- **Each module has its own:** a skill that replaces one of another module reads the `~shared` folder of its own module.

The skills of a flow share the documents beside the flow's `README.md` instead, and point to one by its name in backticks or as a link.

## Routing

An item goes to every brand, role, and platform unless its `wiring` names some:

```yaml
wiring:
  agent_brands: ["<brand>"]
  agent_roles: ["main"]
  platforms: ["<platform>"]
```

- **`agent_brands`:** brands of agent that a loaded module has wiring for.
- **`agent_roles`:** `main` for the main session, `workers` for its workers.
- **`platforms`:** the platforms of the machine, by the values of `PLATFORMS` in `baseline/features/content/route.py`.
- **`<brand>`:** a group of keys that only that brand's wiring reads.

A missing or empty list allows all. The documents of a content-type say which of these its items take. A value that is not known leaves the item out, with a wiring issue.

`filetypes` lists the file patterns that an item's work is recognized by, each relative to the folder the work is in, such as `labels/**/*.txt`. `**/` stands for any folders or none, `**` for any text, `*` for any text without a slash, and `?` for one character other than a slash. A pattern with a brace or a leading `./` never matches, so write each choice as a pattern of its own. No pattern holds a tab or a line break.

## Placeholders

The baseline fills these in every text that a module brings. A path is looked for in the text's item first and then in its module, and never leaves the module, also not through a link. A path that starts with `~shared/` is looked for only in the folder `~shared` beside the item.

| In a text | What it becomes |
|---|---|
| `{{INCLUDE:<path>}}`, `{{INCLUDE:<path>#<heading>}}` | The whole document without its frontmatter, or the section under that heading, up to the next heading of the same or a higher level. An included section holds no include |
| `{{ENV:<name>}}` | The value of that env, as text. An env without a value becomes "not on this machine". A secret env is never filled. The module lists the name in `envs` of its `module.json` (`modules.md`) |
| `{{SCRIPT:<name>}}` | The line that starts `scripts/<name>.py` of the item, else the script of that name in the module's `module.json`. A script of a feature that is off is a wiring issue |
| `{{FILE:<path>}}` | The absolute path of a file, with `/` between its parts on every system |
| `{{SKILL:<name>}}` | The name of a skill, as the agent's brand writes it. A name that no loaded module brings is a wiring issue |

- The includes are filled first, so the placeholders of an included section are filled too.
- A text starts a shell script as `bash {{FILE:<path>}}`, since the engine starts only Python.
- A placeholder that cannot be filled stays as written, with a wiring issue that names the text. An env without a value is not one of these: its text says "not on this machine", with an issue when the env is not set and none when it is empty (`load-order-and-settings.md`, *Not set and empty*).
- Inside a code fence, a placeholder is literal text.

## Text that follows an option

A stretch between these markers is kept only when the option has that value:

```markdown
<!-- when: label_style=dated -->
Write the harvest year on the label.
<!-- /when -->
```

The option is one of the module that brings the text, as the profile's settings resolve it, named with a dot where it is under a feature, such as `status.show_count`. An option that is no text is compared in its JSON form, such as `true`. A stretch whose option does not exist is dropped, with a wiring issue.

A `when` stretch may hold an `amendable` part (below), and no other marker sits inside another. A marker inside a code fence is literal text. A text with a broken marker stays as written, with a wiring issue.

## Amendments

An amendment changes a marked part of a text that another module brings, without copying that text and without either module depending on the other. The text marks the part, each marker alone on its line:

```markdown
<!-- amendable: Checks -->
Compare each label with the catalogue.
<!-- /amendable -->
```

Another module changes it in `content/amendments/<name of the text>.md`, here `seed-label-print.md`, a title, if any, then one section for each part:

```markdown
# Amendments to seed-label-print

## Checks (adds)

Then make the table sign for the swap.
```

- **`adds`** puts the section's text after the part's text, **`replaces`** puts it in its place, and **`removes`**, whose section has no text, empties the part.
- **Headings:** a line that starts with `## ` always opens a section, so a heading inside a section's text starts with `###` or more.
- **A frontmatter,** when the file has one, states `feature` and nothing else.
- **The limit:** `amendments.part` is the soft cap on one section's characters (`load-order-and-settings.md`, *Limits*). A section over it still applies, and the warning names the size to cut to, as for every cap. Any other fault of a file leaves the whole file out. Both are wiring issues.
- **Order:** every amendment of a part applies, in load order, starting from the part's own text. When a text marks one part several times, the text of the first stretch counts, and the result goes into each.
- **Whose script:** the placeholders and `when` markers in an amendment follow the item, the module, and the settings of the text it changes. So an amendment names a script of its own module in plain words, never by a placeholder.

The name of a text:

| Text | Its name |
|---|---|
| A skill | `<skill>` |
| An activity's skill | `activity-<activity>` |
| A background document of an item | `<item>--<document>` |
| A document that skills share | `~shared--<document>`, which names the document of that name in every module that has one |
| A flow's `README.md`, its `start.md`, its `end.md`, or another document of it | `<flow>--README`, `<flow>--start`, `<flow>--end`, `<flow>--<document>` |
| A flow's skill, and a background document of one | `<flow>--<skill>`, `<flow>--<skill>--<document>` |
| A piece of the always-on text | Its content-type, such as `instructions` |

These are the names that amendments target. `{{SKILL:<name>}}` takes the name of a skill as handed, and the stock modules hand a flow's skill as `<flow>-<skill>`.

`content/amendments/<group>/<file>.md` amends the text named `<group>--<file>`, so the amendments of one flow sit in one folder.

An amendment of a text or a part that no loaded module brings is no issue, so a module that brings amendments never needs another module to load. The wiring's log lists each one under `unapplied_amendments`, and `engine.py wire --dry-run` prints it as `amends nothing: <file>: <part>`, which shows a name with a typing mistake. A text that marks other parts, but not the one amended, is a wiring issue.
