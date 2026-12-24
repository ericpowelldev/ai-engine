---
when: after_write
on_finding: warns
filetypes: ["**/content/**"]
enabled: false
feature: module_audit
---

# names-in-step

Asks whether a skill or a shared document of skills that a module used to define, and no longer does, is still named somewhere. The check runs after a write of a file in a module's `content/` folder, and warns with the places in the session's loaded modules that still name a removed name, a long list by its start and the path of the file that has all of it, so that the places are fixed in the same change. It never blocks.

- The names it tracks are those of the skills that the module brings, as the modules hand them with every feature on and as its content names them, and of the documents that its skills share, as `~shared--<document>`.
- The places are those that name a removed name, as the script `links` of this module lists them. A skill name that some module still brings is not reported. For a shared document, a module with one of its own of that name is left out.
- A removal is seen against the names recorded by the last run of the check for that module, so the first run for a module only records its names. The record lives in this module's data folder of the session's profile. A module that the profile does not load is followed as well. Outside a session, or for a module that cannot be loaded, the check passes and records nothing.
- A file deleted without a write is not seen, since no check runs on a deletion.

The check starts off. The option `each` of the module that handles checks turns it on, under the name `names-in-step`.
