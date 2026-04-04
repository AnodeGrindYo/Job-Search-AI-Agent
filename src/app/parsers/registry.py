"""
Parser registry for supported sources.

Maps registered source names to their corresponding parser functions.
New parsers should be added here when a source-specific implementation exists.
"""
from .aijobs_com import parse_aijobs_com
from .aijobs_tech import parse_aijobs_tech
from .remoterocketship import parse_remoterocketship
from .weworkremotely import parse_weworkremotely

# Sources sharing identical HTML structure with aijobs_tech (same job-listing
# selectors), treated as separate entries for source tracking purposes.
_AIJOBS_TECH_COMPATIBLE_SOURCES = frozenset(
    {
        "aijobs.tech",
        "aijobs.net",
    }
)

_REGISTRY: dict = {
    "remote rocketship": parse_remoterocketship,
    "aijobs.com": parse_aijobs_com,
    "we work remotely": parse_weworkremotely,
}

# Source types that should be parsed with the LLM extraction pipeline
# instead of hand-coded CSS parsers.
_LLM_PARSEABLE_SOURCE_TYPES = frozenset({"company_careers"})


def get_parser_for_source(source_name: str):
    """Return the parser function for the given source name, or None if unsupported."""
    normalized = source_name.strip().lower()
    if normalized in _AIJOBS_TECH_COMPATIBLE_SOURCES:
        return parse_aijobs_tech
    return _REGISTRY.get(normalized)


def is_llm_parseable_source(source_type: str) -> bool:
    """Return True if the source type uses LLM-based extraction."""
    return source_type.strip().lower() in _LLM_PARSEABLE_SOURCE_TYPES
