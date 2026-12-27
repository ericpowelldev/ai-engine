# Forms

## Handed

- **Skills:** `orient`, `wrap`, and `idle-wrap`, in `content/skills/`, handled by the module that handles that content-type.
- **`orientation_report_part`:** the feature `values` hands the script parts `values`, and `session notes`, which runs `notes show`.
- **`always_on_text`:** the feature `wrap` hands the text on where files go (`temporary-files.md`).
- **`worker_part`:** the feature `wrap` hands the same for workers, under the content-type `temporary-files`.
- **The brand's settings entries:** those that run an action at a session's start, at each prompt, and before a compaction.

## Read

- **`orientation_report_part`:** every part handed. A value that is not in the form is a wiring issue and is left out.
- **`instruction_files`:** each instruction file of a project, as `{"name": <file name>}`, which each brand's wiring of the feature `orientation` hands.
- **The transcript reader:** a place handed for the brand being wired, in the form of `lib/forms/transcript_reader.py`. When several are handed for the brand, the last one counts. The idle wrap's watcher needs one; the settings file of the wrap, `wrap.json`, names it when there is one.
- **The wake adapter:** the brand's wake adapter, which runs a watcher and wakes the session with the watcher's message. `features/idle_wrap/wiring/<brand>/README.md` says how it is found.

`lib/docs/watchers.md` states how a watcher uses the last two.
