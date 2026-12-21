---
name: doctor
description: Check that a profile is set up and wired correctly on this machine, repair what the check reports, and report what is left.
started_by: user
input: the profile's folder, when it is not the session's
---

# Doctor

Run the doctor on a profile, repair what it reports, and run it again until every point holds or what is left is for the architect to settle.

## 1. Run the doctor

Run `{{SCRIPT:doctor}}`, with `--profile <folder>` when the input names a profile other than the session's. It changes nothing. It prints one line per point, `pass: <name>: <sentence>` or `fail: <name>: <sentence>`, and a closing line. It exits 0 when every point holds, 1 when one does not, and 2 when it cannot check the profile, with the reason on one line.

The points, in order:

- **Python:** the Python that runs the engine is new enough.
- **profile:** the profile resolves with no issue: its chain of profiles, its load order with a module at each entry's path, and its settings.
- **known:** the profile is one of the engine's known profiles.
- **launchers:** each brand that the profile lists has its launcher in the engine's launcher folder.
- **wired `<brand>/<name>`:** one point per wired folder of the profile. A dry run of its wiring, with the project's profile it was wired with, reports no issue. A brand that the profile lists and that has no wired folder of the profile's own fails this point too.

## 2. Repair

For each failing point, do the repair that its sentence names:

- Run the engine's entry script with the word that the sentence names, such as `"$ENGINE_ROOT/baseline/scripts/run.sh" wire --profile <folder> --brand <brand>` or `"$ENGINE_ROOT/baseline/scripts/run.sh" register <folder>`.
- Fix a file of the profile that an issue names, such as an entry of `load-order.json` whose path holds no module, when the fix is plain from the issue.
- Ask the architect where the fix is their choice, such as a module's path that moved, a name, or a brand.

Then run the doctor again. Repeat until every point holds, or until what is left is for the architect to do.

## 3. Report

Report each point of the last run, what you repaired, and each point left for the architect with what they do.
