"""A fixture check: it reports the variables named in the environment variable `SHOW` as a finding."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import sys

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Print the named variables as JSON and exit 2."""
    names = os.environ["SHOW"].split(",")
    print(json.dumps({name: os.environ.get(name) for name in names}))
    sys.exit(2)


main()
