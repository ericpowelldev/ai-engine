# Tiers

The feature `tiers` writes one worker for each tier and one explorer. The tiers' names are `WORKER_TIERS` of the engine's library (`lib/forms/worker_tiers.py`), from the smallest to the largest, so that any module sets something per tier by the same names. The higher the tier, the more reasoning its tasks need. The explorer is the worker of the smallest tier with no tools that write, and it carries the parts of the smallest tier and takes its model and effort.

## The parts each tier carries

Any module hands a part for a worker in the handed form `worker_part`, with its content-type. The option `tiers.tier_content_types` lists, by tier, the content-types whose parts that tier's worker carries, in the order handed. A tier left out of the option, or given an empty list, carries no part. A content-type name is lowercase letters and digits joined by single hyphens.

- By default, every tier carries the rules and terms of the activities and the glossary, the instructions, and the place for temporary files, each while a loaded module hands it. A profile that states the option gives each tier its whole list, so it lists `instructions` and `temporary-files` too where a tier is to carry them.
- A worker gets no always-on text of the main session, so what it needs of that text reaches it only as a part, or in its brief.
- A handed value out of the form `worker_part` is a wiring issue and is left out. The other parts are carried.
- A key of the option that names no tier is a wiring issue and is ignored.
- A tier whose entry is not a list of content-type names gets no worker, with a wiring issue. When that tier is the smallest, the explorer is left out too. Every other tier gets its worker.
- An option that is not an object is a wiring issue, and every worker is written with no part.

## The lead of a worker

The text of each worker opens with its lead, before its parts: what the worker is, how it works, and what it reports. The lead of a tier's worker and that of the explorer are in `features/tiers/wiring/shared/worker_leads.py`, and the size of a report is the limit `workers.report`.

A definition leaves out the tools that a worker has no use for. The tool that starts a worker is one of them while the feature `limits` and its option `limits.guard` are on. Each brand's wiring names them.

## The model and effort of each tier

The option `tiers.brand_tiers` holds, by brand, then by tier, a `model` and an `effort`, laid over that brand's own defaults for the tier. An empty `effort` takes the default away, so the worker of that tier states no effort. Only that brand's wiring reads its group. A group that is not an object keyed by tiers is a wiring issue, and every tier keeps its default. A tier whose entry cannot be used gets no worker, with a wiring issue.

The `README.md` of each brand's folder `features/tiers/wiring/<brand>/` gives that brand's defaults, the files its wiring writes, and the brand's features that it uses.

## The guidance on tiers and briefs

A session of a brand whose wiring defines the workers has it as a piece of the always-on text at the place that the option `tiers.place` sets: to give each task to the worker of the smallest tier that can reason it through, and which tiers there are. A second paragraph says how a brief is written: its parts, its size from the limit `workers.brief`, and what goes under its files. The wording is in `features/tiers/wiring/shared/tier_guidance.py`, and the names of the parts are `BRIEF_PARTS` of `features/limits/limit_rules.py`, by which a brief is also checked (`limits.md`). A brand's wiring shows the purpose of each tier, from `TIER_PURPOSES` of the same file.
