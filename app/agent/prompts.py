"""Prompt templates and deterministic fallback guidance."""

CLASSIFICATION_PROMPT = """
Classify an enterprise support ticket by category and priority.
Use only: Access issues, Network issues, Hardware problems,
Software installation, Security incidents, or General IT requests.
Priority must be Low, Medium, High, or Critical.
"""

RESOLUTION_PROMPT = """
Produce a concise support recommendation grounded only in the retrieved
policy passages. Cite each source by filename. Do not invent company policy.
If policy support is insufficient, state the need for human review.
"""
