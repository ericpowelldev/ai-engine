"""A fixture script of a part that runs long: it sleeps, then prints one line."""

# IMPORTS ---------------------------------------------------------------- #

import time

# CONSTANTS ---------------------------------------------------------------- #

SLEEP_SECONDS = 30

# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    time.sleep(SLEEP_SECONDS)
    print("rested")
