# The script of a check

A check's script is a Python file and runs with the Python that runs the engine. It runs in a process group of its own, with no standard input, for at most the time limit, and a script over its time limit is stopped together with every process it started. It receives the variables of the section *Variables of a check* of `forms.md`. It answers by its exit code:

- 0: the action passes.
- 2: a finding. What the script prints on standard error, then on standard output, is the message to the agent, or a line that names the check when it prints nothing.

Any other exit code, a script that is no file or cannot start, and a run over the time limit give one line that says so, and the action goes on. A brand's adapter gives a blocking finding as that agent's answer that stops the action, where the event allows it, and any other finding as context for the agent, where the event allows that.
