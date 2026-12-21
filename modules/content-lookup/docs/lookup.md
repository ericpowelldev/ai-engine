# Lookup

The script `lookup` prints, for a name, the definition that each loaded module brings in each content-type that holds it:

```
engine.py run engine:modules/content-lookup lookup <name> [--content-type <name>]
```

- For each content-type that holds the name, a heading `# <content-type>/<name>` comes first, then one definition per module that brings an item of that name, in load order.
- Each definition starts with its module, shown by its folder with its label. The last, the one in effect, is marked `(in effect)`. Its fields follow, indented, as JSON.
- `--content-type` limits the search to one content-type. The wired folder is the session's.
- The script exits with `FAILURE_EXIT_CODE` when nothing matches, and with `USAGE_EXIT_CODE` for an unknown content-type or a wired folder whose definitions file cannot be read, both constants of `baseline/scripts/script_output.py`. It changes nothing.

The script reads only the definitions file, which `definitions-file.md` describes.
