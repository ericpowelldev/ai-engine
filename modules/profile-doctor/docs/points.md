# Points

The doctor checks these points in this order. Each name is a constant of `utils/doctor/doctor_points.py`, and a wired folder's point is named by its function `wired_point_name`. No point writes.

| Point | Holds when |
|---|---|
| `PYTHON_POINT` | The Python that runs the engine is at least `MINIMUM_PYTHON_VERSION` of `baseline/scripts/python_version.py` |
| `PROFILE_POINT` | The profile resolves with no issue: its chain of profiles, its load order with a module at each entry's path, and its settings |
| `KNOWN_POINT` | The profile is one of the engine's known profiles |
| `LAUNCHERS_POINT` | Each brand that the profile lists has its recorded launcher, and each recorded launcher file is in the engine's launcher folder |
| `wired_point_name(brand, project_folder)` | One point per wired folder of the profile that holds a wiring's log, the profile's own first, then each project's: a dry run of its wiring for the brand, with the project's profile that its log names, reports no issue. A wired folder whose project's profile is gone fails. A brand that the profile lists with no wired folder of the profile's own fails the point named for that brand with no project |
