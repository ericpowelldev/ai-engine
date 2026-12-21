---
name: entry
description: Add or change one piece of content (an entry of any content-type that the profile loads, or a procedure) in the module and place that the architect names, once the architect approves its final text, then report the placement and the reasons.
started_by: architect
input: the entry, as the architect states it
---

# Entry

Add one piece of content, or change one, in the place where the agent has it in context before the work it governs. Nothing is created or written until the architect has named or confirmed the module and the place, and has approved the final text.

The entry is the input. When no input is given, ask for it. When a diagnosis of a problem hands over the problem and a proposed entry, that is the input.

## 1. Study around the place

Before you propose anything, read what the entry would touch, and again around the place that step 5 settles:

1. Read the place in full, never only the lines in question.
2. Read the README of its module, and the README of the module that handles its content-type.
3. Read its neighbors: the files beside it in its folder.
4. Search the engine, the loaded modules, and the profile for its name, and read around each mention. These are the places that point to it.

## 2. Work out the intent

1. Say what must go differently next time, and in which sessions.
2. Search every loaded module for what already covers it, among all content-types and procedures. Read each find in full before you go on.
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

A missing or unknown content-type makes it list the content-types and stop with an error. Match by meaning yourself, since the script matches by words only. For a procedure, search the `procedures/` folder of each loaded module yourself.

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

1. Follow the form that the README of the content-type's module documents, or for a procedure the form of a procedure document: a frontmatter with `name`, `description`, an optional `started_by` (`architect` when only the architect starts it; left out, anyone starts it), and an optional `input`, then the steps.
2. Stay within each limit that the script printed. Count each limited part exactly as the limit counts, and never by eye. When a part does not fit, shorten or split it and measure again.
3. Write plain, compact, positive text that says what the thing does.

## 8. Get the architect's approval

1. Show the architect the final text, with its content-type, its module, and its place.
2. Wait for the architect's answer. When the architect asks for a change, make it, measure each limited part again, and show the new final text.
3. Go on to step 9 only once the architect approves the final text as shown.

## 9. Write it and wire again

1. Write the approved text in its place, unchanged.
2. Run `{{SCRIPT:engine-word}} wire --dry-run`, which wires the session's own profile and brand. It lists the changes it would make and each wiring issue, and writes nothing. Fix each wiring issue that the entry causes, and run it again until none remains that the entry causes. A fix that changes the approved text goes back to step 8 before it is written.
3. When the entry changes or removes a name, search the loaded modules for each document that names it, show the architect each one that is now wrong with its corrected text, and write each correction once the architect approves it.

## 10. Report

Report the content-type, the module and place, the final text, and the reason for each choice. Name each wiring issue that you fixed, and each existing entry that you corrected.
