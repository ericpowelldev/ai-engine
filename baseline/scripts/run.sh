#!/usr/bin/env bash
# run.sh: the engine's one entry script. It finds a Python command at the engine's minimum version or newer, then runs one of the engine's scripts by its word.
# Usage: run.sh <word> [arguments...]
# Words: wire, unwire, launch, create-profile, create-module, register, desktop, load-order, run (a module's script).

set -eu

# CONSTANTS ---------------------------------------------------------------- #

# Each word that the entry script knows, in the order the list prints them.
script_words="wire unwire launch create-profile create-module register desktop load-order run"
# The code when no script can be found or started. It matches START_FAILURE_EXIT_CODE of `script_output.py`, stated here as well because this script exits before any Python is found.
start_failure_exit_code=4
# The oldest Python that runs the engine. It matches MINIMUM_PYTHON_VERSION of `python_version.py`, stated here as well because this script checks it before any Python is found.
minimum_python_major=3
minimum_python_minor=9

# VARIABLES ---------------------------------------------------------------- #

# `pwd` without `-P` keeps links as they are, so an engine root made of links stays that root.
script_folder=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
engine_root=$(cd "$script_folder/../.." && pwd)

# HELPERS ---------------------------------------------------------------- #

print_words() {
  echo "usage: run.sh <word> [arguments...]" >&2
  echo "words:" >&2
  for word in $script_words; do
    echo "  $word" >&2
  done
}

is_known_word() {
  for word in $script_words; do
    if [ "$word" = "$1" ]; then
      return 0
    fi
  done
  return 1
}

# CORE - SCRIPT LAUNCH ---------------------------------------------------------------- #

# Choose The Script //

if [ "$#" -lt 1 ] || ! is_known_word "$1"; then
  if [ "$#" -ge 1 ]; then
    echo "run.sh: no script has the word '$1'" >&2
  fi
  print_words
  exit "$start_failure_exit_code"
fi
script_name=$(printf '%s' "$1" | tr '-' '_')
shift

# Find Python //

python_command=""
for candidate in python3 python py; do
  if command -v "$candidate" >/dev/null 2>&1 \
    && "$candidate" -c "import sys; sys.exit(0 if sys.version_info >= ($minimum_python_major, $minimum_python_minor) else 1)" >/dev/null 2>&1; then
    python_command=$candidate
    break
  fi
done
if [ -z "$python_command" ]; then
  echo "run.sh: no Python $minimum_python_major.$minimum_python_minor or newer was found (tried python3, python, py)" >&2
  exit "$start_failure_exit_code"
fi

# EXECUTE ---------------------------------------------------------------- #

PYTHONPATH=$engine_root exec "$python_command" -m "baseline.scripts.$script_name" "$@"
