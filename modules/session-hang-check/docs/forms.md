# Forms read

- **The transcript reader:** a place handed for the brand being wired, in the form of `lib/forms/transcript_reader.py`: the brand and the absolute path of a Python file that reads that brand's transcripts into the library's neutral model, with each worker's transcript. When several are handed for the brand, the last one counts.
- **The wake adapter:** the brand's wake adapter, which runs a watcher and wakes the session with the watcher's message. `wiring/<brand>/README.md` says how the brand's wiring finds it.

`lib/docs/watchers.md` states how a watcher uses both.
