---
description: How a day at the seed library runs, the part on packing.
wiring:
  agent_roles: ["workers"]
---

Pack each order by its label.

<!-- when: order_slips=true -->
Put the slip on top.
<!-- /when -->
<!-- when: order_slips=false -->
Write the order on the box.
<!-- /when -->
