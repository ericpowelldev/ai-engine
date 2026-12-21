# The wired folder

A wired folder is the folder an agent is pointed to: everything that a wiring run writes for one profile and one brand. `baseline/wired_folder/` places it, writes it through one writer with the rules that protect, logs what was written, and unwires it.

## Where it is

`wired_folder_of` of `baseline/wired_folder/location.py` gives the wired folder of a run. A profile launched alone is wired into its own:

```
<launched profile>/.local/wired/<brand>/
```

A profile launched with a project's profile laid over it is wired into the project's:

```
<launched profile>/.local/projects/<project key>/wired/<brand>/
```

The project key (`project_key` of the same file) is made from the project's folder by `path_key` of `lib/names/names.py`, so two projects never share a wired folder, whatever their profiles are named. No wired folder sits inside another, and nothing is written into a project. `wired_folders_in` lists the wired folders of a profile, its own and its projects', for one brand or all.

Every wired folder holds an ignore file (`IGNORE_FILE_NAME` of `baseline/file_names.py`) that ignores everything in it.

## Places by module key

A module is placed by its module key (`profiles.md`), never by its label:

- Its files in a wired folder are under `<wired folder>/<module key>/`.
- Its data folder is `<launched profile>/.local/modules/<module key>/`.
- The import package of its wiring is made from its key (`connectors.md`), so two folders never share one.

## The writer

`Writer` of `baseline/wired_folder/writer.py` is the one way to write a wired file. A connector gets it as `context.writer`, a `ConnectorWriter` that writes in the name of its module and connector:

| Member | What it is |
|---|---|
| `write(path, content, loads=None)` | Keeps a file for the end of the run, by its path relative to the wired folder, and gives True when its content differs from the disk. `loads` states the file's measured loads (below) |
| `wired_folder` | The wired folder, as an absolute path |
| `dry_run` | Whether the run only lists its changes |
| `previous_log` | A copy of the wiring's log that the folder held before this run, or None, so a connector can compare with the previous run |

Every write is kept in memory, and the last write of a path wins. When the run ends, `finish`:

1. reports each file that belongs to the architect and each path that two writers wrote.
2. writes the wiring's log, listing this run's files with every other file of the previous log, so a run that stops part of the way leaves a log of every file on disk.
3. writes each kept file whose text differs from the disk, whole.
4. removes each file of the previous log that this run neither wrote nor kept, with the folders it leaves empty.
5. writes the wiring's log again, with this run's files and its wiring issues.

A dry run writes nothing, removes nothing, and writes no log, and still lists every change it would make. Each change is `create`, `update`, or `remove`, with its path.

### The rules that protect

- **Only inside the wired folder.** `resolve_target` of `baseline/wired_folder/target.py` resolves a path's parent folder and keeps it inside the wired folder, and never follows the last name, so a link is the target itself. A path that leads outside, a path that is no file's, and the path of the wiring's log raise `OutsideWiredFolderError`. A path with a NUL byte raises `ValueError`.
- **Never over a file that the wiring did not write.** A file or a link at a path that the previous log does not list, and that carries no mark, belongs to the architect. It is left as it is, the write is dropped, and the run reports it.
- **Secrets withheld.** A connector receives the envs without the values of the secret ones (`connectors.md`), so no wired file holds a secret's value.
- **Two writers of one path.** When two modules or two connectors write one path, the later write is kept and the run reports both.

### The mark

`baseline/wired_folder/mark.py` adds one line to each written file whose format allows a comment: a sentence that starts with `MARK_OPENING`, names the module that wrote the file as its folder with its label (`module_text`, `issues.md`) and the connector, and asks that it not be edited. It is a `#` comment in a file whose suffix is in `HASH_COMMENT_SUFFIXES` or whose name is in `HASH_COMMENT_NAMES`, and an HTML comment in a file whose suffix is in `HTML_COMMENT_SUFFIXES`. It goes first, after a `#!` line, or after the frontmatter of a markdown file. A file of another format gets no mark. `has_mark` tells whether a text carries it.

### Measured loads

A load is a text that the agent carries. A write states its loads, so that the size of each is measured where it is written, and connectors of the last phase read them as `context.measured_loads`. A write states one `Load`, a list of them, or none:

| Field | What it is |
|---|---|
| `content_type` | The content-type the text comes from |
| `part` | `always_on`, `description`, or `body` (`LOAD_PARTS` of `baseline/wired_folder/writer.py`) |
| `module` | Optional: the module key of the module that brought the text, when another module wrote it. Without it, the writing module |
| `text` or `size` | Optional, one or neither: the text whose length is measured, or the size in characters. With neither, the whole written text is measured |
| `name` | Optional: the name of the item it measures, such as a procedure's or a piece's name, or the content-type of a piece of the always-on text |

A write with several loads states the text or the size of each. A wrong load raises `ValueError` in the connector, which is a wiring issue of that connector. `measured_loads` gives one `MeasuredLoad` per stated load of the kept files, in path order and then in the order each write states them: its file, its module, its content-type, its part, its size, and its name. So a procedure's description and body, and each piece of the always-on text, are measured apart, and each is counted to the module that brought it.

## The baseline's own files

Beside the files that connectors write, the baseline writes, through the same writer and logged under the module name `baseline`, the places file, `places.json`, and the launch facts, `launch-facts.json`, when a module handed usable ones (`connectors.md`). The writer writes the wiring's log itself, and the log lists no entry for itself.

## The wiring's log

`baseline/wired_folder/log.py` reads and writes the wiring's log, `wiring-log.json` (`WIRING_LOG_FILE_NAME` of `baseline/file_names.py`), at the root of each wired folder:

```json
{
  "brand": "<brand>",
  "profile": "<launched profile's name>",
  "project_profile": "<project's profile's name, or null>",
  "project_profile_folder": "<project's profile's folder, or null>",
  "files": [{"path": "<path>", "module": "<module key>", "connector": "<connector>", "sha256": "<fingerprint>"}],
  "issues": [{"source": "<source>", "message": "<message>"}]
}
```

- `files` lists each wired file by its path relative to the wired folder, with the module and the connector that wrote it, and `sha256`, the fingerprint of the text written.
- `issues` lists every wiring issue of the run.
- `brand` lets a script start from the wired folder alone: `engine.py run --wired` reads the brand from it (`scripts.md`).

`read_log` gives None for a log that is missing or unusable. A connector reads the previous run's log through its writer's `previous_log`.

**Carrying forward.** When a module's connectors file fails to load, every file that the previous log lists for that module is carried into this run's log, so those files stay on disk and stay listed. When one connector raises, the same is done for that connector alone. A file that this run writes again is this run's.

## Unwiring

`unwire_folder` of `baseline/wired_folder/unwire.py` unwires one wired folder from its log:

1. It removes each logged file or link that lies inside the folder. A link is removed, never the file it points to.
2. It removes the log, then each folder left empty, inside the profile's `.local/`.

A path that leads outside the folder, or that cannot be removed, is a wiring issue and is left alone. A log that cannot be read is left alone with its folder. Every file that no log lists stays as it is. `unwire_wired_folders` unwires every wired folder that `wired_folders_in` lists for a profile, for one brand or all. The script `unwire` calls them (`scripts.md`).
