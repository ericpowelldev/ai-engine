---
when: before_write
on_finding: blocks
filetypes: ["labels/**/*.txt"]
enabled: false
---

# label-slow

Asks nothing: it runs longer than any limit a test gives it.
