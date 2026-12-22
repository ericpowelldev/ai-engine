---
description: Audit one module with scripted audits, readers who read each area of it in full, a second reader who checks their findings, and a gate that holds the report back until the reading is proven.
triggered_by: architect
input: the module to audit, as its folder
feature: module_audit
---

# Audit module

Audit the one module that the architect names against the engine. In what follows, the target is that module, and its folder holds a `module.json`. Take it from the input, or ask for it. When a script refuses the folder, answer with the refusal and ask again.

The standards that the readers read first are the target's `README.md` and `MAINTENANCE.md`, and the `README.md` of each loaded module that handles a content-type that the target has content of.

{{INCLUDE:docs/audit-run.md#The run}}
