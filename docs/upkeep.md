# Upkeep

An architect's upkeep of the engine on a machine: pulling a later engine version, checking a profile, seeing what is in effect, and taking back what the engine wrote.

A module's script is started through the engine's entry script by the path of its module's folder. In a session, the session sets the profile; outside a session, `--profile` names it:

```
python3 "<engine>/engine.py" run --profile <profile folder> <module path> <script> [arguments...]
```

The calls below give each stock module by its path in the `engine:` form, `engine:modules/<folder>`.

## A later engine version

The engine's version is in `version.json` at the engine's root, in three numbers: `<breaking>.<added>.<fixed>`. The stock module `engine-update` pulls a later version into the engine's folder:

```
python3 "<engine>/engine.py" run --profile <profile folder> engine:modules/engine-update pull
```

It fetches the tags of the remote `origin`, checks out the newest stable tag when it is newer than the engine's version, and prints the old and the new version. It changes nothing in a folder that is not the top of a git repository, in a folder with uncommitted changes to tracked files, or when the remote cannot be fetched or has no stable tag. The documents of `modules/engine-update/docs/` give the details.

A launcher wires its profile at every start, so the next start of any launcher is on the new version. What changed in each version is in `changelog.md` at the engine's root.

### What a breaking version means

A version with a new breaking number can change a form that profiles and modules rely on.

- **A profile** states no engine version. It builds on the engine's own profile, so it gets the stock modules of the new version, in their tested order, by itself. A load order with `"inherit": false` is the exception: it gets a warning that names the path of each stock module it lacks.
- **A module** states the engine version it was written for, in `engine_version` of its `module.json`. A module written for another breaking version still loads, with a wiring issue that names both versions. The changelog of the new version says what changed. Once the module is updated for it, its `engine_version` is set to the engine's version.

## The doctor

The stock module `profile-doctor` checks that a profile is set up and wired correctly on this machine, one point at a time:

```
python3 "<engine>/engine.py" run --profile <profile folder> engine:modules/profile-doctor doctor [--repair]
```

It prints one line per point, and a failing point's sentence names the repair. With `--repair`, it first makes the profile ready again where that mends a failing point. `modules/profile-doctor/docs/` gives the points and the repair.

## The stack

The stock module `session-stack` shows what is in effect for a profile as the engine resolves it: the chain of profiles, a project's profile laid over it, the modules in load order with their folders, the entries that do not load with the reason, each module's settings in effect with the file each value comes from, the envs with each secret hidden, and the issues of resolving. It writes nothing.

```
python3 "<engine>/engine.py" run --profile <profile folder> engine:modules/session-stack stack [--project-profile <folder>]
```

For the load order alone, `engine.py load-order` prints it with the file each field and each set option comes from (`load-order-and-settings.md`).

## Unwiring

Unwiring takes back what wiring wrote: the files that the wiring's log of each wired folder names, and what the engine's record lists. A file in a wired folder that the wiring did not write stays, and so does a launcher that changed since it was written, with a line that says so.

For one profile:

```
python3 "<engine>/engine.py" unwire --profile <profile folder> [--brand <brand>]
```

It removes the profile's wired folders and its launchers, only those of one brand when `--brand` names it.

For everything on this machine:

```
python3 "<engine>/engine.py" unwire --all
```

It removes the wired folders of every known profile and every launcher, so that the engine's `.local/` holds only the list of known profiles. `register` makes the profiles ready again (`profiles.md`).

A desktop line that the architect added (`profiles.md`, *The desktop setting*) is the architect's to remove.

`unwire` prints one line per removed path, and exits with `FAILURE_EXIT_CODE` of `baseline/scripts/script_output.py` when the call is refused or a wiring issue is left.

## Moving and removing

- **Removing a profile:** unwire it, then delete its folder. Its entry in the known profiles is removed at the next read of the list, and so are the launchers of a profile whose folder is gone.
- **Moving a profile:** unwire it, move its folder, then run `register` on the new folder. Its launchers hold the profile's path, so they are written again.
- **Moving the engine:** run `unwire --all`, move the engine's folder, then run `register` on each folder of profiles from the engine's new place. The launchers hold the engine's path, so they are written again. `register` also prints the line that puts the launcher folder's new place on the machine's path, which replaces the line added for the old place.
