# Maintaining the library

## Tests

The tests of each folder of `lib/` sit in `lib/__tests__/<folder>/`. They make the files that they need themselves. The engine's `MAINTENANCE.md` states how a test file is run and how every test is run in one process. A test that writes a file writes it in a temporary folder, never in the home folder or in the engine's `.local/`.

The audit `brand_words` judges `lib/` whole for the words of a brand of agent, in `__tests__/test_principles.py` (the engine's `MAINTENANCE.md`, section *Auditing*). `modules/maintenance/features/audits/rules/neutral_parts.py` is the one list of the parts of the engine that name no brand: it gives the files of a module outside its caches and its `wiring/<brand>/`, `__tests__/wiring/<brand>/`, and `__fixtures__/wiring/<brand>/` folders (the module's other tests and fixtures are scanned), and the engine's neutral folders (the tests and the fixtures at the root included), documents, and examples. The brand audits of the module `engine-maintenance` and `__tests__/test_engine_is_neutral.py` read it.

## Generated files

None.

## Forms that others rely on

The forms of `forms/` are the shapes that modules share, such as the values they hand each other, so that neither module names the other; `forms/forms.md` describes each.

Modules rely on these other shapes of the library too, each described in the docstring of its code:

- The neutral model of a session's transcript in `transcripts/`, and the functions that a transcript reader's file has.
- A session's identifier variable, its folder in the state folder, and its values file, in `sessions/`.
- The shell line that starts a module's script, in `runs/`.
- The settings file that a wiring writes for its script, in `options/`.

A change to a form, or to the name, the arguments, or the result of a public function, reaches every module that uses it. Search the baseline and every module for the name before the change, change each use with it, and state the change in `changelog.md` at the engine's root.

## The engine's maintenance

Every function of the library follows one rule: it takes an input and gives an output.

- **No wiring.** A function writes nothing into a wired folder on its own and runs no phase of a wiring. Wiring code calls it and decides what to write.
- **No content.** The library has no text that a session reads: content comes from the modules.
- **No brand.** A function names no brand of agent and reads no form of one brand. Code of one brand, such as reading the input of an agent's event or waking a session, is in a module's `wiring/<brand>/`. A brand's code reaches the library through an interface that names no brand, as a transcript reader fills the neutral model and a wake adapter runs a watcher through `sessions/`.
- **No job of its own.** The library has no script that runs a whole job and no action that an agent's event starts. A module's script does the job and calls the library for its parts.
- **Its own imports only.** A file of the library imports the Python standard library and other files of `lib/`, never the baseline or a module.

Code that more than one module needs goes into the library, in the folder of its topic. A new topic gets a new folder, a folder of its tests in `lib/__tests__/`, and a line in `docs/folders.md`.
