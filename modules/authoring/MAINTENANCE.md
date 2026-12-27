# Maintaining authoring

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says. `__tests__/` mirrors the module's folders, with the fixtures in `__fixtures__/`.

Every test writes only into temporary folders. The test of `pull` works on git repositories there, with an empty git configuration, and no test reaches a real remote or the engine's own folder. `__tests__/test_wiring.py` wires a profile that loads this module and a brand's agent module, and runs the start line of each script. `__tests__/test_doctor_in_profile.py` runs the doctor in such a profile.

## Generated files

None.

## Forms that others rely on

None is handed. The skill `entry` marks the part `Size of a draft`, which other modules amend by that name. The amendment `content/amendments/wrap.md` amends the part `Report` of the skill named `wrap`, which must stay marked as amendable. It names the skill `retro` in plain words, since a placeholder in an amendment follows the item it changes. The scripts read the places file of a wired folder, the limits of a profile, the engine's version file, and the form of a stable version tag.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand.

- The script `entry_context` prints what the skill `entry` lists: when it prints a new section, the skill says so too.
- The skills `entry`, `create-module`, and `create-profile` teach the forms of items, modules, and profiles: a change to a form changes them.
- A change to the form of the engine's version, or to how its releases are tagged, changes `pull`.
