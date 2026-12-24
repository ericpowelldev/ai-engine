"""A fixture check: it reports its whole standard input as a finding, or a line that says it got none."""

import sys

print(sys.stdin.read() or "no input")
sys.exit(2)
