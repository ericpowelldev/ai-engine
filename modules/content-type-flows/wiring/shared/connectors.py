"""Connectors file of content-type-flows for every brand."""

# IMPORTS ---------------------------------------------------------------- #

from . import flow_documents, flow_settings_file, flow_status_part, handed_flows

# CONSTANTS ---------------------------------------------------------------- #

HAND = [handed_flows.hand_flows, flow_status_part.hand_flow_status_part]
WRITE = [flow_documents.write_flow_documents, flow_settings_file.write_flow_settings]
