---
description: Check that a profile is set up and wired correctly on this machine, mend what making it ready again mends inside the `.local/` folders, and report what is left for the architect.
triggered_by: architect
input: the profile's folder, when it is not the session's
feature: doctor
---

# Doctor

Run the doctor with its repair on a profile, and report each point left with what the architect does.

## 1. Run the doctor with its repair

Run `{{SCRIPT:doctor}} --repair`, with `--profile <folder>` when the input names a profile other than the session's.

- When a point fails that making the profile ready again mends, it first prints one line per such point, makes the profile ready again (adds it to the engine's known profiles, wires it in its own wired folder for each of its brands, and writes its launchers), and prints a note per line that this gives. It writes only in the profile's `.local/` and the engine's `.local/`.
- It then prints one line per point, `pass: <name>: <sentence>` or `fail: <name>: <sentence>`, and a closing line that says whether every point holds. A failing sentence names what mends the point.
- When it mends nothing, a last line says why: the profile does not resolve cleanly, or no failing point is one it mends.
- When it cannot check the profile, it prints the reason on one line and nothing else.

## 2. Report

Report each point of the run, each point that the run mended, and each point left, with what the architect does for it, taken from its sentence:

- **The Python point:** the architect installs the Python version that the sentence names, or a newer one.
- **The profile point:** the architect fixes the file of the profile that the issue names. The repair runs only once the profile resolves cleanly, so the architect runs this skill again afterward.
- **The envs point:** the architect states each env that the sentence names in the file that it names, then runs this skill again. An env that stands for something this machine lacks is stated as an empty text. A secret is typed by the architect, never by you.
- **The known or the launchers point, after the repair:** the architect fixes or removes the file that the sentence names. A launcher still missing for a brand means that the brand's wiring gave no launcher: the architect checks that the profile loads the brand's agent module.
- **A wired point:** the architect fixes what the issue names, then runs the command that the sentence names. A wired folder whose project's profile is gone is removed by the architect, at the path that the sentence names.

Change no file yourself. A change outside what the doctor writes happens only on the architect's own command.
