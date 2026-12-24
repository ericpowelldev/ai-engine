# Upkeep

An architect's upkeep of the engine on a machine: a later engine version, checking a profile, and taking back what the engine wrote. `engine.py load-order` shows what is in effect for a profile (`load-order-and-settings.md`, *Seeing the result*).

## A later engine version

The engine's version is in `version.json` at the engine's root, in three numbers: `<breaking>.<added>.<fixed>`. This call pulls a later version into the engine's folder:

```
python3 "<engine>/engine.py" run engine:modules/authoring pull
```

It fetches the tags of the remote `origin`, checks out the newest stable tag when it is newer than the engine's version, and prints the old and the new version. It changes nothing in a folder that is not the top of a git repository, in a folder with uncommitted changes to tracked files, or when the remote cannot be fetched or has no stable tag. `modules/authoring/docs/update.md` gives the details.

The next start of any launcher is on the new version. `changelog.md` at the engine's root says what each version holds and what changed in form.

A version with a new breaking number can change a form that profiles and modules rely on:

- **A profile** states no engine version, and gets the stock modules of the new version by itself. A `load_order` without `"..."` is the exception: one wiring issue names the inherited modules it lacks, leaving out those that are turned off.
- **A module outside the engine** states the engine version it was written for, in `engine_version` of its `module.json`. A module written for another breaking version still loads, with a wiring issue that names both versions. Once the module is updated by what the changelog says, set its `engine_version` to the engine's. A version with the same breaking number needs no such change.

## The doctor

The doctor checks that a profile is set up and wired correctly on this machine, one point at a time. In a session, start the skill `doctor`. Outside one:

```
python3 "<engine>/engine.py" run --profile <profile folder> engine:modules/authoring content/skills/doctor/scripts/doctor.py [--repair]
```

It prints one line per point, and a failing point's sentence names the repair. With `--repair`, it makes the profile ready again where that mends a failing point, then checks again. `modules/authoring/docs/doctor.md` gives the points and the repair.

## Unwiring

Unwiring takes back what wiring wrote, for one profile, for one of its brands, or for every known profile:

```
python3 "<engine>/engine.py" unwire --profile <profile folder> [--brand <brand>]
python3 "<engine>/engine.py" unwire --all
```

It removes the files that the wiring's log of each wired folder names, those of the profile's projects included, and the launchers. A file in a wired folder that the wiring did not write stays, and so does a launcher that changed since it was written, with a line that says so. `--all` also takes back the change to the machine that `setup` made (`profiles.md`, *The change to the machine*): the block in the startup file, and the file itself when `setup` created it and nothing else is in it, or on Windows the path entry, each variable that still holds what was written, and the block in each profile script of PowerShell. A value that a variable had before is not restored. After `--all`, the engine's `.local/` holds only the list of known profiles. `setup` or `register` makes the profiles ready again (`profiles.md`).

A line that you added by hand, for the path or for a desktop app, is yours to remove.

`unwire` prints one line per removed path, and exits with `FAILURE_EXIT_CODE` of `baseline/features/entry/script_output.py` when the call is refused or a wiring issue is left.

## Moving and removing

- **Removing a profile:** unwire it, then delete its folder, with the `.local/env.json` in it. Its entry in the known profiles is removed at the next read of the list, and so are the launchers of a profile whose folder is gone.
- **Moving a profile:** unwire it, move its folder, then run `register` on the new folder. Its launchers hold the profile's path, so they are written again.
- **Moving the engine or the process folder:** move it, then run `setup` on the process folder again, from the new place. It writes the launchers and the wired folders with the new paths, updates the change to the machine, and fills in anew each env that stands for the process folder. Then open a new terminal. With several process folders, run it on each. A value that names a moved folder by its old path, in a machine file or an env file, is yours to change. A project's `.profile/` that moved, and a profile outside every process folder, is made known again with `register`.
