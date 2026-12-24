---
when: before_write
on_finding: pauses
filetypes: ["labels/**/*.txt"]
needs: ["new_text", "prompt"]
enabled: false
---

# label-draft

Asks whether a label being written names a batch that the person's latest message does not name.
