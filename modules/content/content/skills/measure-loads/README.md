---
description: Measure a change to content, before it is written, against the caps on what a session loads, and get the size to cut to where it is over one.
triggered_by: skills
input: the new text of each piece that changes
feature: budgets
---

# Measure loads

A load is a text that the agent carries: a description, a body, or a piece of the always-on text. Measure what a change would do to each cap that it counts toward.

1. **List the loads.** Run `{{SCRIPT:loads}}`. It prints each load with its wired file, its size, and its caps with what is left below them, then the whole always-on text of each file, and how far below its cap a text is cut. The paths start at the wired folder, which `ENGINE_WIRED_FOLDER` names.
2. **Find each wired file that the change reaches.** One entry can be in several, such as the always-on text of the session and the definition of a worker. A changed text is in the files that hold it now, and an added one goes to the files that hold the entries beside it.
3. **Write the texts to measure** into a temporary folder: one file with the new text and, when it replaces a text, one with the old text, copied exactly from the wired file. Both hold only what the agent gets, in the form that the wired file shows, with no frontmatter, metadata, or JSON syntax. Measure a description and a body apart. For several changes in one wired file, take one stretch that covers them all.
4. **Measure each wired file** with `{{SCRIPT:loads}} --path <wired file> --after <new text> --before <old text>`. Leave `--before` out for added text, which counts toward the body or the always-on text, and give an empty file to `--after` for removed text. Add `--amendment` when the change is to an amendment, so that it counts as added text and not toward the text's own size. It prints each cap that the change counts toward, the size after it, and what is left. Over a cap, it names the size to cut to.
5. **Measure a new item,** which has no wired file yet, by the characters of its description and of its text, each counted with a script. Its caps are those that step 1 prints for a load of the same content-type, part, and kind, the word in brackets after the part. Where no such load is printed, they are the limits of that name in the section `limits` of the profile. When it is over one, the size to cut to is its soft cap, or the hard cap where it has no soft one, less the percentage that step 1 prints, rounded down.
6. **Give the result:** for each cap, the size after the change, and what is left or the size to cut to. Then remove the temporary folder. This skill only measures: a cut is an offer to the architect, who approves its wording before it is written.

The sizes are those of the last wiring, so add what was written to the content since then.
