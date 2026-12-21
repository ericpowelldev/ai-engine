# The report and the start of a session

The report has the part `issues`, which lists the issues of the wiring, then each part that a loaded module hands for the report, in the order handed, then the part `entry documents`. A part is a text, or a module's script that runs at the start of the session with the folder the session started in as its last argument, and whose output is the part.

At the start of a session, the brand's action does these steps in order:

1. It reads the folder the session works in, the session's identifier, and how the session starts from the event's input.
2. When a launcher started the session on this wired folder and the session starts or resumes, the launcher wired the profile a moment before, so the issues are those of the wiring's log. Otherwise, the profile is wired again, and the issues are those of that run.
3. It reads the parts file that the wiring wrote, and runs each script part with the folder, the session's wired folder, brand, and identifier set in its environment.
4. It prints the report, with each part cut to the size limit.

A report that cannot be made prints one line in its place, and the session starts anyway.
