# The process folder

An example of the one folder that holds an architect's own profiles and modules, filled in for a community seed library. It can sit anywhere on a machine, and is shared like any folder of files.

- `profiles/` holds one folder per profile of the example.
- `modules/` holds one folder per module of the example.
- `.gitignore` keeps each profile's `.local/` out of version control, since the engine writes this machine's files there.

## What it shows

- `seed-swap` introduces `seed-library` in its `load-order.json` by a path relative to that file, and turns off `project-atlas`, a module of the engine's own profile. Its `module-config.json` sets an option of `seed-library`, an option of `session-hang-check`, and the env that the library's instructions fill.
- `spring-swap` extends `seed-swap` by a path, so it loads everything that `seed-swap` loads with its settings, introduces `swap-organizer`, and sets the option `default_flow` of the flows to the flow that module brings.
- `seed-library` brings content of five content-types (`instructions`, `glossary`, `activities`, `guides`, and `checks`), a procedure (the instructions and the procedure each hold `when` stretches on its option `label_style`), a script, a settings document in `wiring/<brand>/settings.json`, and the tests of its script and its check.
- `swap-organizer` brings content of three content-types (`glossary`, `flows`, and `amendments`) and a connector in `wiring/shared/` that hands a part for the orientation report. Its amendment adds a step to the part `Checks` of the guide that `seed-library` brings, which becomes a procedure of the same name.

Together the two modules show each content-type that a stock module handles, and a settings document.

## Using it

1. Copy the folder to where the architect keeps their own files.
2. Add the brand of the agent the architect uses to `brands` in each profile's `profile.json`. The brands the engine wires for are its modules named `agent-<brand>`.
3. Run `"<engine>/baseline/scripts/run.sh" register <the copied folder>`. It adds every profile under the folder to the known profiles, wires each for its brands, and writes its launchers.
4. Open a new terminal, and start the launcher `<brand>-<profile name>` in any folder.

A new profile of the folder is created with `"<engine>/baseline/scripts/run.sh" create-profile --folder <the copied folder>/profiles/<name> --brand <brand>`, and a new module with `"<engine>/baseline/scripts/run.sh" create-module --folder <the copied folder>/modules/<name> --profile <profile folder>`.
