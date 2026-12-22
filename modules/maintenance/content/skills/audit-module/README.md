---
description: Audit one module with scripted audits, readers who read each area of it in full, a second reader who checks their findings, and a gate that holds the report back until the reading is proven, then draft a cut for each piece of it that is over a cap.
triggered_by: architect
input: the module to audit, as its folder
feature: module_audit
---

# Audit module

Audit the one module that the architect names against the engine. In what follows, the target is that module, and its folder holds a `module.json`. Take it from the input, or ask for it. When a script refuses the folder, answer with the refusal and ask again.

The standards that the readers read first are the target's `README.md` and `MAINTENANCE.md`, and the `README.md` of each loaded module that handles a content-type that the target has content of.

{{INCLUDE:docs/audit-run.md#The run}}

## After the report: cut what is over a cap

The audit ended with its report. These cuts are separate work, and each is an offer: nothing is cut before the architect approves its wording.

1. **Choose the warnings.** Take each line of `wire-copy` that says that a piece of the target is over a soft cap or the hard cap. When there is none, stop here. The report alone covers a warning about the whole always-on text of a file or about another module: draft no cut for either.
2. **Draft one cut for each piece.** Read the piece in full in the target, with the `background` of its `metadata` when it has one. Bring it to the size to cut to that the warning names, counted as the warning counts it: the size that the warning gives, less what the cut removes. Cut repetition and spare words first. Accuracy comes before size, so a cut never drops something that the content needs to say. When the size cannot be reached without such a loss, draft a split, or a move of the detail to a place that loads when the work needs it.
3. **Show each draft** with its file, the text now and the new text, the size before and after, and what it loses. When the target is inside the engine's root, say that an update of the engine replaces it. Then wait: the architect approves or refuses each draft. When the architect asks for a change, make it, and show the draft again.
4. **Write only the approved drafts,** unchanged, and set `date_modified` to today in the `metadata` of each changed piece that has one.
5. **Run `{{SCRIPT:wire-copy}} <target folder>` again** when a draft was written. A warning about a written piece that is still over its cap, unless the architect approved it at that size, or an issue that a cut caused, goes back to step 2 of this section. Report the pieces that were cut, each with its new size, and the warnings that stay.
