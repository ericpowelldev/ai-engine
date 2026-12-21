---
description: Set out the tables for the swap.
input: the number of tables
trigger: by_name
---

# Prepare tables

Set out the tables as `swap-notes.md` says.

Record each table as it is set out, in this shape, numbered in the order of the row:

```typescript
type SwapTable = {
  number: number;
  plantFamily: string;
};

const nextTableNumber = (tables: SwapTable[]): number => tables.length + 1;
```
