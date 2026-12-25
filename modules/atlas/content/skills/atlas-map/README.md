---
description: Read and change the map of an atlas's records, also of those stored outside it. Use when a record's place is unclear or a type of record moves.
feature: atlas
---

# Atlas map

## The atlas

{{INCLUDE:docs/working-in-an-atlas.md#The atlas}}

## The map

The map is the option `records` of the atlas module: one entry per type of record. The atlas sets it in its profile, `.profile/profile.json`, under `records` in the `options` of the atlas module's `configuration`. The settings of the profiles merge object by object, so name only the types that the atlas stores differently, and in each of them only the keys that differ: every other value comes from the profiles below.

The table *What goes where* in the atlas's `README.md` says what each type holds.

An entry has a `store`:

- `local`: the record is kept in the atlas, at the entry's `path`.
- `outside`: the record is kept elsewhere. `where` says where, `form` says how it is stored there, and `tooling` names the script that reaches it, as `{"module": <path>, "script": <script name>}`: the folder of a module, its path resolved from the atlas's `.profile/` folder, and a script that the module's `module.json` names, such as one of the atlas's own module. Read `where` and `form` when you need such a record.

The actions `task`, `status`, and `show` work on the type `tasks`, and `log` on the type `log`. When one of these types is stored outside, the script hands the action to its tooling, with the same action and arguments and the atlas's folder in `--atlas`, and prints the tooling's result. When the entry has no tooling, or the tooling lacks the action, the script says so and stops: tell the architect, and do not do the action by hand.

After a change to the map, change the table *What goes where* to match, then run `{{SCRIPT:atlas}} verify`. It checks each entry, each tooling, and the structure of the atlas.
