# engine-update

Pulling a new version of the engine into the engine's own folder. It is the engine's one use of git.

- `module.json` declares the module and its script.
- `utils/` holds the code of the module's script.
- `docs/` explains how a pull runs, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.

## Options

This module has no options.

## Scripts

| Script | What it does |
|---|---|
| `pull` | Fetches the tags of the remote `origin`, checks out the newest stable tag when it is newer than the engine's version file, and prints the old and the new version. A new breaking number points to the engine's changelog |

It starts through the engine's entry script, as `run.sh run <entry name> pull`, on the engine whose root `ENGINE_ROOT` names, else the engine the script runs in. A stable version is a tag `v<breaking>.<added>.<fixed>`.

The script refuses, with nothing changed, a folder that is not the top of a git repository, a folder with uncommitted changes to tracked files, an unusable version file, a remote that cannot be fetched, and a remote with no stable tag.
