# Doctor script

`engine.py run engine:modules/profile-doctor doctor [--profile <folder>] [--repair]` checks a profile on this machine: the profile given with `--profile`, else the session's.

- It prints one line per point, then a closing line, built by `point_line` and `closing_line` of `utils/doctor/doctor_points.py`. A failing point's sentence names what mends it.
- It exits with 0 when every point holds, with `FAILURE_EXIT_CODE` when one does not, and with `USAGE_EXIT_CODE` when no profile can be checked, after one line that says why (both constants of `baseline/scripts/script_output.py`).
- Without `--repair` it writes nothing. With `--repair` it first mends what making the profile ready again mends, as `repair.md` describes.
