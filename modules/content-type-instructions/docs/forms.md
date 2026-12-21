# Forms

## A document

```markdown
---
description: How every session of the seed library starts.
---

# Seed library

Every packet carries its variety, its harvest year, and its donor.
```

- Each document is one entry, named by its file name without `.md`.
- `description` says what the instructions are for. It is required, and it is never written for the agent.
- The body is required, and is kept without the spacing around it.

A document that cannot be read, has no frontmatter, has no `description`, has an empty body, or has a body over the limit `body_chars` is a wiring issue, and is left out.
