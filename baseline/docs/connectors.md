# A wiring run

`wire_profile` of `baseline/features/wiring/wire_profile.py` wires one profile for one brand, and the scripts `wire`, `launch`, `register`, `create-profile`, `create-launchers`, and `setup` all call it. The engine's `docs/wiring.md` gives what a module's wiring code is written against: the connectors files, the phases, the context, the handoffs, and the amendments.

## The order of a run

1. Resolve the profile, with a project's profile laid over it (`profiles.md`). A brand that cannot name a wired folder, or an unusable version file of the engine, raises `ValueError`, and nothing is written.
2. Open the writer of the wired folder (`wired-folder.md`), load the wiring of every loaded module, gather and route the content (`content.md`), and order the content steps.
3. Run the phase hand.
4. Collect the texts of the session, and run the content steps (`content.md`).
5. Run the phases read, write, last, and measure.
6. Read the launch facts, and write the places file and the launch facts file.
7. Write the files and the wiring's log.

## Loading the wiring

`load_wiring` of `baseline/features/wiring/wiring_load.py` takes each loaded module in load order, and in each the features that are on, in the order of its `module.json`: for each, the `shared` file and then the brand's. A missing file is no issue. `brand_problem` refuses `shared` as a brand, and a name of the wrong form.

- **Packages:** each module's folder is a package of its own, named from its module key, so the files of two modules never clash (`baseline/features/modules/module_code.py`). Connectors files, validators, and scripts are all loaded in it, which is what makes relative imports work. A test imports a file with `import_module_file(path)`.
- **Skipped with an issue:** a list that is no list, an item of a phase that is no function, an item of `CONTENT_STEPS` that is neither a function nor a pair of a known stage and a function, and an item of `AMENDMENTS` that is no pair of a text and a function.
- **Brands:** `known_brands_of` gives the names of the `wiring/<brand>/` folders of the features that are on, the brands that an entry's routing fields may name.

## The context

The context of a connector is a `SessionContext` of `baseline/features/wiring/session_context.py`, whose `handoffs`, `amender`, and `writer` act in the name of its module. The facts of the run that it shares, a `SessionFacts`, are the `context` of every content step.

## The launch facts

The engine's `docs/brands.md` gives their form. `baseline/features/launching/launch_facts.py` reads them, handed under `LAUNCH_FACTS_HANDOFF`. A value of another key, or of the wrong form, is a wiring issue and is not used. The last usable value wins, and launch facts handed by more than one module are a warning. The usable value is written into the wired folder as `LAUNCH_FACTS_PATH` of `baseline/file_names.py`.

## The places file

`baseline/features/wired_folder/places.py` writes and reads the places file (`PLACES_PATH` of `baseline/file_names.py`), whose keys the engine's `docs/wiring.md` gives. `read_places` raises `PlacesError` for a file that is missing or not in this form.

## Wiring issues

One `Issues` of `baseline/features/issues/issues.py` goes through a whole run: reading the profile, gathering, the phases, the content steps, and the writer. It is an ordered list of `Issue`, each kept once:

| Member | What it does |
|---|---|
| `add(source, message)` | Records an issue. Any value is taken and shown as text, so adding never raises |
| `extend(other)` | Records every issue of another list, in its order |
| `as_dicts()` | Gives the issues as objects with `source` and `message`, the form of the wiring's log |

The baseline's own sources follow the forms of the engine's `docs/wiring.md`, *Wiring issues*. `module_text` of the same file gives the text of a module, its folder with its label, and `module_texts` that of a list of modules.
