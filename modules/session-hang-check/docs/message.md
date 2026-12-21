# The message

The message names each hang: a worker by its identifier and what it was doing, a background command by its identifier and how long it has run. It asks the agent to check each one, stop it or restart its work unless it is meant to run long, and tell the architect in a line or two what hung and what it did. Each hang is named once, and again only when it is still there after `repeat_seconds`.
