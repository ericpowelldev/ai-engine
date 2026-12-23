"""A fixture test that starts a child process and then runs far past any time limit. It writes the child's process id into the home folder."""

import os
import subprocess
import sys
import time
import unittest
from pathlib import Path


class HangingTest(unittest.TestCase):
    def test_hangs_with_a_child(self) -> None:
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        Path(os.environ["HOME"], "child.pid").write_text(str(child.pid), encoding="utf-8")
        time.sleep(60)


if __name__ == "__main__":
    unittest.main()
