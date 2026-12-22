# Doctor

The script of the skill `doctor` checks a profile on this machine: the profile given with `--profile`, else the session's.

- It prints one line per point, then a closing line, built by `point_line` and `closing_line` of `doctor_points.py`. A failing point's sentence names what mends it.
- It exits with 0 when every point holds, with `FAILURE_EXIT_CODE` when one does not, and with `USAGE_EXIT_CODE` when no profile can be checked, after one line that says why (both constants of `baseline/features/entry/script_output.py`).
- Without `--repair` it writes nothing. With `--repair` it first mends what making the profile ready again mends, as *Repair* describes.

## Points

The doctor checks these points in this order. Each name is a constant of `content/skills/doctor/scripts/doctor_points.py`, and a wired folder's point is named by its function `wired_point_name`. No point writes.

| Point | Holds when |
|---|---|
| `PYTHON_POINT` | The Python that runs the engine is at least `MINIMUM_PYTHON_VERSION` of `baseline/features/entry/python_version.py` |
| `PROFILE_POINT` | The profile resolves with no issue: its chain of profiles, its load order with a module at each entry's path, and its settings |
| `ENVS_POINT` | Each env that the profile's values or its loaded modules name is set on this machine, in an env file of the chain or in the environment. An empty one counts as set |
| `KNOWN_POINT` | The profile is one of the engine's known profiles |
| `LAUNCHERS_POINT` | Each of the profile's brands has its recorded launcher, and each recorded launcher file is in the engine's launcher folder |
| `wired_point_name(brand, project_folder)` | One point per wired folder of the profile that holds a wiring's log, the profile's own first, then each project's: a dry run of its wiring for the brand, with the project's profile that its log names, reports no issue. A wired folder whose project's profile is gone fails. One of its brands with no wired folder of the profile's own fails the point named for that brand with no project |

## Repair

`doctor --repair` mends the failing points that making the profile ready again mends, then checks again. Its lines and constants are in `content/skills/doctor/scripts/doctor.py`.

1. When every point holds, it prints the check as it does without `--repair`, and writes nothing.
2. When `PROFILE_POINT` fails, it writes nothing, and prints `REPAIR_BLOCKED_LINE` after the closing line: wiring a profile that does not resolve cleanly gives a wiring with issues.
3. The points it mends are `KNOWN_POINT`, `LAUNCHERS_POINT`, and the point of the profile's own wired folder of each of the profile's brands. When none of them fails, it writes nothing, and prints `NOTHING_TO_REPAIR_LINE` after the closing line.
4. Otherwise it prints `repairing_line` for each failing point it mends, makes the profile ready again with the baseline's `ready_profile`, and prints `note_line` for each line that this gives. Then it checks every point again and prints that check, and its exit code follows that check.
5. Making the profile ready again adds it to the engine's known profiles, wires it in its own wired folder for each of its brands, writes its launchers, and removes the launchers of profiles whose folders are gone. It writes only in the profile's `.local/` and the engine's `.local/`. It never changes the profile's own files, a project's profile, a project's wired folder, the home folder, or anything of the machine.

The points that the repair leaves are for the architect: the Python, the profile's own files, the envs that are not set, a wired folder whose dry run reports issues, a wired folder whose project's profile is gone, and a brand whose wiring gives no launcher. Each failing sentence names what mends it.
