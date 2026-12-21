# Settings changed outside the wiring

When an agent settings document applies, the brand's agent module keeps a copy of the settings that the settings file is written from, beside it in the wired folder. In the next wiring, when the settings file on disk differs from the one that wiring wrote, it is compared with that copy by value:

- Objects key by key: a key that was removed or added is one difference.
- Lists as sets: each item that was removed or added is one difference, at the path of the list.
- Any other value: a changed value is one difference. Values are equal when their JSON forms are equal, so `1` and `true` differ.

Each difference whose dotted path no `ignore` pattern matches is a wiring issue that names the path and the change, and so is a settings file that was removed or holds no JSON object. A pattern matches the whole path. The settings file is then written again from the documents and the other modules' entries, so a change made outside stays only in the issue, which says to move it into an agent settings document. The settings file is claimed against outside changes, so that no other report of changes covers it.
