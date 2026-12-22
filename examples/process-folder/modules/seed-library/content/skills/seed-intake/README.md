---
description: Log the seeds that a member returns from their harvest, one packet at a time, and label each packet.
triggered_by: architect
input: the member's name
---

# Seed intake

A member hands in seeds from their harvest. Log each packet, label it, then show the catalogue.

Write each plant's name by {{FILE:~shared/plant-names.md}}.

1. For each packet, note its variety, its harvest year, and its donor.
2. Set aside a packet whose seeds are damp or mixed, and tell the member why.
3. Add each logged variety to the catalogue file, one variety per line.
<!-- when: label_style=plain -->
4. Label each logged packet with the plant's name.
<!-- /when -->
<!-- when: label_style=dated -->
4. Label each logged packet with the plant's name, the harvest year, and the donor's initials.
<!-- /when -->
<!-- when: label_style=swap -->
4. Label each logged packet with the plant's name, the harvest year, the donor's initials, and the number of its swap table.
<!-- /when -->
5. Print the catalogue with `{{SCRIPT:list_catalogue}} <catalogue file>`, and report the packets logged and the packets set aside.
