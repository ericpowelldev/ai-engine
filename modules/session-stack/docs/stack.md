# The stack

The script `stack` prints the stack of a profile, as `engine.py run engine:modules/session-stack stack [--profile <folder>] [--project-profile <folder>]`. The profile is the one given, else the session's. A project's profile is the one given, else the session's when the profile is the session's too. The script writes nothing.

| Section | What it holds |
|---|---|
| Profiles | The chain of profiles from the engine's own to the launched one, each with its folder |
| Project's profile | The project's profile laid over the chain |
| Modules | The modules in load order, each as its folder and its label |
| Entries that do not load | Each entry with its folder, the reason, and the file that decides it |
| Flow | The session value `flow` when the profile is the session's; else the option `default_flow` of the module that handles the content-type `flows`, with the module |
| Settings of each module | Each setting in effect, with the file that its value comes from |
| Agent settings | For the session's brand, each loaded module's agent settings document `wiring/<brand>/settings.json`: each leaf of its `enforce` groups' settings as `enforce <dotted path> = <value>`, and each pattern of its `ignore` groups as `ignore <pattern>`, with the module. A document that cannot be read, and a group that the library's form of an agent settings document leaves out, are passed over |
| Envs | Each env with its source, a secret's value hidden |
| Issues of resolving | Each issue that resolving the profile gave |

A section with nothing in it prints `(none)`.
