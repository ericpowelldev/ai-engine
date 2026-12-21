---
name: retro
description: Trace one problem from the work to its cause in the content of the loaded modules, and propose the smallest fix, or none. Use after a mistake that cost work, tokens, or trust.
input: the problem
---

# Retro

Trace one problem to its cause in the content, and decide whether the content changes because of it. A retro diagnoses. It drafts no wording, picks no file, and changes nothing. An entry is written later, when the architect says so.

## 1. Name the problem

Say what went wrong and what it cost: work redone, tokens spent, an instruction broken, or trust lost.

- Take the problem from the input, else from the session when it happened here, else ask the architect.
- Trace one problem per run. When several are named, ask which comes first.
- When the problem cost nothing, say so and stop.

## 2. Study around it

Read around each place the trace reaches, and change nothing:

1. Read the place in full, never only the lines in question.
2. Read the README of its module, and the README of the module that handles its content-type.
3. Read its neighbors: the files beside it in its folder.
4. Search the engine, the loaded modules, and the profile for its name, and read around each mention. These are the places that point to it.

The variables `ENGINE_PROFILE_FOLDER` and `ENGINE_PROJECT_PROFILE_FOLDER` name the session's profile and the project's profile laid over it. Their load orders name the loaded modules by path.

## 3. Find what covers it

Search the content of every loaded module, of every content-type, and their procedures, for what covers the problem. Name each piece with its module and file, or say that nothing covers it.

## 4. Work out whether it was in context

For each piece that covers the problem, say whether the agent had it in context before it acted, and how you know.

- In this session: compare what the session loaded with the moment the work started.
- In another session: ask the architect, or reason from how the piece loads. A piece that loads in every session was there. Any other piece was there only once the work had loaded it.

## 5. Pick the smallest fix

| What you found | Fix |
|---|---|
| Content covers it, but it was not in context when the agent acted | Fix how it loads: the place it lives in, or what loads it. Do this before adding anything. |
| Content covers it and was in context, yet the agent got it wrong | Sharpen it so that it cannot be misread, or back it with a check when a script can verify it. |
| Nothing covers it, and the agent would get it wrong again | Add an entry. |
| Nothing covers it, and it will not happen again | Add nothing, and say why. |

When in doubt, add nothing. A fix that holds for one project goes in a module of that project (the recommended place is its `.module/`), and a fix that holds wider goes in a module of the architect's own, never in a module inside the engine's root.

## 6. Report

Tell the architect:

- the problem and its cost;
- what covers it, or that nothing does;
- whether it was in context, and how you know;
- the fix from the table, in one or two sentences.

Then wait for the answer. When the architect approves an entry, give the architect the problem, what you found, and the proposed entry, to add the entry with. A fix of adding nothing ends the retro with the report.
