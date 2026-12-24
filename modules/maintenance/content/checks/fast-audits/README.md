---
when: after_write
on_finding: warns
enabled: false
feature: module_audit
---

# fast-audits

Asks whether the file that was just written, when it belongs to a module, has a problem that the quick scripted audits find. The check warns with the problems found in that file, a long list by its start and the path of the file that has all of it, and never blocks. A file that is in no module passes at once.

The quick audits are those that `FAST_AUDITS` of `scripts/check.py` names, without those of `ENGINE_AUDITS_ONLY` for a module outside the engine's folder, run on the whole module, with only the lines about the written file kept. The slower audits are left to the audit of a module.

The check starts off. The option `each` of the module that handles checks turns it on, under the name `fast-audits`.
