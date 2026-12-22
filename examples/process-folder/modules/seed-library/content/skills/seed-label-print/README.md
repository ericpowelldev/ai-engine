---
description: Print the labels for a batch of packets. Use before a swap.
input: the batch name
---

# Seed label print

Count the packets of the batch first, then print one label for each.

Write each plant's name by {{FILE:~shared/plant-names.md}}.

A label holds the fields of this shape, and leaves out each field that the label's style does not show:

```typescript
type SeedLabel = {
  plant: string;
  harvestYear?: number;
  donorInitials?: string;
  swapTable?: number;
};
```

<!-- amendable: Checks -->
Read each printed label once against its packet.
<!-- /amendable -->
