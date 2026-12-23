# Updating the engine

The script `pull` is the engine's one use of git. It moves the engine's folder to the newest stable version of its remote `origin`:

```
engine.py run engine:modules/authoring pull [<engine folder>]
```

It works on the folder that the argument names, else on the engine's root, which is the folder that the variable `ENGINE_ROOT_VARIABLE` of `baseline/features/launching/variables.py` names, else the engine that the script runs in.

## Versions and tags

The engine's version is in `version.json` (`docs/upkeep.md`). A release is a git tag `v<breaking>.<added>.<fixed>`, and that tag is a stable version. A tag of any other form is not a version to the script and is passed over.

Versions compare by their numbers, the breaking number first, then the added number, then the fixed number, so `1.10.0` is newer than `1.9.3`.

## The steps

In this order, each stopping the pull with nothing changed when it fails:

1. The folder is the top of a git repository.
2. No tracked file has an uncommitted change. Files that git does not track are not looked at.
3. The version file reads as a version.
4. `git fetch --tags origin` brings the remote's tags.
5. At least one tag is a stable version, and the newest of them is taken.
6. When that version is newer than the version file's, `git checkout` moves the folder to its tag. When it is not, nothing is checked out.

The checkout leaves the folder at the tag itself, with no branch checked out. A later pull moves it on the same way.

Each git command runs in the engine's folder with git's prompts turned off and standard input closed, so a remote that asks for a password fails the step in place of waiting. A command that does not finish within `GIT_TIMEOUT_SECONDS` of `features/update/scripts/pull.py` fails its step.

## What it prints

- A pull that moved: the old and the new version, and when the breaking number changed, a second line that points to the engine's `changelog.md`, which names what profiles and modules need for that version.
- A pull with nothing newer: the version the engine stays at.
- A refusal: the reason, on standard error, and the exit code `USAGE_EXIT_CODE` of `baseline/features/entry/script_output.py`.

A pull changes the engine's files only. A launcher wires its profile at every start, so the next start of a launcher is on the version pulled.
