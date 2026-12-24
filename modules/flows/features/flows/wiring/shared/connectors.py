"""Connectors file of the feature `flows` for every brand."""

# IMPORTS ---------------------------------------------------------------- #

from . import flow_files, flow_parts, flow_skills

# CONSTANTS ---------------------------------------------------------------- #

HAND = [flow_skills.hand_flows, flow_parts.hand_status_line_part, flow_files.hand_starting_flow]
CONTENT_STEPS = [flow_files.point_to_flow_documents]
WRITE = [flow_parts.hand_orientation_parts, flow_files.write_flow_documents, flow_files.write_flow_settings]
