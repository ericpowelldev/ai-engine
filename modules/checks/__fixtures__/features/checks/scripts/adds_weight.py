"""A fixture check: it corrects a label by adding a line with the weight, and prints nothing."""

import os
import sys
from pathlib import Path

label = Path(os.environ["ENGINE_CHECK_FILE"])
label.write_text(label.read_text(encoding="utf-8") + "weight\n", encoding="utf-8")
sys.exit(2)
