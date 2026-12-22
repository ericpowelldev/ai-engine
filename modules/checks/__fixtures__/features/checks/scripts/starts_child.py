"""A fixture check: it starts a child that runs far longer than any limit a test gives it, and records the child's process id in the file that the env CHILD_PID_FILE names."""

import os
import subprocess
import sys
import time
from pathlib import Path

child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
Path(os.environ["CHILD_PID_FILE"]).write_text(str(child.pid), encoding="utf-8")
time.sleep(60)
