"""A fixture check: it finds a new text whose first word is not in the architect's latest message."""

# IMPORTS ---------------------------------------------------------------- #

import json
import sys

facts = json.load(sys.stdin)
batch = (facts["new_text"] or "").split(" ")[0]
if batch in (facts["prompt"] or ""):
    raise SystemExit(0)
print(f"No message names the batch {batch}.", file=sys.stderr)
raise SystemExit(2)
