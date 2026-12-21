# Working in an atlas

## The atlas

An atlas is the place where the records of a project are tracked. A folder is an atlas when its profile, in `.profile/`, names a project in the settings of the atlas module. Its map of records says where each type of record is stored, and the atlas script keeps its tasks and its log.

Three procedures cover the work in an atlas:

- {{PROCEDURE:atlas-tasks}}: tasks, epics, cards, and statuses.
- {{PROCEDURE:atlas-log}}: the log.
- {{PROCEDURE:atlas-map}}: the map of records, and records stored outside the atlas.

Every action starts the same way: `{{SCRIPT:atlas}} <action> ...`. The script works on the atlas that `--atlas <folder>` names, else on the working folder, and refuses when that folder is not an atlas. It reads the atlas's settings from the session's profile with the atlas's profile laid over it. It exits with a refusal and a reason when it refuses a request, and with a distinct code when a record stored outside has no tooling or its tooling lacks the action: report either plainly to the architect, and never do by hand what the script refused.

To read where the work stands, run `show`. It prints the project, the number of tasks in each status, and the tasks that are next.
