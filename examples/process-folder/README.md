# The process folder

An example of a process folder: a folder that holds an architect's own profiles and modules, here filled in for a community seed library. The engine requires no such folder and never looks for one. It can sit anywhere on a machine, and is shared like any folder of files.

- `profiles/` holds one folder per profile of the example.
- `modules/` holds one folder per module of the example.
- `.gitignore` keeps each profile's `.local/` out of version control, since this machine's envs and the engine's files are there.

## What it shows

- `seed-swap` names `seed-library` in `modules` by a path relative to the profile's folder, adds it to the inherited order with `"..."`, and turns off `engine-atlas`, a module of the engine's own profile. Its `configuration` sets the option `label_style` of `seed-library` and an option of `engine-workers`. The library's instructions fill the env `SEED_LIBRARY_SITE`, which the module lists in `envs`: each machine states its value in the profile's `.local/env.json`, and a secret's value goes there too or comes from the environment, and never reaches a wired folder.
- `spring-swap` extends `seed-swap` by a path, so it loads everything that `seed-swap` loads with its settings. It adds `swap-organizer`, sets the option `default_flow` of `engine-flows` to the flow that module brings, switches off the feature `study` of `engine-authoring`, and leaves out the stock module `engine-usage`.
- `seed-library` brings content of the content-types `instructions`, `glossary`, `activities` (rules and gotchas, each with its `metadata`), `skills` (one of them only the architect starts, with a script of its own), and `checks`, a content-type of its own, `varieties`, with a validator, two documents, and the connector that hands each as a skill, two features, `when` stretches on its option `label_style`, a script with a `{brand}` path, an agent settings document in `content/settings/<brand>.json`, the tests of its code, the items of an audit in `audit/items.json`, and a document in `docs/`, which holds one document per concept.
- `swap-organizer` brings content of the content-types `glossary`, `flows` (with a skill inside the flow), and `amendments`, and two features: `reminder` hands a part for the orientation report, and `tables` has a script `tables`, hands a part for the status line whose command runs that script, and writes the module's own file `tables.json` into the wired folder. Tests run the connectors on a test context. Its amendment adds a step to the part `Checks` of the skill that `seed-library` brings.

Together the two modules show each content-type that a stock module handles, a content-type of a module's own, and an agent settings document.

## Using it

1. Copy the folder to where the architect keeps their own files.
2. Run `python3 "<engine>/engine.py" register <the copied folder>`. It adds every profile under the folder to the known profiles, wires each for the brand of each agent module it loads, writes its launchers, and adds to each `.local/env.json` the names of the envs that are not stated, printing each one that is not set. When the folder of the launchers is not on `PATH` yet, it prints the line that puts it there, and the architect adds that line once to the shell's startup file.
3. Open a new terminal, and start the launcher `<brand>-<profile name>` in any folder.

A new profile of the folder is created with `python3 "<engine>/engine.py" create-profile --folder <the copied folder>/profiles/<name> --name <name>`, and a new module with `python3 "<engine>/engine.py" create-module --folder <the copied folder>/modules/<name> --profile <profile folder> --name <name>`.
