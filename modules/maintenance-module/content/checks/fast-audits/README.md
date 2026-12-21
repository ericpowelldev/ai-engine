# fast-audits

Asks whether the file that was just written, when it belongs to a module, has a problem that the quick scripted audits find. The check runs after a write, warns with each problem found in that file, and never blocks. A file that is in no module passes at once.

The quick audits are the scripted audits `brand_words`, `layout`, `references`, `repeated_lines`, and `work_markers`, run on the whole module, with only the lines about the written file kept. The slower audits are left to the audit of a module.

The check starts off. The option `each` of the module that handles checks turns it on, under the name `fast_audits`.
