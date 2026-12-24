# Tiers

The feature `tiers` writes one worker for each tier and one explorer. The tiers' names are `WORKER_TIERS` of the engine's library (`lib/forms/worker_tiers.py`), from the smallest to the largest, so that any module sets something per tier by the same names. The higher the tier, the more reasoning its tasks need. The explorer is the worker of the smallest tier with no tools that write, and it carries the parts of the smallest tier and takes its model and effort.

## The parts each tier carries

Any module hands a part for a worker in the handed form `worker_part`, with its content-type. The option `tiers.tier_content_types` lists, by tier, the content-types whose parts that tier's worker carries, in the order handed. A tier left out of the option, or given an empty list, carries no part. A content-type name is lowercase letters and digits joined by single hyphens.

- A handed value out of the form `worker_part` is a wiring issue and is left out. The other parts are carried.
- A key of the option that names no tier is a wiring issue and is ignored.
- A tier whose entry is not a list of content-type names gets no worker, with a wiring issue. When that tier is the smallest, the explorer is left out too. Every other tier gets its worker.
- An option that is not an object is a wiring issue, and every worker is written with no part.

## The model and effort of each tier

The option `tiers.brand_tiers` holds, by brand, then by tier, a `model` and an `effort`, laid over that brand's own defaults for the tier. An empty `effort` takes the default away, so the worker of that tier states no effort. Only that brand's wiring reads its group. A group that is not an object keyed by tiers is a wiring issue, and every tier keeps its default. A tier whose entry cannot be used gets no worker, with a wiring issue.

The `README.md` of each brand's folder `features/tiers/wiring/<brand>/` gives that brand's defaults, the files its wiring writes, and the brand's features that it uses.

## The guidance on which tier fits a task

A session of a brand whose wiring defines the workers has it as a piece of the always-on text at the place that the option `tiers.place` sets: to give each task to the worker of the smallest tier that can reason it through, and which tiers there are. Its wording is `GUIDANCE_TEXT` of `features/tiers/wiring/shared/tier_guidance.py`. A brand's wiring shows the purpose of each tier, from `TIER_PURPOSES` of the same file.
