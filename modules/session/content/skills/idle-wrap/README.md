---
description: Save what a compaction of this session would lose, and clean up. Run it only when a message names it.
feature: idle_wrap
---

# Idle wrap

The session sat idle after it changed files, and its context may be compacted or lost before the architect returns. Capture what only this session knows, clean up, and report in a line or two. Do not stop to ask the architect anything: write what is confirmed, and leave the rest out.

## 1. Collect

1. Gather what the session decided, found, and left open, and what it made.
2. List the files the session changed.
3. Match each item and each changed file against the records of the place the session worked in.

## 2. Find where it goes

Read the folder the session works in. The first case that fits decides the place.

1. **A project whose own content says where records go.** Write each item there.
2. **Anywhere else.** Use the session's notes.

## 3. Write

<!-- amendable: Records -->
- **Records of a project:** write only what the architect confirmed in this session, and put every other item in the session's notes.
- **The session's notes:** run `{{SCRIPT:notes}} append "<text>"` once, with the text as short entries: what was decided, found, and left open, what was made, and the next step. The script adds a dated entry to the notes of the session. When it finds no session, put the text in the report instead.
- **Living documents:** rewrite each one that the session made stale, so it states what is true now. Write only what the architect confirmed.
<!-- /amendable -->

## 4. Clean up

Remove the session's temporary files: those it left in the folder for temporary files, and any it made elsewhere. Leave a file that open work still needs, such as a plan that is not built yet. Stop only the programs that the session started.

## 5. Report

Tell the architect in one or two lines what was captured, where it went, and what was cleaned.
