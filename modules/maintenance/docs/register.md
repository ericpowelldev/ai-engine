# The register of checks

The register is the list of this module's audit items, `audit/items.json`: what checks each principle of the engine (`docs/principles.md` at the engine's root) and each standard of the skill `engine-standards`. An item names its principle by the principle's bold lead, so the text of a principle stays in one place. `__tests__/test_audit_items.py` at the engine's root fails on a statement of the two documents that has no lead of its own, on a principle or a scripted audit that no item names, on an item that names a principle, an audit, a pack, or a test that does not exist, and on a judged item of any module or the baseline with no planted pair.

## The three kinds of item

`lib/forms/forms.md` gives the form of each kind.

| Kind | Judged by |
|---|---|
| Scripted | A scripted audit (`audits.md`), on every run of it, with no reader |
| Judged | A reader, who answers the item's question on each piece of its pack (`packs.md`) |
| Unchecked | Nobody. The item states why, such as a test that proves the principle, and the report of a judged run lists it |

The items are in the order of what matters most: mechanization, then agent-agnosticism, modularity, consistency, organization, and genuine issues. A run hands out its packs in the order of the items, so a run that stops early has judged the more important part.

## Whose items judge a target

This module's items judge every module and the engine. For a module, its own items judge it too, as do those of each loaded module that handles a content-type it has content of, and of each loaded agent module for whose brand it has an agent settings document. An item with `target` judges only that kind of thing.

## Adding a check

**A principle** of the engine, or a standard, is a statement with a bold lead that no other statement has, and an item of any kind in the register that names it, at its place in the order.

**A rule** of a scripted audit:

1. A file in `features/audits/rules/`, with its `AUDIT_NAME` and a function `<name>_findings` that gives findings (`rules/findings.py`).
2. The audit in `features/audits/shared_audits.py` when it judges modules and the engine, `module_audits.py` for modules only, or `engine_audits.py` for the engine only.
3. A test in `__tests__/features/audits/rules/`, and a fault for it in the fixtures that `test_audits.py` or `test_engine_target.py` runs.
4. Its line in `audits.md`, and an item that names it.

The code that gathers and judges the evidence of a judged item goes in `features/audits/evidence/`, with its tests in `__tests__/features/audits/evidence/`. `features/audits/rules/` holds the scripted rules and what they read with, and a rule imports from no other rule: what two of them read goes in a file of its own there.

**A judged item** states its `question` with what breaks and what holds, the `evidence` that answers it, and its `pack`. When the answer can rest on something outside the piece, such as its callers or another document, it states that in `opens`, and `__tests__/test_audit_items.py` fails on a question that has its reader open or search something without it. A new kind of thing to open is a value in `OPENS_VALUES` of `lib/forms/audit_items.py` and a function in `features/audits/evidence/openings.py`. It has at least one pair of invented pieces in the `audit/planted.json` beside its items, one that breaks it and one that keeps it, each like the pieces of its pack (`gate.md`).

**A module of an architect's own** states its items in its own `audit/items.json`, where `principle` is optional. A scripted item of it names an audit of this module, a judged one comes with its planted pairs in the module's `audit/planted.json`, and what is right to leave is listed in its `audit/exceptions.json` (`audits.md`, *Exceptions*).
