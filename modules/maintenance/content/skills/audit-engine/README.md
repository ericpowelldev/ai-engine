---
description: Audit the engine itself, outside its modules, with scripted audits, readers who read each area of it in full, a second reader who checks their findings, and a gate that holds the report back until the reading is proven.
triggered_by: architect
input: nothing, or the folder of the engine to audit
feature: engine_audit
---

# Audit engine

Audit the engine outside its `modules/`. Each module is audited by itself, with the skill `audit-module`. In what follows, the target is the engine's folder, which holds a `version.json`: the input, or else the engine of this session, whose root `$ENGINE_ROOT` names.

The standards that the readers read first are the `README.md` of the engine's folder, of its `baseline/`, and of its `lib/`, and `{{FILE:content/skills/engine-standards/README.md}}`. A reader's finding quotes, in its summary, the passage of the engine standards that the problem goes against.

{{INCLUDE:docs/audit-run.md#The run}}

## Apply the accepted fixes

Apply nothing without the architect's word. Write each accepted fix into a JSON file in the form `{"fixes": [{"file", "old", "new", "proof_test", "proof_seconds"}]}`: a file, the text to replace in it, the new text, the one test file that proves the fix, and that test's time limit in seconds, with paths relative to the engine's folder. Run `{{SCRIPT:fixes}} <fixes file> --root <engine folder>`. It applies a fix only where the old text occurs once, puts back each fix whose test fails, and prints what it did for each. Report each fix that it refused or put back.

When a fix changes a recorded form, the engine needs a new version and a changelog entry, as the engine standards say under *Versions and the changelog*.
