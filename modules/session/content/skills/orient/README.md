---
description: Orient the session, or orient it again, with the orientation report. Use when a session starts without the report, or when the session should read the report again.
feature: orientation
---

# Orient

Print the orientation report, read it, and get to know the place the session works in.

1. Print the report: `{{SCRIPT:report}} "$PWD"`. It prints the report of the last wiring of the session's profile and writes nothing. When it says that the engine did not start this session, tell the architect so, and stop.
2. Read the report's header, which names the working folder, then each part. The part `issues` lists the issues of the last wiring, and each other part holds what a module reports at the start of a session. Follow what a part asks of you.
3. Tell the architect of each wiring issue in the part `issues`, at once, in one line each.
4. Read each document that the part `entry documents` lists, and the documents they point to when those explain the place. Skip a document that is already in view.
5. Close with a short summary: each wiring issue, and what you read.
