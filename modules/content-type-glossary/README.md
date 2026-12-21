# content-type-glossary

The content-type `glossary`: the terms of a profile, each with the meaning it is given, so that the agent and its workers read each word as it is meant. A module brings JSON documents in `content/glossary/`.

- `module.json` declares the module, its content-type, and its options.
- `utils/` holds the code of the module's validator.
- `wiring/shared/` hands the terms, for every brand.
- `audit/` holds the questions that an audit of a module's glossary asks.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it does |
|---|---|
| `limits` | The limits that the validator checks. `meaning_chars` is the most characters a meaning may have, a whole number. When it is missing or no whole number, a meaning has no limit |
| `place` | The place of the glossary in the always-on text, a whole number. A lower place comes first |
| `see_content_type` | A content-type whose entries a `see` names. When set and the routed content holds it, each `see` that names no entry of it is a wiring issue. Empty turns the check off |

## Forms handed and read

### A document

```json
{
  "terms": [
    {"term": "packet", "also": ["packets"], "meaning": "One paper envelope of seeds of a single variety and harvest year."},
    {"term": "swap day", "meaning": "The day each spring when members trade packets.", "see": "swap-day-tables", "wiring": {"agent_roles": ["main"]}}
  ]
}
```

| Field | Required | What it is |
|---|---|---|
| `term` | Yes | The word or phrase, and the entry's name. A term of a later module replaces the same term of an earlier one |
| `meaning` | Yes | What the term means |
| `also` | No | Other forms of the same word, such as a plural |
| `see` | No | The name of an entry that carries the term, such as a rule |
| `wiring` | No | The group that routes the term: `agent_roles` (`main`, `workers`), `agent_brands`, and `platforms` |
| `metadata` | No | An object of free fields |

A document that cannot be read, or is not an object with a list under `terms`, is one wiring issue. A term with a missing field, a field of the wrong form, a meaning over the limit `meaning_chars`, or a term used twice in one document is a wiring issue, and only that term is left out.

### What it hands

Each term is written as one line: the term, its other forms, its meaning, and its `see`.

- The terms for the role `main` (and each term with no roles), under a heading, as a piece of the always-on text with the content-type `glossary`.
- The terms for the role `workers` (and each term with no roles), as a part for a worker with the content-type `glossary`.

The terms of every module are joined into the one piece of the always-on text, which this module hands with no `brought_by`. The piece is therefore this module's, so a condition in a term follows this module's options, never the options of the module whose document holds the term.
