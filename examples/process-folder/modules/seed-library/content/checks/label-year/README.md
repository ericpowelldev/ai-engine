---
when: before_write
on_finding: blocks
rule: cataloguing-label-file-year
filetypes: ["labels/**/*.txt"]
---

# label-year

Does the name of the label file being written hold a four-digit harvest year?
