# Maintaining the baseline

A path here is relative to the engine's folder.

## Tests

The tests of the baseline sit at its top: `baseline/__tests__/features/<topic>/` holds the tests of the folder of code of that topic, and `baseline/__fixtures__/features/<topic>/` their fixtures, so both mirror the baseline's folders. The tests of `baseline/file_names.py` and the helpers sit in `baseline/__tests__/` itself. Run a test file, or every test of the engine at once, by the commands and the time limits of the engine's `MAINTENANCE.md`.

The helpers that the engine's tests share are in `baseline/__tests__/engine_test_helpers.py`: writing files and programs, a temporary engine root of links to the real engine's parts (`link_engine_parts`), a stand-in that refuses the Windows shell, and a wiring run of a temporary profile that loads given modules. `baseline/__tests__/features/entry/scripts/temporary_engine_case.py` is the test case of the scripts: a temporary engine root with a fixture module that hands launch facts, a temporary home, and a temporary folder of programs as the whole path. `temporary_git.py` beside it makes real git repositories that read no configuration of the machine. The root tests and the tests of every module use the helpers, so they stay in the baseline's test folder.

## Names that modules rely on

Modules import these names, so a change to one breaks the modules that use it:

- **`baseline/file_names.py`:** the names of a profile's files and of the folders of its `.local/`, the files that a wiring leaves in a wired folder, the folders of a project's own profile and module, `MODULE_FILE_NAME`, `ENGINE_VERSION_FILE_NAME`, the engine's folders, the files of the engine's own `.local/`, and `ENGINE_ROOT` and `STOCK_PROFILE_FOLDER`.
- **`baseline/features/launching/variables.py`:** the names of the variables of a session (`baseline/docs/launching.md`).
- **`baseline/features/entry/script_output.py`:** the exit codes and `say`. **`baseline/features/entry/script_session.py`:** how a script reads its session (`docs/modules.md`, *What a script gets*).
- **The words of `engine.py`** and the arguments of each script (`baseline/docs/scripts.md`), which launchers, wired files, and modules' texts call.
- **The functions that modules call:** among them `wire_profile`, `resolve_profile_folder`, `read_known_profiles`, `ready_profile`, `create_module`, `create_project_profile`, `read_places`, `read_log`, `has_mark`, `load_validator` and `run_validator`, and the types `Issues`, `Entry`, `Load`, and `SessionTexts`. A search of `modules/` for `from baseline` lists every one in use.

## Generated files

No file in `baseline/` is generated. What a wiring writes into a wired folder is in `baseline/docs/wired-folder.md`.

## Forms that others rely on

The baseline defines these forms:

- **The launch facts,** handed by a brand's wiring under `launch_facts` (`docs/brands.md`).
- **A connector's context and the texts of the session** in the write phase (`docs/wiring.md`).
- **The lists of a connectors file:** the phase lists, `AMENDMENTS`, and `CONTENT_STEPS` (`docs/wiring.md`).
- **A validator's** `validate(path, limits)` and the entries it gives (`docs/modules.md`).
- **A content step's** function and its `TextFacts` (`docs/wiring.md`).
- **The placeholders and markers** of a text (`docs/content.md`).
- **A load** that a write states, and a measured load (`docs/wiring.md`).
- **The places file and the wiring's log** of a wired folder (`docs/wiring.md`, `baseline/docs/wired-folder.md`).

The forms that modules hand each other are in `lib/forms/`, and the baseline collects two of them as the texts of a session: `skill` and `always_on_text`.

## The engine's maintenance

The baseline is audited as a module, with the items in `audit/items.json`. `modules/maintenance/docs/version-forms.md` says which of its forms are recorded with the engine's version, and what a change of one needs.

## The rules that protect

Each rule of `docs/principles.md`, *Where rules protect*, stays, and a change keeps it. The code of each: the writer (`baseline/docs/wired-folder.md`), the envs of a connector (`baseline/docs/connectors.md`), the runner (`baseline/docs/scripts.md`), and the launchers (`baseline/docs/launching.md`).

## Agent-agnostic

The baseline names no brand of agent and no stock module, and uses no word of one brand's product. What a brand needs reaches the baseline only in a form that names no brand, such as the launch facts. The audit `brand_words` judges `baseline/` whole, in `__tests__/test_principles.py` (the engine's `MAINTENANCE.md`, section *Auditing*).
