# content-type-amendments

The module of the content-type `amendments`: markdown files that change the marked parts of a text that another module brings, without copying that text. It applies them in the amend stage of the content steps, for every brand, so the agent reads one finished text.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `limits` | `{}` |

<!-- /generated -->

- `limits`: the limit `part_chars`, the most characters the text of one section may have; a section over it is a wiring issue and is not applied, the other sections of its file staying.

`docs/` holds one document per concept.
