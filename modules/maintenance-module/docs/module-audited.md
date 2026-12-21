# The module audited

The scripts take a module as the folder that holds its `module.json`, or as the entry name of a module that the session's profile loads. They read the session from the places file of the wired folder given with `--wired`, else of the session's wired folder. The settings in effect are those of the entry name that `run.sh run` starts the script under, else this module's defaults. A module needs no type: every module is judged by the same form.
