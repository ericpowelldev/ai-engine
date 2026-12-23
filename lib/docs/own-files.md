# A module's own files

A file of a module imports another file of the same module by a relative import that follows the folders, never by a bare import:

```python
from ..ledger import read_notes
```

The engine imports each module's folder as a package of its own (`../../baseline/docs/connectors.md`), so the files of two modules never clash. `load_python_file(path, once=True)` of `lib/files/python_file.py` loads a file by its path, for a file that has no package to import it from.

A module's code never changes `sys.path` or `sys.modules`. The audit `loads_by_path` of `../../modules/maintenance/features/audits/rules/loads_by_path.py` reports a bare import of a file of the module and any use of `sys.path` or `sys.modules` in a module's code outside its `__fixtures__/`.
