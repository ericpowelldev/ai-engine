# How the groups are laid out and run

The groups share one line when the terminal is wide enough. A group that does not fit moves to the next line whole, and a group is never split. A group that gives nothing, and a command that fails or runs too long, are left out, so nothing but a line of groups is ever shown.

A group's command runs through the shell with the agent's own input on standard input, and with the session's wired folder, brand, and identifier in its environment, so that a module's script started through the engine's entry script finds its module and the session's values.
