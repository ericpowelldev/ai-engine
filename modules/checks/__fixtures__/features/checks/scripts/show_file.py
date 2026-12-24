"""A fixture check: it reports the text of the written file as a finding."""

import os
import sys
from pathlib import Path

print(Path(os.environ["ENGINE_CHECK_FILE"]).read_text(encoding="utf-8"))
sys.exit(2)
