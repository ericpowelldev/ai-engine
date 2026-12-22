---
when: before_write
filetypes: ["recipes/**/*.md"]
on_finding: blocks
enabled: false
wiring:
  agent_brands: ["pantry"]
  platforms: ["mac", "linux"]
---

# oven-temperature

Asks whether a recipe names an oven temperature.
