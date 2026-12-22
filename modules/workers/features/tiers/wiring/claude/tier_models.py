"""The model and the reasoning effort that each worker tier means for Claude: the defaults, laid under the group of this brand in the option `tiers.brand_tiers`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from functools import partial
from typing import Any, Dict, List, Mapping, Optional, Tuple

from lib.forms.worker_tiers import WORKER_TIERS, worker_tier_problem
from lib.options.settings_file import OptionCheck, check_options

from ..shared.tier_parts import OPTION_GROUP

# CONSTANTS ---------------------------------------------------------------- #

BRAND_TIERS_OPTION = "brand_tiers"
MODEL_KEY = "model"
EFFORT_KEY = "effort"

# The model and effort of each tier, by its name. An empty effort leaves the agent's own default.
DEFAULT_TIER_MODELS = {
    "xs": {MODEL_KEY: "haiku", EFFORT_KEY: "medium"},
    "sm": {MODEL_KEY: "sonnet", EFFORT_KEY: "medium"},
    "md": {MODEL_KEY: "sonnet", EFFORT_KEY: "high"},
    "lg": {MODEL_KEY: "opus", EFFORT_KEY: "high"},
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


def has_brand_group(brand: str, value: Any) -> bool:
    """Tell whether a value of the option `tiers.brand_tiers` is usable for a brand: an object whose group for the brand, when it has one, is an object keyed by tiers."""
    if not isinstance(value, dict):
        return False
    group = value.get(brand, {})
    return isinstance(group, dict) and not any(worker_tier_problem(tier) for tier in group)


# CORE - TIER MODELS ---------------------------------------------------------------- #


def tier_models(options: Mapping[str, Any], brand: str, defaults: Mapping[str, Any]) -> Tuple[Dict[str, dict], List[str]]:
    """Give the model and effort of each tier that can have a worker, the brand's group laid over the defaults, and a problem for each that cannot. An option `tiers.brand_tiers` that is unusable for the brand takes its default, with a problem."""
    checks = {BRAND_TIERS_OPTION: OptionCheck(partial(has_brand_group, brand), f"an object whose group for {brand} is an object keyed by tiers")}
    checked = check_options(options, checks, defaults, OPTION_GROUP)
    group = checked.values[BRAND_TIERS_OPTION].get(brand, {})
    problems = list(checked.problems)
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
