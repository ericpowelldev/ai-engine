# Launching Claude

Create a profile for Claude with one call, from any folder:

```
python3 "<engine>/engine.py" create-profile --folder <process folder>/profiles/<name> --name <name>
```

The call wires the profile and writes its launcher, `claude-<profile name>`. Arguments after the launcher's name go to Claude's program.

The launch facts name the program `claude` and the variable `CLAUDE_CONFIG_DIR`, which a launch sets to the wired folder, so that Claude reads its files from there. The desktop app reads the same variable.

`product-words.json` lists the words of Claude's product and the names that its program reads, such as its tools and events, which no neutral part of the engine uses (`lib/forms/forms.md`).
