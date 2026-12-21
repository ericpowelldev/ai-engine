# content-outside-changes

Changes made to wired files from outside. An outside change is a change to a wired folder that the wiring did not make: a wired file edited or removed by hand, or a file added beside the wired files. Each wiring compares the wired folder with the previous wiring's log and reports each change, so that it can be moved into the module it belongs in.

- `module.json` declares the module and its options.
- `wiring/shared/` holds the connector of the read phase that compares and reports.
- `wiring/<brand>/`, for each brand that has one, claims the places where that brand's agent writes files by itself inside a wired folder, and its `README.md` names those places.
- `docs/` explains what is compared, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

The defaults are in `module.json`.

| Option | What it does |
|---|---|
| `compare` | Whether the wired folder is compared at all, true or false |
| `ignore` | Shell patterns matched against each path relative to the wired folder, where `*` also matches across folders. A change whose path matches one is left out |

## Forms handed and read

### Claims

A module that leaves the changes of some files to itself hands, in the hand phase, a claim of each file or place in the form `outside_changes_claim`. A change that a claim covers is never reported. A handed claim that is not in the form is a wiring issue and claims nothing.

### The report

In the read phase, each change that no claim covers becomes a wiring issue that names the file and the change, and for a changed or removed file, the module that the log names for it. All of them are handed together as one part for the orientation report, named `outside-changes`.

The writer then writes every wired file whose text differs from the disk, so a changed or removed wired file that its module still writes is written again. An added file stays where it is, and it is reported in each wiring until it is removed, claimed, or ignored.
