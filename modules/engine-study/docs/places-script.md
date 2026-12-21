# The places script

The script `places` prints the places that a study reads, and writes nothing:

```
engine.py run engine:modules/engine-study places [--profile <folder>] [--project-profile <folder>]
```

- `--profile`: the profile's folder, in place of the session's profile.
- `--project-profile`: a project's profile folder, laid over the profile.

It prints, in this order:

1. The engine's root, with the README files of the root, the baseline, and the library.
2. The profile's chain, and a project's profile laid over it.
3. The loaded modules in load order, each shown as its folder with its label, and each one's README.
4. Each content-type, with the module that declares it and its folder in a module.

Without `--profile` and outside a session, the script prints why it cannot run and exits with `USAGE_EXIT_CODE` of `baseline/scripts/script_output.py`.
