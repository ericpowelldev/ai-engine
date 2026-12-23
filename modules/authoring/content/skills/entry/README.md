---
description: Add or change one piece of content (an entry of any content-type that the profile loads) in the module and place that the architect names, once the architect approves its final text, then report the placement and the reasons.
triggered_by: architect
input: the entry, as the architect states it
feature: entry
---

# Entry

Add one piece of content, or change one, in the place where the agent has it in context before the work it governs. Nothing is created or written until the architect has named or confirmed the module and the place, and has approved the final text.

The entry is the input. When no input is given, ask for it. When a diagnosis of a problem hands over the problem and a proposed entry, that is the input.

## 1. Study around the place

Before you propose anything, read what the entry would touch, and again around the place that step 5 settles:

{{INCLUDE:docs/place-study.md#Around one place}}

## 2. Work out the intent

1. Say what must go differently next time, and in which sessions.
2. Search every loaded module for what already covers it, among all content-types. Read each find in full before you go on.
3. Decide whether the entry is new, or changes content that exists: a rewording, a move to a place that loads in time, or a cut.

## 3. Choose the content-type

The content decides the content-type, never the wording of the request. An explicit choice of the architect, one that names the content-type, wins. Read the README of the module that handles each candidate content-type to tell two apart. Steps that a session follows when they are asked for are a skill. A yes-or-no question that a script answers at a set moment of a session is a check.

When the content fits no content-type that the profile loads, say so, name what holds it, and stop.

## 4. Gather the context

Run `{{SCRIPT:entry_context}} <content-type> <keyword>`, with one or two words that name the entry as the keyword. It prints:

- the module that handles the content-type, and the content-type's place in a module;
- the places an entry may go: that place in each loaded module outside the engine's root, each marked as existing or absent;
- the limits in effect for the content-type, each by its dotted name: the caps on an entry and its parts, with `general.cut_percent`, the limit for how far below a cap a cut goes;
- the entries whose name or text holds every word of the keyword, each with its module and whether it is in effect;
- the names that two modules define, each with the module in effect.

A missing or unknown content-type makes it list the content-types and stop with an error. Match by meaning yourself, since the script matches by words only.

## 5. Settle the place with the architect

The architect names the module and the place of the entry. Never write to a module or a place that the architect has not named or confirmed.

1. When the architect has named the module and the place, use them.
2. Otherwise, propose one module and one place in it, with the reason, and ask the architect to confirm them or to name others. Wait for the answer. In the proposal:
   - content that holds for one project fits a module of that project (the recommended place is its `.module/`), and content that holds wider fits the module of that work;
   - the place is one where the agent has the entry in context before the work it governs starts, and a content-type that loads on demand fits content that only one kind of work needs.
3. An update of the engine replaces every module inside the engine's root: when the place is in such a module, say so to the architect before going on.
4. When no loaded module fits, say so, and ask the architect whether to create one, at which folder, and with which name. Create it only with the folder and the name that the architect gives, with `{{SCRIPT:engine-word}} create-module --folder <folder> --name <name> --profile <profile folder>`, which also adds it to that profile's load order.

## 6. Check for overlap

Read the target file and each entry the script lists. When an entry covers this one, correct it in place instead of adding a second. An entry of a module later in the load order replaces an entry of the same name from an earlier module, so reuse a name only to replace on purpose. Say what you found.

## 7. Draft the entry

1. Follow the form that the README and the `docs/` of the content-type's module give. An item that is a folder has the form below.
2. Write plain, compact, positive text that says what the thing does.
3. Measure the draft, and cut what is over a cap, as *The size of a draft* below says.

### The size of a draft

<!-- amendable: Size of a draft -->
A cap only warns, and accuracy comes before size: a cut never drops something that the content needs to say. A cut is always an offer: the architect sees its wording beside the uncut text, and nothing is cut before they approve it.

1. **Measure** the draft against every cap that it counts toward: each limit that the script of step 4 printed, and each cap on a text that the draft becomes part of, such as the whole always-on text. Count a description, a body, and always-on text as written, and any other limited part exactly as the content-type's validator counts it, with a script and never by eye. The `module.json` of the module that handles the content-type names the validator, which is `features/<feature>/validate.py` when it names none.
2. **At or below its cap,** leave a piece as it is, and note how much is left.
3. **Over its cap,** draft a cut of the piece to the size to cut to, measure it, and keep the uncut text to show beside it. The warning of a wiring names that size. For a limit that the script of step 4 printed, it is the limit less the percentage `general.cut_percent`, rounded down. Cut repetition and spare words first.
4. **When a text of several entries is over its cap,** such as the whole always-on text, propose cuts across its entries, or moves of entries to content that loads on demand, which together bring it to the size to cut to. Draft the new text of each entry that changes.
5. **When a cut would lose something needed,** propose a split, or a move of the detail to a place that loads when the work needs it.
<!-- /amendable -->

### An item that is a folder

```
content/<content-type>/<item>/
├── README.md     its frontmatter and its text
├── <other>.md    background documents, with no frontmatter
└── scripts/      the scripts that only this item uses
```

- The item's name is its folder's. No item and no background document has `--` in its name.
- An item that belongs to a feature of its module states `feature: <name>` in its frontmatter.
- A script that several items use sits in `features/<topic>/scripts/`.
- In its text, a placeholder stands for what the wiring fills in:

```
{{SKILL:<name>}}                       names a skill
{{SCRIPT:<file name without .py>}}     starts a script of the item's scripts/, or one that scripts of module.json names
{{FILE:<path>}}                        gives the path of a file of the item or of its module
{{ENV:<name>}}                         gives the value of an env, which the module lists under envs of its module.json
```

- The frontmatter of a **skill** has `description`, when the skill is used, and as needed:
  - `triggered_by`: `any` (the default), `agent`, `architect`, or `skills` (only another skill that opens it)
  - `input`: what the skill is started with
  - `filetypes`: file patterns that its work is recognized by
  - `wiring`: the lists that route it
- The frontmatter of a **check** has `when` (`session_start`, `prompt`, `before_write`, `after_write`, `before_shell`, `after_shell`, or `session_end`) and `on_finding` (`blocks` or `warns`), and as needed `rule` (the name of the rule it enforces), `filetypes` (with a write only), `enabled: false`, and `wiring`. Its script is `scripts/check.py`, which exits 0 when the action passes, and 2 with a message on a finding.

### The metadata of an entry

A rule, a gotcha, a glossary term, a request reminder, a skill, a flow, and a check each take a `metadata` object, which the agent that follows it never receives. Every rule and every gotcha has one, and the others may:

- `date_created`: the day the entry is added, as `YYYY-MM-DD`. It never changes.
- `date_modified`: equal to `date_created` when the entry is added, and set to today on every change of the entry.
- `background`: optional and recommended, the full reasoning behind the entry: where it comes from and what it protects.
- `enforced_by`: optional, the name of the check that enforces the entry, several joined by `+`.

In a `README.md`, `metadata` is a group in the frontmatter. Write `date_created` and `date_modified` with a new rule or gotcha, and set `date_modified` on every changed entry that has them. Show `metadata` with the final text in step 8. Before you change or remove an entry, read its `background`.

## 8. Get the architect's approval

1. Show the architect the final text, with its content-type, its module, its place, and how close it is to each cap that it counts toward. When you drafted a cut of it, show the uncut text beside the cut one, with what the cut loses, and ask which of the two to write.
2. Show each other entry that a cut, a split, or a move of step 7 changes, with its module and place, its text now and its new text, and what it loses. The architect approves or refuses each one.
3. Wait for the architect's answer. When the architect asks for a change, make it, measure it again as step 7 says, and show the new final text.
4. Go on to step 9 only once the architect approves the final text as shown.

## 9. Write it and wire again

1. Write each approved text in its place, unchanged, and nothing that the architect has not approved.
2. Run `{{SCRIPT:engine-word}} wire --dry-run`, which wires the session's own profile and brand. It lists the changes it would make and each wiring issue, and writes nothing. Fix each wiring issue that the entry causes, other than a warning about a cap, and run it again until none of them remains. A fix that changes the approved text goes back to step 8 before it is written.
3. A warning of that run about a cap that the entry counts toward goes back to step 7, with the size to cut to that the warning names. When the architect has chosen to leave the text over that cap, the warning stays.
4. When the entry changes or removes a name, run `{{SCRIPT:find-mentions}} <name>...` with the name as the documents still write it, quoted when it has spaces, read around each mention that it prints, show the architect each one that is now wrong with its corrected text, and write each correction once the architect approves it.

## 10. Report

Report the content-type, the module and place, the final text, how close it is to each cap that it counts toward, and the reason for each choice. Name each cap warning that stays, each wiring issue that you fixed, and each existing entry that you corrected.
