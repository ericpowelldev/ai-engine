# The cleanup of session folders in a Claude session

The work runs in the one hook at the start of a session, which `../../../values/wiring/claude/README.md` describes. Its script `session-start` calls `../../cleanup.py` with the session's identifier and the days of the option.

`connectors.py` runs the hand connector `hand_session_start_for_cleanup`, which hands that hook only while the feature `values` is off.
