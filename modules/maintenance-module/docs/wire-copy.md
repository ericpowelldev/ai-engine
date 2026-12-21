# The wired copy

The script `wire-copy` wires a copy of what the audited module is built on, so that the audit sees the issues of a real wiring and not only those of a dry run.

- **The copy:** a temporary profile that extends the session's profile, names the session's brand, and lists the audited module by its folder when the session's profile does not load it. The session's project profile is not part of the copy.
- **Where it goes:** a new folder inside the system's temporary folder, whose name starts with `COPY_FOLDER_PREFIX` of `utils/wire_copy/wire_copy.py`. The folder holds the copy's profile, and so the wired folder and the data folders of its wiring.
- **What it writes:** nothing outside that folder. The home folder is only read, to resolve the paths of the session's profile that start with `~/`. The session's profiles, the engine, and the audited module are never written.
- **What removes it:** the script removes the folder before it ends, whether the wiring succeeds or fails.
- **What it prints:** one line per issue of the wiring, as `<source>: <message>`. Every issue is printed, not only those that name the module, since the copy is all that the module is built on.

The audit `validity` writes the same temporary profile, for each brand of the profile, and wires it as a dry run, keeping only the issues that name the module.
