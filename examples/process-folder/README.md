# The process folder

An example of a process folder: a folder that holds an architect's own profiles and modules, here filled in for a community seed library. The engine requires no such folder and never looks for one. It can sit anywhere on a machine, and is shared like any folder of files.

- `profiles/` holds one folder per profile of the example.
- `modules/` holds one folder per module of the example.
- `.gitignore` keeps each profile's `.local/` out of version control, since the engine writes this machine's files there.

## What it shows

- `seed-swap` introduces `seed-library` in its `load-order.json` by a path relative to that file, and turns off `project-atlas`, a module of the engine's own profile. The same load order sets the option `label_style` of `seed-library` and an option of `session-hang-check`, each in the `options` of the module's entry. Its `envs.json` sets the env that the library's instructions fill, and names `SEED_LIBRARY_TOKEN` in `secret_envs`: a secret env's value goes in the profile's `.local/envs.json` or comes from the environment, and never reaches a wired folder.
- `spring-swap` extends `seed-swap` by a path, so it loads everything that `seed-swap` loads with its settings, introduces `swap-organizer` after `content-type-instructions` (`after`), removes the stock module `engine-study` from the list (`remove`), and sets the option `default_flow` of the flows to the flow that module brings.
- `seed-library` brings content of five content-types (`instructions`, `glossary`, `activities`, `guides`, and `checks`), a content-type of its own, `varieties`, with a validator, two items, a test of the validator, and the option `limits`, loaded on demand, a procedure that only the architect starts (`started_by`; the instructions and the procedure each hold `when` stretches on its option `label_style`), two scripts (one of them, `status`, with a `{brand}` path to `wiring/<brand>/status.py`), an agent settings document in `wiring/<brand>/settings.json`, the tests of its scripts and its check, the items of an audit in `audit/items.json`, and a document in `docs/`, which holds one document per concept.
- `swap-organizer` brings content of three content-types (`glossary`, `flows`, and `amendments`), a script `tables`, and connectors in `wiring/shared/` that hand a part for the orientation report and a part for the status line whose command runs that script, and write the module's own file `tables.json` into the wired folder. A test runs the connectors on a test context. Its amendment adds a step to the part `Checks` of the guide that `seed-library` brings, which becomes a procedure of the same name.

Together the two modules show each content-type that a stock module handles, a content-type of a module's own, and an agent settings document.

## Using it

1. Copy the folder to where the architect keeps their own files.
2. Add the brand of the agent the architect uses to `brands` in each profile's `profile.json`. The brands the engine wires for are its modules named `agent-<brand>`.
3. Run `python3 "<engine>/engine.py" register <the copied folder>`. It adds every profile under the folder to the known profiles, wires each for its brands, and writes its launchers. When the folder of the launchers is not on `PATH` yet, it prints the line that puts it there, and the architect adds that line once to the shell's startup file.
4. Open a new terminal, and start the launcher `<brand>-<profile name>` in any folder.

A new profile of the folder is created with `python3 "<engine>/engine.py" create-profile --folder <the copied folder>/profiles/<name> --brand <brand> --name <name>`, and a new module with `python3 "<engine>/engine.py" create-module --folder <the copied folder>/modules/<name> --profile <profile folder> --name <name>`.
