---
description: "Write a quote for a catering order: use when a customer asks for a price."
input: the customer's order
triggered_by: architect
wiring:
  claude:
    allowed_tools: Read, Write
---

# Catering quote

Read `prices.md`, then write the quote in the form of {{FILE:form.md}}. See [the prices](prices.md#bulk) and `notes.md`.

<!-- amendable: Discount -->
Friends get a discount.
<!-- /amendable -->
