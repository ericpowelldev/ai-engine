# The wired folder

`baseline/features/wired_folder/` places a wired folder, writes it through one writer, logs what was written, and unwires it. The engine's `docs/wiring.md` gives the writer as a connector uses it, the measured loads, the files that the baseline writes, and the option `outside_changes`.

## Where it is

`wired_folder_of` of `baseline/features/wired_folder/location.py` gives the wired folder of a run: `.local/wired/<brand>/` of the launched profile, or `.local/projects/<project key>/wired/<brand>/` with a project's profile laid over it. `project_key` of the same file makes the project key from the project's folder with `path_key` of `lib/names/names.py`. No wired folder sits inside another. `wired_folders_in` lists the wired folders of a profile, its own and its projects', for one brand or all.

## The writer

`Writer` of `baseline/features/wired_folder/writer.py` is the one way to write a wired file. A connector gets a `ConnectorWriter`, which writes in the name of its module and connector, and can give a value of plain JSON data that the log keeps with the file. Every write is kept in memory, and the last write of a path wins. When the run ends, `finish`:

1. reports each file that belongs to the architect and each path that two writers wrote.
2. writes the wiring's log, listing this run's files with every other file of the previous log, so a run that stops part of the way leaves a log of every file on disk.
3. writes each kept file whose text differs from the disk, whole.
4. removes each file of the previous log that this run neither wrote nor kept, with the folders it leaves empty.
5. writes the wiring's log again, with this run's files and its wiring issues.

A dry run writes nothing, not even a log, and still lists every change: `create`, `update`, or `remove`, with its path.

The places file (`places_of` and `write_places` of `baseline/features/wired_folder/places.py`) and the launch facts go through the same writer, logged under the module name `baseline`. The writer writes the wiring's log itself, and the log lists no entry for itself.

### The rules that protect

- **Only inside the wired folder.** `resolve_target` of `baseline/features/wired_folder/target.py` resolves a path's parent folder and keeps it inside the wired folder, and never follows the last name, so a link is the target itself. A path that leads outside, a path that is no file's, and the path of the wiring's log raise `OutsideWiredFolderError`. A path with a NUL byte raises `ValueError`.
- **Never over a file that the wiring did not write.** A file or a link at a path that the previous log does not list, and that carries no mark, belongs to the architect.

### The mark

`baseline/features/wired_folder/mark.py` adds the mark: a sentence that starts with `MARK_OPENING`, names the module and the connector, and asks that the file not be edited. It is a `#` comment in a file whose suffix is in `HASH_COMMENT_SUFFIXES`, and an HTML comment in a file whose suffix is in `HTML_COMMENT_SUFFIXES`. It goes first, after a `#!` line, or after the frontmatter of a markdown file. A file of another format gets no mark. `has_mark` tells whether a text carries it.

### Measured loads

A wrong `Load` raises `ValueError`. `measured_loads` gives one `MeasuredLoad` per stated load of the kept files, in path order and then in the order each write states them.

## Changes from outside

`baseline/features/outside_changes/` compares the wired folder with the previous wiring's log, before anything is written:

- Each logged file that has a fingerprint is compared with the file on disk: a different one is `changed`, and a missing one is `removed`.
- Each top-level folder of the wired folder that holds a logged file is walked whole, and a file that the log does not list is `added`. The root is never walked.
- A leftover temporary file of a whole write is never compared, and a wired folder with no previous log has no change.

A claim out of its form is a wiring issue and claims nothing. The reported changes are also handed together as one part of the orientation report.

## The wiring's log

`baseline/features/wired_folder/log.py` reads and writes the wiring's log (`WIRING_LOG_PATH` of `baseline/file_names.py`), in the folder `engine/` of each wired folder:

```json
{
  "brand": "<brand>",
  "profile": "<launched profile's name>",
  "project_profile": "<project's profile's name, or null>",
  "project_profile_folder": "<project's profile's folder, or null>",
  "files": [{"path": "<path>", "module": "<module key>", "connector": "<connector>", "sha256": "<fingerprint of the text written>", "value": "<the value kept with the file, when it has one>"}],
  "issues": [{"source": "<source>", "message": "<message>"}],
  "unapplied_amendments": ["<file>: the part <part> of <target>"]
}
```

`brand` lets a script start from the wired folder alone (`scripts.md`, *`run`*). `read_log` gives None for a log that is missing or unusable.

**Carrying forward.** When a module's connectors file fails to load, every file that the previous log lists for that module is carried into this run's log, so those files stay on disk and stay listed. When one connector raises, the same is done for that connector alone. A file that this run writes again is this run's.

## Unwiring

`unwire_folder` of `baseline/features/wired_folder/unwire.py` unwires one wired folder from its log. It removes each logged file or link that lies inside the folder, a link and never the file it points to, then the log, then each folder left empty, inside the profile's `.local/`. A path that leads outside the folder, or that cannot be removed, is a wiring issue and is left alone. A log that cannot be read is left alone with its folder. Every file that no log lists stays as it is.
