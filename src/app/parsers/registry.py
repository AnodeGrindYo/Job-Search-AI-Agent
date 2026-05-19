"""
Parser registry for supported sources.

Maps registered source names to their corresponding parser functions.
New parsers should be added here when a source-specific implementation exists.
"""
from .aijobs_com import parse_aijobs_com
from .aijobs_tech import parse_aijobs_tech
from .ashby_api_parser import parse_ashby_api
from .generic_ats_parser import parse_generic_ats
from .greenhouse_api_parser import parse_greenhouse_api
from .indeed_fr_parser import parse_indeed_fr
from .lever_api_parser import parse_lever_api
from .remoteok_parser import parse_remoteok
from .remotive_parser import parse_remotive
from .remoterocketship import parse_remoterocketship
from .weworkremotely import parse_weworkremotely
from .wttj_parser import parse_wttj

# Sources sharing identical HTML structure with aijobs_tech (same job-listing
# selectors), treated as separate entries for source tracking purposes.
_AIJOBS_TECH_COMPATIBLE_SOURCES = frozenset(
    {
        "aijobs.tech",
        "aijobs.net",
        "ai-jobs.net",
    }
)

_REGISTRY: dict = {
    "remote rocketship": parse_remoterocketship,
    "aijobs.com": parse_aijobs_com,
    "ashby_api": parse_ashby_api,
    "greenhouse_api": parse_greenhouse_api,
    "ai_jobs_net": parse_aijobs_tech,
    "ai_jobs_net_search": parse_aijobs_tech,
    "indeed france": parse_indeed_fr,
    "indeed_fr": parse_indeed_fr,
    "indeed_fr_search": parse_indeed_fr,
    "lever_api": parse_lever_api,
    "remoteok": parse_remoteok,
    "remoteok_dev": parse_remoteok,
    "remotive": parse_remotive,
    "remotive_softwaredev": parse_remotive,
    "we work remotely": parse_weworkremotely,
    "welcome to the jungle": parse_wttj,
    "welcometothejungle": parse_wttj,
    "wttj_jobs": parse_wttj,
    # Generic ATS/careers fallback parser — used for promoted sources whose
    # domain matches a known ATS pattern or has no specific parser available.
    "generic_ats_parser": parse_generic_ats,
}

# Source types that should be parsed with the LLM extraction pipeline
# instead of hand-coded CSS parsers.
_LLM_PARSEABLE_SOURCE_TYPES = frozenset({"company_careers"})


def get_parser_for_source(source_name: str, *, parser_name: str | None = None):
    """Return the parser function for the given source name, or None if unsupported.

    Parameters
    ----------
    source_name:
        The ``source_name`` field of the source registry record.
    parser_name:
        Optional ``parser_name`` field from the source registry record.
        Used as a fallback lookup key when ``source_name`` does not match
        any registered parser.  This allows promoted sources whose name is
        their domain (e.g. ``"mycompany.fr"``) to be resolved to a generic
        parser via the ``parser_name`` DB column.
    """
    normalized = source_name.strip().lower()
    if normalized in _AIJOBS_TECH_COMPATIBLE_SOURCES:
        return parse_aijobs_tech
    result = _REGISTRY.get(normalized)
    if result is not None:
        return result
    if parser_name:
        return _REGISTRY.get(parser_name.strip().lower())
    return None


def is_llm_parseable_source(source_type: str) -> bool:
    """Return True if the source type uses LLM-based extraction."""
    return source_type.strip().lower() in _LLM_PARSEABLE_SOURCE_TYPES
