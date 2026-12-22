"""Connectors file of a test: hands a skill for each value of `triggered_by`, and a piece of the always-on text that refers to them."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path

from lib.forms.always_on_text import ALWAYS_ON_TEXT
from lib.forms.skill import SKILL, build_skill

# CORE - HANDING ---------------------------------------------------------------- #


def hand_day(context) -> None:
    """Hand the skills and the piece of the always-on text."""
    folder = str(Path(context.module_folder, "content", "skills", "count-till"))
    skills = [
        build_skill("count-till", "Count the till.", "Run {{SCRIPT:count}}.", folder=folder, filetypes=["till/*.md"]),
        build_skill("open-shop", "Open the shop.", "Turn on the lights.", triggered_by="architect"),
        build_skill("dough-facts", "How dough behaves.", "Dough rests.", triggered_by="agent"),
        build_skill("weigh-flour", "Weigh the flour.", "Use the scale.", triggered_by="skills"),
    ]
    for skill in skills:
        context.handoffs.hand(SKILL, skill)
    text = "Start with {{SKILL:open-shop}}, then {{SKILL:count-till}}, {{SKILL:dough-facts}}, and {{SKILL:weigh-flour}}."
    context.handoffs.hand(ALWAYS_ON_TEXT, {"text": text, "place": 0})


HAND = [hand_day]
