# content-type-guides

The content-type `guides`: a guide in one markdown file, or a guide folder that holds guides and the background documents they share. A wiring turns each guide into a procedure or into a piece of content loaded on demand, for every brand.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `limits` | `{}` |

<!-- /generated -->

- `limits`: a group with one limit, `description_chars`, the most characters a guide's description may have. A guide over it is a wiring issue and is left out. Without a whole number, there is no limit.

`docs/` holds one document per concept.
