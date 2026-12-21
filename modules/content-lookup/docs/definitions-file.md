# The definitions file

In the write phase, the module writes into the wired folder, at the path that `utils/lookup/definitions_file.py` names, one list of definitions. Each definition holds its content-type, its name, the folder and the label of the module that brings it, whether it is in effect, and its fields.

The items in effect are:

- each entry of the routed content, by its content-type;
- each procedure, under the content-type `procedures`, with its description, its body, its input, its keys per brand, and who may start it when that is set;
- each piece loaded on demand that no entry has, or that a module other than the entry's own brings in its place, with its description, its body, and its file patterns.

When a later module replaces an item of the same content-type and name, the replaced item stays in the contributions of the write phase, and the file holds one definition per module that brings the item: the replaced ones in load order, then the one in effect. Of a module that brought several such items, only its last is in the file. A replaced item whose content-type and name have nothing in effect is left out. A replaced entry is in the file whatever its routing.

The definition in effect is as the content steps left it. A replaced entry or procedure is as its module brought it, before the content steps, and a replaced piece loaded on demand is as the content steps left it.
