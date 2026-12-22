# The wired copy

The script `wire-copy` wires a copy of what the audited module is built on, so that the audit sees the issues of a real wiring and not only those of a dry run.

- **The copy:** a temporary profile that extends the session's profile. A module that the profile loads is wired with the profile's own settings, and one that it does not load, or turns off, is turned on with every feature. The session's project profile is not part of the copy.
- **Where it goes:** a new folder inside the system's temporary folder, whose name starts with `COPY_PROFILE_NAME` of `features/audits/wired_copy.py`. It holds the copy's profile, and so the wired folder and the data folders of its wiring.
- **What it writes:** nothing outside that folder. The home folder is only read, to resolve the paths of the session's profile that start with `~/`.
- **What removes it:** the script removes the folder before it ends, whether the wiring succeeds or fails.
- **What it prints:** one line for each issue of the wiring, as `<source>: <message>`, for the session's brand.

The audits `validity`, `name_clashes`, and `references` judge the module in a copy of the same kind and write only its profile, with the session's project profile laid over it. `name_clashes` and `references` turn every feature of the module on. `validity` wires it as a dry run for each brand of the profile, as `audits.md` says.
