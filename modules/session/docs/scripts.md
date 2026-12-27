# Scripts

Each script starts through the engine's entry script, as `engine.py run engine:modules/session <script> [arguments...]`, where `<script>` is a name in `module.json` or the path of a file in a `scripts/` folder. It runs in a session, or with the session's wired folder in `ENGINE_WIRED_FOLDER`. The session is the one that `--session` names, else the one that `ENGINE_SESSION_ID` names.

| Script | What it does |
|---|---|
| `get [<name>] [--session <id>]` | Prints one value of the session, or every value |
| `set <name> <value> [--session <id>]` | Keeps one value of the session |
| `notes append [<text>] [--session <id>]` | Adds a dated entry to the session's notes, `notes.md` in its folder, from the text or from standard input |
| `notes show [--session <id>]` | Prints the session's open notes, or else those of the latest earlier session that started in the same folder, with the session's identifier and the file's path first; with none, nothing. It writes nothing |
| `notes close [--session <id>]` | Renames the session's notes file, so that the notes are no longer open. No closed file is written over |
| `entry-documents <file name>...` | Prints the part `entry documents` for the working folder |
| `session-start <feature>...` | The action at the start of a session, in the agent's own form |
| `summary-instructions` | Prints the instructions for the summary of a compaction |
| `content/skills/orient/scripts/report.py [<folder>]` | Prints the orientation report for the folder, else the working folder, from the wiring's log, writing nothing |
| `content/skills/wrap/scripts/wrap_state.py [--folder <folder> ...] [--session <id>] [--hours <hours>] [--fetch]` | Prints, for the wrap: when the session began and its values, the state of each repo, the files that the agent wrote, the other files changed since the session began in the working folder and in each `--folder`, and the leftovers. The section below says more |

`get`, `set`, and `report.py` exit with `USAGE_EXIT_CODE` of `baseline/features/entry/script_output.py` and a message when the session, the wired folder, or a value's name cannot be used, and `set` with `FAILURE_EXIT_CODE` of the same file when the value cannot be written. `wrap_state.py` and `notes` exit with `NO_SESSION_EXIT_CODE` of `features/wrap/session_folder.py` when the session cannot be used, and `notes` with `EMPTY_TEXT_EXIT_CODE` when the text is empty, `NO_NOTES_EXIT_CODE` when `close` finds no notes, and `FAILURE_EXIT_CODE` when the notes cannot be written or renamed. `show` needs no session: without an identifier it prints the latest open notes of the working folder.

## What `wrap_state.py` prints

- **What it reads:** the origin of the session, its transcript and those of its workers through the brand's transcript reader, and the settings file of the wrap. Each one that is missing, and each part that fails, is named in one line that starts with `Missing:`, and the rest is printed. With no session, it looks back over the last `--hours` hours.
- **Repos:** those of the working folder, of the folder that the session started in, of each file that the agent wrote, and of each `--folder`. For each one, it prints the branch, the commits that are not pushed, the uncommitted files, split into the session's own and the others, and the branches and worktrees in three lists: offered for removal, in need of a yes of their own with what would be lost, and left alone, each with its reason. An uncommitted file of the session that something else changed later is marked, since it needs a yes of its own. Worktrees of one repo share the last three lists, which stand under the first of them.
- **Commits:** each commit to push has its author and its time, with a mark on one made before the session began and on one by another author than the one that git takes for the repo. A line that starts with `Push:` says where a push would go when that is not the remote branch of the same name, or that the remote branch is gone, in which case no commits are listed. Without a remote there are none. On no branch, the commits that only this HEAD has are listed in their place.
- **Branches and worktrees that need a yes of their own:** one whose removal would lose commits or ignored files; one of the session that was used within the in-use time, `in_use_hours` of the feature `wrap`, when no command or write of the session accounts for that use; and, when nothing shows that the session made it, a merged branch that is still on the remote and a worktree whose folder is missing. The session made a branch or a worktree when its name has the session's identifier, or when a command that makes one names it and could run at that time. A command that ran in the background proves nothing here. A worktree with a link in it is left alone.
- **Fetch:** only with `--fetch` does it fetch each repo and drop the remote branches that are gone. It changes and removes nothing else.
- **Other changed files:** the scan skips dot folders (a project's `.module/` excepted), wired folders, the sessions folder, and links, and leaves out the files that the agent wrote.
- **Leftovers:** the session's own, those known only from a command, those of others that are unused, and those left alone. A file of the session is marked, since it needs a yes of its own, when something else changed it later, or when it was there before the session first wrote to it, by the time it was made or by the transcript.
- **Limit:** each list has at most the lines of the profile's limit `script_output.wrap_lines`, and counts the rest.
