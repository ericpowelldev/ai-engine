# Loads and limits

A load is one measured part of a written file: a piece of the always-on text, the description of a procedure or of a piece loaded on demand, or its body. Each load has its file, the module that brought its text, its content-type, its part, and its size in characters. A procedure's loads have the content-type `procedures`, and a piece of the always-on text that states no content-type has `always_on`.

- A description or a body is judged against its content-type's own limit for that part when `content_type_limits` sets one, else against the general limit of `load_limits`.
- A piece of the always-on text is judged only when its content-type sets its own limit for `always_on_chars`.
- The whole always-on text of each file, every piece summed, is judged against the general `always_on_chars`.
- A load is over when it is larger than its limit less the headroom of `headroom_percent`, rounded down to a whole number, so that a small edit does not break the limit.
- The body of a procedure named in `exempt_procedures` is measured and never reported. A procedure is known by the name that its measured load states. Its description is judged like any other.
- An option of the wrong form takes its whole default, with one wiring issue, and the rest is judged.
