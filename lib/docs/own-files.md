# A module's own files

A script, a validator, or any file outside `wiring/` loads another Python file of its module by that file's path with `load_python_file(path, once=True)` of `lib/files/python_file.py`, never by a bare import. Code inside `wiring/` is loaded as a package, so a connectors file imports its siblings relatively (`from . import helpers`, `from ..shared import parts`). A loading file then takes the names it needs from the loaded file:

```python
helpers = load_python_file(Path(__file__).resolve().parent / "helpers.py", once=True)
read_notes = helpers.read_notes
```

A module's code never changes `sys.path` or `sys.modules`. The test `__tests__/test_scripts_load_by_path.py` at the engine's root fails on a bare import of a file of the module and on any use of `sys.path` or `sys.modules` in a module's code outside its `__fixtures__/`.
