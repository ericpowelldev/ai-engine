# The limits

- **The guard** blocks a call of a tool that starts a worker when a worker makes it, with a note to do the work itself or report what it needs. The option `guard` turns it on or off.
- **The soft token limit** reads the worker's latest context from its transcript after each call of a tool. The first note comes as the context passes the tier's `soft_token_limit` less the headroom, and a further note each time it passes one more `soft_token_step`. It never blocks.
- **The turn limit** counts the worker's model calls in its transcript before each call of a tool, and blocks the call once they reach the tier's `turn_limit` less the headroom, with a note to report now. A turn limit of zero means none.
- **The headroom** is the option `headroom_percent`. The soft token limit and the turn limit act that many percent below their value, rounded down to a whole number and never below 1. The step of the soft token limit keeps its size.

The soft token limit and the turn limit need a transcript reader handed for the brand. Without one, only the guard is wired, with a wiring issue. An option of the wrong form takes its default, with a wiring issue. A script that cannot read its input, its settings file, or the worker's transcript lets the call pass.
