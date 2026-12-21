# content-outside-changes

Changes made to wired files from outside. An outside change is a change to a wired folder that the wiring did not make (a wired file edited or removed by hand, or a file added beside the wired files), and each wiring compares the wired folder with the previous wiring's log and reports each such change, so that it can be moved into the module it belongs in.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `compare` | `true` |
| `ignore` | `[]` |

<!-- /generated -->

- `compare`: whether the wired folder is compared at all.
- `ignore`: shell patterns matched against each path relative to the wired folder, where `*` also matches across folders. A change whose path matches one is left out.

The module reads the claims of any module, in the form `outside_changes_claim`, and leaves the claimed places out of its report. It claims no place itself.

`docs/` holds one document per concept.
