---
name: entry
description: Add or change one piece of content (an entry of any content-type that the profile loads, or a procedure) in the right place, then report the placement and the reasons.
started_by: user
input: the entry, as the architect states it
---

# Entry

Add one piece of content, or change one, in the place where the agent has it in context before the work it governs. Starting this procedure is the architect's go-ahead, so write the entry once it is drafted.

The entry is the input. When no input is given, ask for it. When a diagnosis of a problem hands over the problem and a proposed entry, that is the input.

## 1. Study around the place

Before you choose anything, read what the entry would touch, and again around the place that step 5 chooses:

1. Read the place in full: the document, the entry, the procedure, or the script, never only the lines in question.
2. Read the README of its module, and the README of the module that handles its content-type.
3. Read the files beside it in its folder.
4. Search the profile's loaded modules for its name, and read around each mention.

## 2. Work out the intent

1. Say what must go differently next time, and in which sessions.
2. Search every loaded module, and a project's `.module/` when the project has one, for what already covers it, among all content-types and procedures. Read each find in full before you go on.
3. Decide whether the entry is new, or changes content that exists: a rewording, a move to a place that loads in time, or a cut.

## 3. Choose the content-type

The content decides the content-type, never the wording of the request. An explicit choice of the architect, one that names the content-type, wins. Read the README of the module that handles each candidate content-type to tell two apart. Steps that a session follows when it is started by name are a procedure: a document in a module's `procedures/` folder.

When the content fits no content-type that the profile loads and is no procedure, say so, name what holds it, and stop.

## 4. Gather the context

Run `{{SCRIPT:context}} <content-type> <keyword>`, with one or two words that name the entry as the keyword. It prints:

- the module that handles the content-type, and the content-type's place in a module;
- the places an entry may go: that place in each loaded module outside the engine's root, each marked as existing or absent;
- the limits in effect for the content-type;
- the entries whose name or text holds every word of the keyword, each with its module and whether it is in effect;
- the names that two modules define, each with the module in effect.

A missing or unknown content-type makes it list the content-types and exit 2. Match by meaning yourself, since the script matches by words only. For a procedure, search the `procedures/` folder of each loaded module yourself.

## 5. Choose the place

- The entry goes in a module of the architect's own, or in a project's `.module/`, and never in a module inside the engine's root, which an update of the engine replaces.
- Pick the module whose scope fits the entry: content that holds for one project goes in that project's `.module/`, and content that holds wider goes in the module of that work, which the process folder keeps in its `modules/`.
- When no module fits, tell the architect, and offer to create one. A module is created with `"$ENGINE_ROOT/baseline/scripts/run.sh" create-module --folder <folder> --profile <profile folder>`, which also adds it to that profile's load order.
- Put the entry where the agent has it in context before the work it governs starts. A content-type that loads on demand fits content that only one kind of work needs.

## 6. Check for overlap

Read the target file and each entry the script lists. When an entry covers this one, correct it in place instead of adding a second. An entry of a module later in the load order replaces an entry of the same name from an earlier module, so reuse a name only to replace on purpose. Say what you found.

## 7. Draft the entry

1. Follow the form that the README of the content-type's module documents, or for a procedure the form of a procedure document: a frontmatter with `name`, `description`, `started_by` (`user`, `agent`, or `both`), and an optional `input`, then the steps.
2. Stay within each limit that the script printed. Measure each limited part with a command, and never by eye. When a part does not fit, shorten or split it and measure again.
3. Write plain, compact, positive text that says what the thing does.

## 8. Write it and wire again

1. Write the entry in its place.
2. Run `"$ENGINE_ROOT/baseline/scripts/run.sh" wire --profile "$ENGINE_PROFILE_FOLDER" --brand "$ENGINE_BRAND" --dry-run`, with `--project-profile "$ENGINE_PROJECT_PROFILE_FOLDER"` added when that variable is set. It lists the changes it would make and each wiring issue, and writes nothing. Fix each wiring issue that the entry causes, and run it again until none remains that the entry causes.
3. When the entry changes or removes a name, search the loaded modules for each document that names it, and fix each one that is now wrong.

## 9. Report

Report the content-type, the module and place, the final text, and the reason for each choice. Name each wiring issue that you fixed, and each existing entry that you corrected.
