# Maintaining workers

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says. `__tests__/` and `__fixtures__/` follow the folders of the module.

- The tests of the limits check their options, rules, and checks over a settings file in a temporary folder, with a fixture transcript reader. `limits_test_case.py` holds the helpers that they share.
- The test of the hang check's watcher runs it in the test's process with a fake clock, over fixture transcripts that a small fixture reader of the neutral model reads. The test of how a task is judged runs its functions on files in a temporary folder, whose last write it sets.
- `__tests__/test_audit_briefs.py` at the engine's root runs the two briefs of `modules/maintenance/docs/audit-run.md` through the check of a brief, so a change of either file can fail it.
- The test of a brand's wiring of the tiers and the limits wires a temporary profile that loads this module, a fixture module that hands parts for a worker, and the brand's agent module. It reads the written files and runs the handed commands through the entry script on a fixture transcript.
- The test of a brand's wiring of the hang check wires a temporary profile, runs the command of the agent's event through the entry script with waits short enough to wake within a second, and checks how the event's input becomes the neutral event.

## Generated files

The table of options in `README.md` is generated from `module.json`. In a wired folder:

- The definition file of each tier's worker and of the explorer.
- The settings file of the limits, at the path that `features/limits/limit_settings.py` names, which only the limit scripts read. Without a transcript reader, it is written only while the check of a brief is on, and names no reader.
- The settings file of the hang check, which only its watcher reads.

In the session's folder, the limits keep the highest step of the soft token limit noted for each worker, and the watcher keeps its state.

## Forms that others rely on

- The handed form `worker_part`, which the tiers read: any module hands a part for a worker with its content-type.
- The handed form `always_on_text`, under which the guidance goes to a brand's wiring.
- The handed form `transcript_reader`, which the limits and the hang check read. Without one, neither the turn limit, the soft token limit, nor the hang check is wired. The guard and the check of a brief need none.
- The tiers' names of the engine's library, by which a module's options name a tier, and by which a worker's type names its tier as its last part after a hyphen.
- The name of each worker's definition, by which a session starts a worker.
- The wake adapter of a brand, under the handoff that the brand's wiring documents name.
- The entries of the settings file that each brand's wiring hands.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. A new brand gets a folder `wiring/<brand>/` in each feature, with the worker definitions, what runs the limits at a call of a tool with their scripts at the paths that the scripts of `module.json` name, and the watcher file of the hang check.
