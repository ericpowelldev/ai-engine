---
description: "Write a quote for a catering order: use when a customer asks for a price."
input: the customer's order
trigger: manual
wiring:
  claude:
    allowed_tools: Read, Write
---

# Catering quote

Read `pricing-background.md`, then write the quote. See [the prices](pricing-background.md#bulk) and `notes.md`.
