# A module's own files

A file of a module imports another file of the same module by a relative import that follows the folders, never by a bare import:

```python
from ..ledger import read_notes
```

The engine imports each module's folder as a package of its own (`../../baseline/docs/connectors.md`), so the files of two modules never clash. `load_python_file(path, once=True)` of `lib/files/python_file.py` loads a file by its path, for a file that has no package to import it from.

A module's code never changes `sys.path` or `sys.modules`. The test `__tests__/test_scripts_load_by_path.py` at the engine's root fails on a bare import of a file of the module and on any use of `sys.path` or `sys.modules` in a module's code outside its `__fixtures__/`.
