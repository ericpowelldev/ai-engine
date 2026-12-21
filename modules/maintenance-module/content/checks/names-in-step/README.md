# names-in-step

Asks whether a procedure or an entry that a module used to define, and no longer does, is still named somewhere. The check runs after a write of a file in a module's `content/` or `procedures/` folder, and warns with each place in the session's loaded modules that still names a removed name, so that the places are fixed in the same change. It never blocks.

- The names it tracks are the module's procedure documents and the entries of its content, for each content-type that the session's profile handles.
- The places are the content links that name a removed name, as the script `links` of this module lists them.
- A removal is seen against the names recorded by the last run of the check for that module, so the first run for a module only records its names. The record lives in this module's data folder of the session's profile. Outside a session, or when the profile does not load this module, the check passes and records nothing.
- A file deleted without a write is not seen, since no check runs on a deletion.

The check starts off. The option `each` of the module that handles checks turns it on, under the name `names_in_step`.
