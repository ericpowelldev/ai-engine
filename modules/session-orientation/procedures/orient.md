---
name: orient
description: Orient the session, or orient it again, with the orientation report. Use when a session starts without the report, or after a change to the profile or its modules that the session should see.
started_by: both
---

# Orient

Print the orientation report, read it, and get to know the place the session works in.

1. Print the report: `{{SCRIPT:report}} "$PWD"`. It wires the session's profile again, then prints the report. When it says that the engine did not start this session, tell the architect so, and stop.
2. Read each part of the report. The part `issues` lists the issues of the wiring run, and each other part holds what a module reports at the start of a session. Follow what a part asks of you.
3. Tell the architect of each wiring issue in the part `issues`, at once, in one line each.
4. Read each document that the part `entry documents` lists, and the documents they point to when those explain the place. Skip a document that is already in view.
5. Close with a short summary: each wiring issue, and what you read.
