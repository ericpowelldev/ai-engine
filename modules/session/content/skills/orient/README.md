---
description: Get to know the project quickly, from the orientation report and a light study of the working folder.
triggered_by: architect
feature: orientation
---

# Orient

Get to know the project that the session works in, quickly and with few tokens. Change nothing, start no worker, and read no code.

1. Print the report: `{{SCRIPT:report}} "$PWD"`. It prints the report of the last wiring of the session's profile and writes nothing. Skip this step when the report is already in view, unless the architect wants a fresh one. When it prints no report, tell the architect what it says instead, and go on to step 4.
2. Read the report's header, which names the working folder, then each part. The part `issues` lists the issues of the last wiring, and each other part holds what a module reports at the start of a session. Follow what a part asks of you.
3. Tell the architect of each wiring issue in the part `issues`, at once, in one line each.
4. Read each document that the part `entry documents` lists or, without that part, the `README.md` of the working folder when there is one. Skip a document that is already in view.
5. Look at what is being worked on: list the top level of the working folder, and in a git repository, read its status and the subjects of its last 10 commits.
6. Read at most 3 more documents that the entry documents point to, those that best explain the project and its current work. Of a long one, read only the parts that do.
7. Close with a summary of at most 8 lines: each wiring issue, what the project is, what is being worked on, and what is still unclear. Then wait for the architect.
