# Brands

A brand is a brand of agent: one maker's agent, with its own program and its own form of the files it reads. The engine wires a profile for one brand at a time, and writes one wired folder and one launcher per brand. This document says what a brand is to the engine, where the code of a brand lives, and how a module adds wiring for a brand. In it, `<brand>` stands for the name of a brand.

## A brand in the engine

- **Its name** is lowercase letters and digits joined by single hyphens, since it builds paths. `shared` is never a brand.
- **A profile names its brands** in `brands` of its `profile.json`. Each brand listed gets a wired folder and a launcher, named `<brand>-<profile name>` (`profiles.md`). No brand is a default.
- **The brands that a wiring knows** are the names of the `wiring/<brand>/` folders of the loaded modules. They are the brands that an entry's routing fields may name, so one entry of content can go to some brands only (`contributions-and-wiring.md`).
- **The brands the engine wires for** are its modules named `agent-<brand>`, in `modules/`, one module per brand. `stock-modules.md` lists them.

Each brand's own document is `modules/agent-<brand>/wiring/<brand>/README.md`. It has the exact calls of that brand: the `create-profile` call with the brand filled in, the launcher's name, the files the wiring writes, and the names of the brand's own handoffs.

## Where the code of a brand lives

The code and the words of one brand live only in a folder `wiring/<brand>/` of a module. Any module may have one for each brand it wires, beside its `wiring/shared/`, which runs for every brand.

Everything else in the engine is free of every brand: the baseline, the library, the profiles, the templates, the engine's documents, and every part of a module but its `wiring/<brand>/` folders and the `wiring/<brand>/` folders of its `__tests__/` and `__fixtures__/`, from its `module.json` to its `content/`, `procedures/`, `wiring/shared/`, and documents. A brand's words are its name, the prefix of its configuration variables, and the name of its instruction file. The engine's sweep, `__tests__/test_engine_is_neutral.py` at the engine's root, scans the engine for them outside the `wiring/<brand>/` folders. The name of a brand's module, `agent-<brand>`, is the one exception, and may appear outside a module's folder.

The brand-free parts of a module reach a brand's code by neutral means:

- **A script** whose path in `module.json` holds `{brand}` has its file in `wiring/<brand>/`, and the runner fills the brand in when it starts the script (`modules.md`).
- **A procedure** may carry a group of keys per brand, `brand_keys`, which only that brand's wiring reads.
- **A handed value** is in a neutral form of `lib/forms/`, which the wiring of every brand reads the same way (`library.md`).

## The wiring of a brand

A module `agent-<brand>` carries what every session of its brand needs from the engine. In a wiring for its brand, its `wiring/<brand>/`:

- **hands the launch facts** in their neutral form: the program that starts the agent, the variable that names the agent's configuration folder, and optionally the variable of the brand's desktop app. A brand without launch facts gets no launcher. `baseline/docs/connectors.md`, section *The launch facts*, gives the form.
- **writes the contributions in that agent's form** in the write phase: the procedures, the always-on text, and the content loaded on demand that the baseline collected from every loaded module (`contributions-and-wiring.md`).
- **states its own handoffs**: the values handed only among the wiring code of that brand, such as an entry of the agent's settings, each under a name of that brand. Its `wiring/<brand>/README.md` names them.
- **may hand a transcript reader**, as an offer in the form `transcript_reader`: the file that reads that brand's transcripts into the neutral model of `lib/transcripts/`, for the scripts that read a session's transcript.
- **may hand a wake adapter**, as one of its own handoffs: it runs a watcher, a neutral file that `lib/sessions/` describes, and wakes an idle session with the watcher's message.
- **documents itself** in `wiring/<brand>/README.md`.

## Adding wiring for a brand to a module

A module adds wiring for a brand with a folder `wiring/<brand>/` and its connectors file, `wiring/<brand>/connectors.py`. The connectors of that file run only when the profile is wired for that brand, after the module's `wiring/shared/` connectors, in the same four phases (`contributions-and-wiring.md`). In that folder, a module may:

- write what its feature needs in that agent's form, such as an action that an agent's event starts, handed to the brand's module as one of the brand's own handoffs.
- keep a settings document of that brand, `wiring/<brand>/settings.json`.
- keep the files of its scripts whose path holds `{brand}`.
- write files of its own into the wired folder, through the baseline's protected writer.

A module with no folder for a brand runs only its `wiring/shared/` connectors in that brand's wiring. A handed form that no loaded module reads is a wiring warning, so a feature that a brand's wiring leaves unread shows itself. `writing-a-module.md` covers writing a `wiring/<brand>/` with its `README.md`.

## Wiring another brand

A brand that the engine has no module for needs two things:

1. **A module of that brand,** named `agent-<brand>` by the naming rule of the stock modules (`stock-modules.md`), whose `wiring/<brand>/` does what *The wiring of a brand* lists. It is a module of the architect's own, loaded by its path in a profile's load order (`load-order-and-settings.md`).
2. **A profile that lists the brand** in its `brands`.

Each other module of the profile that needs that brand's form for a feature then gets its own `wiring/<brand>/`. A brand's document, at `modules/agent-<brand>/wiring/<brand>/README.md`, shows each handoff and file that a module of a brand states.
