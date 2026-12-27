# Temporary files

The always-on text of every session names one folder for temporary files, `~tmp/` in the profile's `.local/`. It is the same folder for a session in a project that has its own profile: that of the launched profile.

- The agent creates the folder when it is missing, and removes each file once it has served. The skill `wrap` offers to remove the ones that a session left, and the unused ones of other sessions, and `idle-wrap` removes those of its own session. Both leave a file that open work still needs.
- The engine writes the rest of `.local/`, so no file of the agent's own goes there.
- For a file that is kept and whose place nothing says, the text has the agent ask where to put it.

A worker gets the same text as a part of the content-type `temporary-files`, with other words for a file that is kept: it goes where the brief says, or else stays in the folder for temporary files, and the worker names it in its report.
