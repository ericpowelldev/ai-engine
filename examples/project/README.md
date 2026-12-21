# Spring Swap

The plan for the seed library's spring swap: the table layout, the sign sheets, and the packet counts.

- `.profile/` is this project's profile, laid over the profile whose launcher starts a session here. It adds `.module/` and prints the packets' labels with their swap table.
- `.module/` is this project's own module, with the project's terms. A project's own module is optional: a project works with `.profile/` alone.

A session here starts with the launcher `<brand>-seed-swap` of the profile `seed-swap` of `process-folder/`. That launcher exists once the brand is added to `brands` in the `profile.json` of `seed-swap` and that profile is registered. This project's profile is laid over the launched profile once this project's profile is known: `python3 "<engine>/engine.py" register <this folder>`.
