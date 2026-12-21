# How settings are merged

For each `enforce` group of each document, in load order and each document's groups in order, a brand's wiring hands one settings entry, with the group's `replace`, to that brand's settings file. The brand's settings file joins them with the settings entries of other modules, by the merge that the brand's agent module documents.
