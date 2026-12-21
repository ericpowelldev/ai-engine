#!/usr/bin/env bash
# A fixture check written in Bash: it reports a finding on standard error.

echo "The tray has no label." >&2
exit 2
