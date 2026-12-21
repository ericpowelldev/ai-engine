# The wiring of content-type-amendments for Claude

For the brand `claude`, the module hands one more text that amendments may change: the compaction text, which says what Claude keeps in its summary when it compacts a session. Everything else the module does, it does for every brand through `wiring/shared/`.

## The compaction text

The hand connector `hand_compaction` of `compaction.py` hands, in the hand phase, a piece of the always-on text in the form `always_on_text`:

- Its content-type is `compaction` (the constant `CONTENT_TYPE`), which is also the target that an amendment of it names.
- Its place in the always-on text is the module's option `compaction_place`. A place that is no whole number is a wiring issue, and the piece is not handed.
- Its text is the heading `## Compact Instructions`, under which Claude reads what to keep when it compacts a session, then the default text of the constant `COMPACTION_TEXT`, marked as the amendable part `Compaction`.

The agent's module of the brand writes the always-on text into Claude's instruction file, `CLAUDE.md`, so the compaction text sits in that file at its place.

## Changing it

Any module changes the compaction text with the file `content/amendments/compaction.md`, whose sections name the part `Compaction`:

```markdown
## Compaction (adds)

Name the seed batch in progress and its count.
```

The amendment applies as the module's `README.md` describes, in the content step of the amend stage, before the instruction file is written.

## Claude's features in use

- The instruction file `CLAUDE.md`, which Claude reads in every session.
- The heading `## Compact Instructions` of that file, which Claude follows when it compacts a session.
