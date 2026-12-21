# Repair

`doctor --repair` mends the failing points that making the profile ready again mends, then checks again. Its lines and constants are in `utils/doctor/doctor.py`.

1. When every point holds, it prints the check as it does without `--repair`, and writes nothing.
2. When `PROFILE_POINT` fails, it writes nothing, and prints `REPAIR_BLOCKED_LINE` after the closing line: wiring a profile that does not resolve cleanly gives a wiring with issues.
3. The points it mends are `KNOWN_POINT`, `LAUNCHERS_POINT`, and the point of the profile's own wired folder of each brand that the profile lists. When none of them fails, it writes nothing, and prints `NOTHING_TO_REPAIR_LINE` after the closing line.
4. Otherwise it prints `repairing_line` for each failing point it mends, makes the profile ready again with the baseline's `ready_profile`, and prints `note_line` for each line that this gives. Then it checks every point again and prints that check, and its exit code follows that check.
5. Making the profile ready again adds it to the engine's known profiles, wires it in its own wired folder for each brand it lists, writes its launchers, and removes the launchers of profiles whose folders are gone. It writes only in the profile's `.local/` and the engine's `.local/`. It never changes the profile's own files, a project's profile, a project's wired folder, the home folder, or anything of the machine.

The points that the repair leaves are for the architect: the Python, the profile's own files, a wired folder whose dry run reports issues, a wired folder whose project's profile is gone, and a brand whose wiring gives no launcher. Each failing sentence names what mends it.
