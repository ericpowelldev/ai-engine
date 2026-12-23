# Cleanup

The feature `cleanup` removes the session folders that are no longer used, at the start of a session. A session's folder is in the profile's sessions folder, and its name starts with the time it was made (`values.md`). The code is `features/cleanup/cleanup.py`.

A start of a session does two things:

1. It writes the file `used` in the session's own folder, when there is one.
2. It removes each other session folder that was made more than `cleanup.unused_days` days ago and in which no file, at any depth, was written since that limit.

The times of folders do not count, so removing a file from a folder is no use of it. A folder with no file in it is judged by the time in its name alone. Only the folders whose name is old enough are opened. No link is followed: a link inside a removed folder is removed as a link. What cannot be read or removed stays, a folder of another name is never touched, and no problem stops the session's start. A start without a valid session identifier removes nothing.
