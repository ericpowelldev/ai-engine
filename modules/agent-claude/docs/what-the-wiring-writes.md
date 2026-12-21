# What the wiring writes and installs

When a profile is wired for the brand, the module's `wiring/<brand>/`:

- writes each procedure as a file that the architect or the agent starts by name. The file states the procedure's `input` as the hint of what it is started with, and the keys of the procedure's group for the brand under `brand_keys`.
- writes the always-on text as the agent's instruction file.
- writes each piece of content loaded on demand as a file that the agent loads by name. While the pointers are on, a piece with file patterns also gets a pointer file, which names the piece whenever the agent works on a matching file.
- installs into the wired folder each add-on that the written settings enable and the wired folder lacks, within a time budget. An add-on whose install failed is tried again the next day.

`wiring/<brand>/README.md` gives the exact start of the brand, each file the wiring writes, the settings merge, the installing of add-ons, and the shape of each of the brand's handoffs.
