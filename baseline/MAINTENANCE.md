# Maintaining the baseline

A path here is relative to the engine's folder.

## Tests

Each folder of code has its tests in `__tests__/` beside it, and `baseline/__tests__/` has the tests of `baseline/file_names.py`. Run each `test_*.py` file alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

The helpers that the engine's tests share are in `baseline/__tests__/engine_test_helpers.py`: writing files and programs, a temporary engine root of links to the real engine's parts (`link_engine_parts`), a stand-in that refuses the Windows shell, and a wiring run of a temporary profile that loads given modules. `baseline/scripts/__tests__/temporary_engine_case.py` is the test case of the scripts: a temporary engine root with a fixture module that hands launch facts, a temporary home, and a temporary folder of programs as the whole path.

A test that wires or launches uses a temporary home, a temporary engine root, and only a fake program on its path. No test writes the real home folder, a real shell startup file, or the engine's real `.local/`, and no test finds or starts a real agent.

## Names that modules rely on

Modules import these names, so a change to one breaks the modules that use it:

- **`baseline/file_names.py`:** the names of a profile's files and of the folders of its `.local/`, the files that a wiring leaves in a wired folder, the folders of a project's own profile and module, `MODULE_FILE_NAME`, `ENGINE_VERSION_FILE_NAME`, the engine's folders, the files of the engine's own `.local/`, and `ENGINE_ROOT`, `STOCK_PROFILE_FOLDER`, and `ENGINE_LOCAL_FOLDER`.
- **`baseline/launching/variables.py`:** the names of the variables of a session (`baseline/docs/launching.md`).
- **`baseline/scripts/script_output.py`:** the exit codes and `say`. **`baseline/scripts/script_session.py`:** how a script reads its session (`baseline/docs/scripts.md`).
- **The words of `run.sh`** and the arguments of each script (`baseline/docs/scripts.md`), which launchers, wired files, and modules' texts call.
- **The functions that modules call:** among them `wire_profile`, `resolve_profile_folder`, `read_known_profiles`, `ready_profile`, `create_module`, `create_project_profile`, `read_places`, `read_log`, `has_mark`, `load_validator` and `run_validator`, and the types `Issues`, `Entry`, `Load`, and `Contributions`. A search of `modules/` for `from baseline` lists every one in use.

## Forms that modules hand or read

The baseline defines these forms, each described in `baseline/docs/`:

- **The launch facts,** handed by a brand's wiring under `launch_facts` (`connectors.md`).
- **A connector's context and the contributions** of the write phase (`connectors.md`).
- **The lists of a connectors file:** the phase lists, `AMENDMENTS`, and `CONTENT_STEPS` (`connectors.md`).
- **A validator's** `validate(path, limits)` and the entries it gives (`content.md`).
- **A content step's** function and its `TextFacts` (`content.md`).
- **A procedure document** in a module's `procedures/` (`content.md`).
- **A load** that a write states, and a measured load (`wired-folder.md`).
- **The places file and the wiring's log** of a wired folder (`connectors.md`, `wired-folder.md`).

The forms that modules hand each other are in `lib/forms/`, and the baseline reads three of them as contributions: `procedure`, `on_demand_piece`, and `always_on_text`.

## The rules that protect

The baseline gives warnings in place of rules, except where a rule protects an architect's files, a secret, or a live session. These rules stay, and a change keeps each:

- A wiring writes only inside its wired folder, and never over a file that the wiring did not write (`baseline/docs/wired-folder.md`).
- A secret env's value never reaches a connector, so no wired file holds it (`baseline/docs/connectors.md`).
- A module's script starts only from inside its module's folder (`baseline/docs/scripts.md`).
- The names that build paths, of a brand, a profile, and a created module, are lowercase letters and digits joined by single hyphens.
- A launcher never shadows a program of the machine, and never writes over a file that the record does not list (`baseline/docs/launching.md`).
- Everything written outside the engine is recorded, and unwiring takes back exactly what was written (`baseline/docs/launching.md`).

## Agent-agnostic

The baseline names no brand of agent and no stock module, and uses no word of one brand's product. What a brand needs reaches the baseline only in a neutral form, such as the launch facts. The engine's sweep, `__tests__/test_engine_is_neutral.py`, scans `baseline/` whole.
