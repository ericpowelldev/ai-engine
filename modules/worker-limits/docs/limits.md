# The limits

- **The guard** blocks a call of a tool that starts a worker when a worker makes it, with a note to do the work itself or report what it needs. The option `guard` turns it on or off.
- **The soft token limit** reads the worker's latest context from its transcript after each call of a tool. The first note comes as the context passes the tier's `soft_token_limit`, and a further note each time it passes one more `soft_token_step`. Each step is noted once: a file in the session's folder of the state folder keeps the highest step noted for the worker. It never blocks.
- **The turn limit** counts the worker's model calls in its transcript before each call of a tool, and blocks the call once they reach the tier's `turn_limit`, with a note to report now. A turn limit of zero means none.

A worker's tier is the last part of its type after a hyphen, when that part is the name of a tier. Any other worker counts as the largest tier. The tiers' names come from the engine's library.

The soft token limit and the turn limit need a transcript reader handed for the brand. Without one, only the guard is wired, with a wiring issue. A script that cannot read its input, its settings file, or the worker's transcript lets the call pass.
