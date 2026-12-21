# The library

The engine's library, `lib/`, is one folder of functions that the baseline and every module share. This document explains how a module's code and a module's script reach it. `lib/README.md` lists its folders by topic, and `lib/MAINTENANCE.md` states the rule that every function of the library follows and how the library is tested and changed.

## A library function

A library function takes an input and gives an output. The work around it, such as what a wiring writes or what a script prints, is the module's: a module's code calls the library for the parts of its job. A value that one module hands and another reads is built and checked by the functions of `lib/forms/`, so that two modules agree on its shape without naming each other (`modules.md`).

The library is the same for every module. A stock module and a module of an architect's own, wherever its folder is, import the same functions in the same way.

## The import path

Every function is imported by its folder and its file:

```python
from lib.<folder>.<file> import <function>
```

The import works because the engine's root is on the path of every Python program that the engine starts. A module's code needs no setup of its own to reach the library:

| Code of a module | How the engine's root reaches its path |
|---|---|
| A connectors file of `wiring/shared/` or `wiring/<brand>/`, and the files it imports | The wiring runs inside the engine's entry script, `baseline/scripts/run.sh`, which starts Python with the engine's root on `PYTHONPATH` |
| A content-type's validator | The wiring loads it, so it runs inside the same program |
| A script named in `module.json` | The entry script's word `run` starts it with the engine's root first on `PYTHONPATH` (`baseline/docs/scripts.md`) |
| A Python program that a `.sh` script starts | The `.sh` script is started the same way, so a Python program it starts inherits the same `PYTHONPATH` |
| A test | Each test file runs from the engine's root, as `MAINTENANCE.md` at the engine's root says, so the root is on the path |

So a module's script is started through the entry script, which puts the engine's root on its path. A wiring builds the line that starts a script with `run_line` of `lib/runs/runs.py`, which states the wired folder (`contributions-and-wiring.md`).

## A module's own files

The import path reaches the library, not a module's other files. A module reaches its own files in one of these ways:

- **A connectors file** imports the files beside it, and the files of its module's `wiring/shared/`, relatively, since each module's `wiring/` folder is loaded as a package of its own (`baseline/docs/connectors.md`).
- **A script** imports the files beside it by name, since Python puts a script's own folder first on its path.
- **A file in another folder of the same module** is loaded by its path with `load_python_file` of `lib/files/python_file.py`, or reached by putting its folder on the path.

## Code of one brand

The library names no brand of agent. Code that reads one brand's form stays in a module's `wiring/<brand>/`, and meets the library through a neutral interface: a transcript reader fills the neutral model of `lib/transcripts/`, and a wake adapter runs a watcher through `lib/sessions/` (`brands.md`).

## Changes to the library

A change to a form of `lib/forms/`, or to the name, the arguments, or the result of a public function, reaches every module that uses it. Each such change is stated in `changelog.md` at the engine's root, so an architect with a module of their own reads it there before taking a later engine version (`maintenance.md`).
