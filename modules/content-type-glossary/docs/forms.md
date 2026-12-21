# Forms

## A document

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
