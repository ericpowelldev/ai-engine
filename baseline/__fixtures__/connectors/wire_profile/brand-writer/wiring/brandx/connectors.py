"""Connectors file of the fixture module brand-writer for the invented brand brandx: it hands the launch facts, fills procedure names, writes the contributions in a made-up form, and lists the measured loads."""

# IMPORTS ---------------------------------------------------------------- #

import json
import re

from baseline.launching.launch_facts import LAUNCH_FACTS_HANDOFF
from baseline.wired_folder.writer import PART_ALWAYS_ON, PART_BODY, Load

# CONSTANTS ---------------------------------------------------------------- #

PROCEDURE_NAME = re.compile(r"\{\{PROCEDURE:([^{}\s]+)\}\}")

ALWAYS_ON_FILE = "ALWAYS.txt"
LOADS_FILE = "loads.json"
POINTERS_FILE = "pointers.txt"
PROCEDURES_FOLDER = "commands"
ON_DEMAND_FOLDER = "on-demand"

LAUNCH_FACTS = {"program": "brandx-agent", "config_folder_variable": "BRANDX_HOME"}

# CORE - LAUNCH FACTS AND PROCEDURE NAMES ---------------------------------------------------------------- #


def hand_launch_facts(context):
    """Hand what launching the brand's agent needs."""
    context.handoffs.hand(LAUNCH_FACTS_HANDOFF, dict(LAUNCH_FACTS))


def fill_procedure_names(text, facts, issues):
    """Write each named procedure as the brand's command form `/<name>`."""
    return PROCEDURE_NAME.sub(lambda match: "/" + match.group(1), text)


def write_procedures(context):
    """Write each procedure as one command file."""
    for name, procedure in context.contributions.procedures.items():
        text = f"{procedure.description}\nstarted by: {procedure.started_by or 'anyone'}\n\n{procedure.body}"
        context.writer.write(f"{PROCEDURES_FOLDER}/{name}.txt", text, Load("procedures", PART_BODY))


def write_always_on(context):
    """Write the always-on text into the file that the agent always reads."""
    context.writer.write(ALWAYS_ON_FILE, context.contributions.always_on + "\n", Load("always_on", PART_ALWAYS_ON))


def write_on_demand(context):
    """Write each piece loaded on demand, and one pointer line per piece with its file patterns."""
    pointers = []
    for piece in context.contributions.on_demand:
        context.writer.write(f"{ON_DEMAND_FOLDER}/{piece.content_type}/{piece.name}.txt", piece.body + "\n", Load(piece.content_type, PART_BODY))
        pointers.append(f"{piece.name}: {piece.description} ({', '.join(piece.filetypes)})")
    if pointers:
        context.writer.write(POINTERS_FILE, "\n".join(pointers) + "\n")


def write_loads(context):
    """List the measured loads of the run."""
    loads = [[load.path, load.module, load.content_type, load.part] for load in context.measured_loads]
    context.writer.write(LOADS_FILE, json.dumps(loads))


HAND = [hand_launch_facts]
WRITE = [write_procedures, write_always_on, write_on_demand]
LAST = [write_loads]
CONTENT_STEPS = [("fill", fill_procedure_names)]
