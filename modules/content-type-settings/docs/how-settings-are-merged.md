# How settings are merged

For each `enforce` group of each document, in load order and each document's groups in order, a brand's wiring hands one settings entry, with the group's `replace`, to that brand's settings file. That file joins them with the settings entries of other modules: objects merge key by key, lists join with no item repeated, a later value of any other kind replaces an earlier one, and each `replace` path is set to the list of its entry alone.
