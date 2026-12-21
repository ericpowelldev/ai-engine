---
name: stock-check
description: Check the stock of the pantry.
started_by: both
---

{{INCLUDE:docs/shelf.md#Labels}}

Run {{SCRIPT:stock}} in {{ENV:PANTRY_FOLDER}}.

<!-- when: label_style=plain -->
Write plain labels.
<!-- /when -->
<!-- when: label_style=swap -->
Write swap labels.
<!-- /when -->
<!-- amendable: closing -->
Close the pantry door.
<!-- /amendable -->
