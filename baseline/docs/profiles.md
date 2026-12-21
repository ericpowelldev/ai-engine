# Reading a profile

`baseline/profiles/` reads a profile into what a wiring needs: the chain of profiles, the load order, the loaded modules with their resolved settings, and the envs. It also keeps the engine's list of known profiles. The engine's `docs/profiles.md` and `docs/load-order-and-settings.md` give the files of a profile and their fields from an architect's side; this document gives how the code reads them.

## Resolving a profile

`resolve_profile_folder` of `baseline/profiles/resolve.py` is the one call that a script makes to read a profile. It takes the profile's folder, a project's profile folder or none, the engine's root, the home folder, and a list of issues. It raises `ProfileFolderError` when the folder holds no `profile.json` or the engine's version file is unusable. Everything else that is wrong is a wiring issue, and the profile is still resolved.

It gives a `ResolvedProfile`:

| Field | What it is |
|---|---|
| `profile` | The launched profile's `profile.json` as read |
| `chain` | Each profile of the chain, the engine's own profile first and the launched profile last |
| `project_profile` | The project's profile laid over it, or None |
| `entries` | The resolved load order, each entry with its `name`, `path`, `enabled`, and the file each of its fields comes from |
| `modules` | The modules that load, in load order |
| `skipped` | Each entry that does not load, with the file that decides it and the reason |
| `envs` | The envs, the file each value comes from, and the names of the secret ones |

Each loaded module is a `LoadedModule`: its entry name, its folder, its declaration (its `module.json` as read), its entry, its resolved settings, and the file each setting comes from. A module is known everywhere in a wiring by its entry name, the `name` of its entry in the load order.

## The chain

`read_chain` of `baseline/profiles/chain.py` follows `extends` from the launched profile to the engine's own profile, `STOCK_PROFILE_FOLDER` of `baseline/file_names.py`. A profile that cannot be read, or an `extends` back to a profile already in the chain, ends the chain there with a warning, and the engine's own profile still comes first. A project's profile is read alone: its `extends` is never followed while it is laid over a launched profile.

`read_profile_file` of `baseline/profiles/profile_file.py` reads one `profile.json`. A missing `name` is the folder's name, or for a `.profile/` folder the name of the folder that holds it. A part of the wrong form is a warning and is left out. A path in `extends`, or in a load order's `path`, is resolved by `resolve_path`: from the home folder for `~/`, as it is when absolute, else from the folder of the file that states it. Links stay as they are.

## The load order

`resolve_load_order` lays each profile's `load-order.json`, then its `.local/load-order.json`, over the list it inherits, from the engine's own profile to the launched one, and the project's profile last. `baseline/profiles/load_order.py` reads one file and lays it over the list:

- An entry with a name that the list lacks introduces a module. It needs a `path` to a folder with a `module.json`, and goes beside its `after` or `before` target, or to the end.
- An entry with a name that the list has changes only the fields it states.
- `remove: true` takes the entry out.
- `inherit: false` starts from an empty list. In any file after the engine's own profile, the entries of the engine's own profile that such a list lacks are named in one warning.
- A path that another entry already loads is skipped with a warning, since a module is unique by its folder, however each path reaches it.

`load_modules` then reads the `module.json` of each enabled entry (`baseline/modules/declaration.py`). An entry that is off, or whose `module.json` cannot be used, is skipped with its reason. A module written for another breaking version of the engine still loads, with a warning (`same_breaking` of `baseline/modules/engine_version.py`).

## Settings and envs

`read_settings_files` reads each profile's `module-config.json`, then its `.local/module-config.json`, along the chain from the engine's own profile, and the project's profile last. `resolve_settings` gives each loaded module its settings: the `options` of its `module.json` as the defaults, then each file's `modules.<entry name>` laid over them in order.

`lay_over` of `baseline/profiles/merge.py` is the one merge, used for settings and envs alike:

- An object joins an object key by key, at any depth.
- A list, an empty one too, and any other value replace what is there.
- `null`, an empty text, and an empty object never replace a value that is there.
- The file that each leaf comes from is kept, so a script can say where a setting comes from.

A setting that is no option of the module is a warning. Settings for an entry that does not load are a warning, except those that the engine's own profile states.

`resolve_envs` merges the `envs` of every file in order. `secret_envs` of every file, shared or local, are joined: a name that any file calls secret is secret. A `secret_envs` that is no list of texts makes every env secret, with a warning. A secret whose value a shared file states is a warning. The values of secret envs never reach a connector (`connectors.md`); a launch sets them for the session (`launching.md`).

## The known profiles

`baseline/profiles/known.py` keeps the engine's `.local/profiles.json` (`KNOWN_PROFILES_FILE_NAME` of `baseline/file_names.py`): the name and the absolute folder of each profile that this machine knows.

| Function | What it does |
|---|---|
| `read_known_profiles` | Reads every entry as stored and changes nothing. A missing list is empty, and an unusable one gives no profile and a line that says so. A module reads the known profiles with this function |
| `list_known_profiles` | Reads the list and removes each entry whose folder is gone, writing the list again with a line that names them |
| `add_known_profile` | Adds a profile by its folder. An entry with the same folder, however each path reaches it, is updated where it stands, so the order of the list stays; another folder goes last. An unusable list is left as it is, with a line |
| `is_known_folder` | Tells whether a folder is one of the known profiles' folders, through links too |

The same file has `read_record` and `write_record`, for the engine's `record.json`, the record of what was written outside the engine (`launching.md`).
