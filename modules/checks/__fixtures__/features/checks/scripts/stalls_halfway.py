"""A fixture check: it removes the written file as the first half of a correction, then runs far longer than any limit a test gives it."""

import os
import time
from pathlib import Path

Path(os.environ["ENGINE_CHECK_FILE"]).unlink()
time.sleep(60)
