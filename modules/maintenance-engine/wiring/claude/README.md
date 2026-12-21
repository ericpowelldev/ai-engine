# maintenance-engine: the wiring for Claude

This module hands nothing of its own for Claude and needs no Claude Code feature: its procedures and scripts are neutral. A wiring for Claude writes its procedures into the wired folder in Claude Code's form, as for any module, and a session starts its scripts through the engine's entry script with the line that the procedures name.

The test that proves this for Claude is `__tests__/wiring/claude/test_maintenance_wiring.py` of the module. On a temporary engine root and a temporary home, it wires a profile that loads this module and the brand's agent module, and checks that:

- The wiring has no issues, and each procedure of `procedures/` reaches the wired folder.
- Each script that a procedure names is a script of `module.json`.
- The scripted audits, started through the engine's entry script as an agent in the session starts them, find nothing on the clean engine root, and then find a fault planted in it.
