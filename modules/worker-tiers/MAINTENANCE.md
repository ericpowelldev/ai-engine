# Maintaining worker-tiers

## Tests

Run each `test_*.py` file under `__tests__/` alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

The test of each brand's wiring wires a temporary profile that loads this module, the fixture module of that brand's `__fixtures__/wiring/<brand>/`, which hands parts for a worker, and that brand's agent module, in a temporary engine root and a temporary home. It lists the issues of that wiring exactly, and reads the written definition files and the always-on text.

## Generated files

The definition file of each tier's worker and of the explorer, written in the wired folder by each brand's wiring.

## Forms that others rely on

- The handed form `worker_part`, which this module reads: any module hands a part for a worker with its content-type.
- The handed form `always_on_text`, under which the guidance goes to a brand's wiring.
- The tiers' names of the engine's library, by which this module's options and any other module's options name a tier.
- The name of each worker's definition, which a brand's wiring states, and by which a session starts a worker.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. The settings that name other modules' content-types belong in a profile's settings, never in this module's defaults.
