---
name: cold-wrap
description: Capture what a compaction of this session would lose, and clean up. Run it when a message names it, after the session sat idle with unwrapped work.
---

# Cold wrap

The session sat idle after it changed files, and its context may be compacted or lost before the architect returns. Capture what only this session knows, clean up, and report in a line or two. Do not stop to ask the architect anything: write what is confirmed, and leave the rest out.

## 1. Wrap

Do what the procedure {{PROCEDURE:wrap}} does: collect what the session decided, found, left open, and made, bring the records up to date, and clean up. The steps below decide where the records go, and they replace that procedure's choice of a place for each item.

## 2. Find where it goes

Read the folder the session works in. The first case that fits decides the place.

1. **A project whose own content says where records go.** Write each item there.
2. **Anywhere else.** Use the session's notes.

## 3. Write

<!-- amendable: Records -->
- **Records of a project:** write only what the architect confirmed in this session, and put every other item in the session's notes.
- **The session's notes:** run `{{SCRIPT:notes}} append "<text>"` once, with the text as short entries: what was decided, found, and left open, what was made, and the next step. The script adds a dated entry to the notes of the session. When it finds no session, put the text in the report instead.
<!-- /amendable -->

## 4. Report

Tell the architect in one or two lines what was captured, where it went, and what was cleaned.
