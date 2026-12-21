#!/usr/bin/env bash
# list.sh: print the seed catalogue file given as the first argument, one variety per line.
# Usage: list.sh <catalogue.csv>

set -eu

# CORE ---------------------------------------------------------------- #

sort "$1"
