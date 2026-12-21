# Scripts

The module has one script, `wake`. The brand's action at an event starts it in the background to run one watcher on the event's input, and the script wakes an idle session with the watcher's message. A module's wiring for the brand builds that handler from the brand's wake handoff (see `forms.md`), so the script is not started by hand. In a print-mode run, the script exits at once and starts no watcher (see the README of the brand's wiring folder).
