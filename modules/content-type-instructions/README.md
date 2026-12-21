# content-type-instructions

The module of the content-type `instructions`: what every session of the agent needs before anything else. A module brings it as markdown documents in `content/instructions/`; the documents of the last loaded module that brings any become pieces of the always-on text. The agent reads the always-on text at every start of a session, a compaction included, so it has the same instructions whenever it needs them.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `limits` | `{}` |
| `place` | `0` |

<!-- /generated -->

- `limits`: the limit `body_chars`, the most characters the body of a document may have.
- `place`: the place of the instructions in the always-on text, a whole number, a lower place coming first.

`docs/` holds one document per concept.
