"""The model and the reasoning effort that each worker tier means for Claude: the defaults, laid under the group of this brand in the option `brand_tiers`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from lib.forms.worker_tiers import WORKER_TIERS, worker_tier_problem

# CONSTANTS ---------------------------------------------------------------- #

BRAND_TIERS_OPTION = "brand_tiers"
MODEL_KEY = "model"
EFFORT_KEY = "effort"

# The model and effort of each tier, by its name. An empty effort leaves the agent's own default.
DEFAULT_TIER_MODELS = {
    "xs": {MODEL_KEY: "haiku", EFFORT_KEY: "low"},
    "sm": {MODEL_KEY: "sonnet", EFFORT_KEY: "low"},
    "md": {MODEL_KEY: "sonnet", EFFORT_KEY: ""},
    "lg": {MODEL_KEY: "opus", EFFORT_KEY: ""},
    "xl": {MODEL_KEY: "opus", EFFORT_KEY: "xhigh"},
}

# The efforts that a worker's definition may state, the empty one stating none.
EFFORTS = ("", "low", "medium", "high", "xhigh", "max")

# HELPERS ---------------------------------------------------------------- #


def tier_entry_problem(entry: Any) -> Optional[str]:
    """Return what is wrong with one tier's entry after the defaults: a model as a text with something in it, and an effort of `EFFORTS`."""
    if not isinstance(entry, dict):
        return "its entry is not an object"
    model = entry.get(MODEL_KEY)
    if not isinstance(model, str) or not model.strip():
        return f"its {MODEL_KEY} is not a text with something in it"
    if entry.get(EFFORT_KEY) not in EFFORTS:
        return f"its {EFFORT_KEY} is not one of {', '.join(repr(effort) for effort in EFFORTS)}"
    return None


def brand_group(options: Dict[str, Any], brand: str) -> Tuple[Dict[str, Any], List[str]]:
    """Give this brand's group of the option `brand_tiers`, or an empty one with the problem when it is no object of tiers."""
    brand_tiers = options.get(BRAND_TIERS_OPTION, {})
    if not isinstance(brand_tiers, dict) or not isinstance(brand_tiers.get(brand, {}), dict):
        return {}, [f"the option {BRAND_TIERS_OPTION} has no object for {brand}, so the default of each tier is used"]
    group = brand_tiers.get(brand, {})
    problems = [f"the option {BRAND_TIERS_OPTION}.{brand}: {worker_tier_problem(tier)}, so it is ignored" for tier in group if worker_tier_problem(tier)]
    return group, problems


# CORE - TIER MODELS ---------------------------------------------------------------- #


def tier_models(options: Dict[str, Any], brand: str) -> Tuple[Dict[str, dict], List[str]]:
    """Give the model and effort of each tier that can have a worker, the brand's group laid over the defaults, and a problem for each that cannot."""
    group, problems = brand_group(options, brand)
    models: Dict[str, dict] = {}
    for tier in WORKER_TIERS:
        override = group.get(tier, {})
        entry = dict(DEFAULT_TIER_MODELS[tier], **override) if isinstance(override, dict) else override
        problem = tier_entry_problem(entry)
        if problem:
            problems.append(f"the tier {tier}: {problem}, so it gets no worker")
            continue
        models[tier] = entry
    return models, problems
