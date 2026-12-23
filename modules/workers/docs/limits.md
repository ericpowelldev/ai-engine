# The limits

- **The guard** blocks a call of a tool that starts a worker when a worker makes it, with a note to do the work itself or report what it needs. The option `limits.guard` turns it on or off.
- **The turn limit** counts the worker's model calls in its transcript before each call of a tool, and blocks the call once they reach the tier's limit `turns` less the headroom, with a note to report now. A turn limit of zero means none.
- **The soft token limit** reads the worker's latest context from its transcript after each call of a tool, a failed one included. The first note comes as the context passes the tier's limit `soft_tokens` less the headroom, and a further note each time it passes one more `token_step`. The note reaches the worker beside the call's result, and it never blocks.
- **The headroom** is the limit `workers.headroom_percent`. The soft token limit and the turn limit act that many percent below their value, rounded down to a whole number and never below 1. The step of the soft token limit keeps its size.

A worker's tier is the one that its type names as its last part after a hyphen, and a worker of any other type counts as the largest tier. The explorer that the feature `tiers` writes counts as the tier whose model it runs on, though its type names none. An explorer that the agent itself brings counts as the largest tier.

The turn limit and the soft token limit need a transcript reader handed for the brand (`lib/forms/transcript_reader.py`). When several are handed, the last one counts. Without one, only the guard is wired, with a wiring issue. An option of the wrong form takes its default. A limit of the wrong kind keeps the value beneath it, and one out of its range takes the engine's own value. Each of these is a wiring issue. A script that cannot read its input, its settings file, or the worker's transcript lets the call pass.
