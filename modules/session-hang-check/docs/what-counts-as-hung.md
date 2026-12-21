# What counts as hung

Every wait below is the option `hang_seconds`, counted from no earlier than the watcher's start or the machine's last wake.

- A worker that has started and not stopped, and whose transcript has had nothing new for the wait. A worker whose transcript shows a call that starts another worker, still waiting for its result, is not hung, since it waits on that worker.
- A background command that the session's latest list of running commands still shows, and that has been listed for the wait. A command that a later list leaves out has ended.

A new process of the session runs none of the old workers and commands, so the watcher forgets them.
