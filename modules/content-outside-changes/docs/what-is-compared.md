# What is compared

- Each file of the previous log that has a fingerprint is compared with the file on disk. A different file is `changed`, and a missing one is `removed`.
- Each top-level folder of the wired folder that holds a logged file is walked through its whole tree, and each file that the log does not list is `added`.
- The root of the wired folder is never walked, since an agent writes its own files there. A logged file at the root is still compared.
- A leftover temporary file of a whole write is never compared.

A wired folder with no previous log has no outside change.
