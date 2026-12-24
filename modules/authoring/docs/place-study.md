# Studying around a place

## Around one place

1. Read the place in full, never only the lines in question.
2. Read the README of its module. Then read the README of the module that handles its content-type, and what the `docs/` of that module says about it: what belongs in it, and what does not. For a place inside the engine's root, also read the engine's `MAINTENANCE.md` and the standards that it names.
3. Read its neighbors: the files beside it in its folder.
4. Run `{{SCRIPT:find-mentions}} <name>...` with its name, quoted when it has spaces, and read around each mention that it prints in the engine, the loaded modules, and the profile. These are the places that point to it.
