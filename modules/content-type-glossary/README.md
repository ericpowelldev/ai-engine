# content-type-glossary

The content-type `glossary`: the terms of a profile, each with the meaning it is given, so that the agent and its workers read each word as it is meant. A module brings JSON documents in `content/glossary/`; the terms for the main agent are delivered whole in the orientation report at every start of a session, and the terms for workers as a part for a worker.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `limits` | `{}` |
| `see_content_type` | `""` |

<!-- /generated -->

- `limits`: the limits that the validator checks; `meaning_chars` is the most characters a meaning may have, and a meaning has no limit when it is missing or no whole number.
- `see_content_type`: a content-type whose entries a `see` names; when it is set and the routed content holds it, each `see` that names no entry of it is a wiring issue, and empty turns the check off.

`docs/` holds one document per concept.
