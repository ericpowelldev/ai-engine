---
when: after_shell
on_finding: pauses
needs: ["old_text"]
enabled: false
---

# late-pause

Asks for a pause and a text at a time that allows neither.
