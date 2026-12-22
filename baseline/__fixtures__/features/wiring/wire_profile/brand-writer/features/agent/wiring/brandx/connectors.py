"""Connectors file of the fixture module brand-writer for the invented brand brandx: it hands the launch facts, writes the names of skills and the texts of the session in a made-up form, and lists the measured loads."""

# IMPORTS ---------------------------------------------------------------- #

import json

from baseline.features.launching.launch_facts import LAUNCH_FACTS_HANDOFF
from baseline.features.placeholders.placeholders import write_skill_names
from baseline.features.wired_folder.writer import PART_ALWAYS_ON, PART_BODY, Load

# CONSTANTS ---------------------------------------------------------------- #

ALWAYS_ON_FILE = "ALWAYS.txt"
LOADS_FILE = "loads.json"
POINTERS_FILE = "pointers.txt"
SKILLS_FOLDER = "skills"

LAUNCH_FACTS = {"program": "brandx-agent", "config_folder_variable": "BRANDX_HOME"}

# CORE - LAUNCH FACTS AND SKILL NAMES ---------------------------------------------------------------- #


def hand_launch_facts(context):
    """Hand what launching the brand's agent needs."""
    context.handoffs.hand(LAUNCH_FACTS_HANDOFF, dict(LAUNCH_FACTS))


def fill_skill_names(text, facts, issues):
    """Write each named skill in the brand's form `/<name>`."""
    return write_skill_names(text, facts, lambda name: "/" + name)


def write_skills(context):
    """Write each skill, and one pointer line per skill with file patterns."""
    pointers = []
    for name, skill in context.texts.skills.items():
        text = f"{skill.description}\ntriggered by: {skill.triggered_by}\n\n{skill.body}\n"
        context.writer.write(f"{SKILLS_FOLDER}/{name}.txt", text, Load(skill.content_type, PART_BODY, skill.module))
        if skill.filetypes:
            pointers.append(f"{name}: {', '.join(skill.filetypes)}")
    if pointers:
        context.writer.write(POINTERS_FILE, "\n".join(pointers) + "\n")


def write_always_on(context):
    """Write the always-on text into the file that the agent always reads."""
    context.writer.write(ALWAYS_ON_FILE, context.texts.always_on + "\n", Load("always_on", PART_ALWAYS_ON))


def write_loads(context):
    """List the measured loads of the run."""
    loads = [[load.path, load.module, load.content_type, load.part] for load in context.measured_loads]
    context.writer.write(LOADS_FILE, json.dumps(loads))


HAND = [hand_launch_facts]
WRITE = [write_skills, write_always_on]
MEASURE = [write_loads]
CONTENT_STEPS = [fill_skill_names]
