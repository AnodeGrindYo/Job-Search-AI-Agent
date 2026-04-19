from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .registry import (
    RegisteredSource,
    SourceDefinition,
    SourceDefinitionConflictError,
    SourceRegistryRepository,
)


CURATED_SOURCE_DEFINITIONS = (
    # -----------------------------------------------------------------------
    # French market – general job boards
    # -----------------------------------------------------------------------
    SourceDefinition(
        source_name="France Travail",
        source_type="job_board",
        root_url="https://candidat.francetravail.fr/offres/recherche",
        access_mode="html",
        parser_name="france_travail_search",
        status="pending",
        notes="Broad developer-role coverage in France.",
    ),
    SourceDefinition(
        source_name="APEC",
        source_type="job_board",
        root_url="https://www.apec.fr/candidat/recherche-emploi.html/emploi",
        access_mode="html",
        parser_name="apec_search",
        status="pending",
        notes="Cadre and technical role discovery, Toulouse scope.",
    ),
    SourceDefinition(
        source_name="Welcome to the Jungle",
        source_type="job_board",
        root_url="https://www.welcometothejungle.com/fr/jobs",
        access_mode="html",
        parser_name="wttj_jobs",
        status="pending",
        notes="Modern tech-company listings in France.",
    ),
    SourceDefinition(
        source_name="HelloWork",
        source_type="job_board",
        root_url="https://www.hellowork.com/fr-fr/emploi/recherche.html",
        access_mode="html",
        parser_name="hellowork_search",
        status="pending",
        notes="Large French generalist board, strong on tech.",
    ),
    SourceDefinition(
        source_name="Cadremploi",
        source_type="job_board",
        root_url="https://www.cadremploi.fr/emploi/liste_offres",
        access_mode="html",
        parser_name="cadremploi_search",
        status="pending",
        notes="Cadre-level French job board, good for senior tech roles.",
    ),
    SourceDefinition(
        source_name="LesJeudis",
        source_type="job_board",
        root_url="https://www.lesjeudis.com/recherche",
        access_mode="html",
        parser_name="lesjeudis_search",
        status="pending",
        notes="French IT-specialized job board.",
    ),
    SourceDefinition(
        source_name="Jobijoba",
        source_type="job_board",
        root_url="https://www.jobijoba.com/fr/",
        access_mode="html",
        parser_name="jobijoba_search",
        status="pending",
        notes="French job aggregator with broad IT coverage.",
    ),
    SourceDefinition(
        source_name="Free-Work",
        source_type="job_board",
        root_url="https://www.free-work.com/fr/tech-it/jobs",
        access_mode="html",
        parser_name="freework_search",
        status="pending",
        notes="IT freelance and permanent roles in France.",
    ),
    SourceDefinition(
        source_name="Talent.io",
        source_type="job_board",
        root_url="https://www.talent.io/p/fr-fr/home",
        access_mode="html",
        parser_name="talentio_search",
        status="pending",
        notes="Curated tech talent marketplace, strong French presence.",
    ),
    SourceDefinition(
        source_name="ChooseYourBoss",
        source_type="job_board",
        root_url="https://www.chooseyourboss.com/offres",
        access_mode="html",
        parser_name="chooseyourboss_search",
        status="pending",
        notes="Transparent tech company listings in France.",
    ),

    # -----------------------------------------------------------------------
    # AI / tech-focused boards
    # -----------------------------------------------------------------------
    SourceDefinition(
        source_name="AIJobs.tech",
        source_type="job_board",
        root_url="https://www.aijobs.tech/fr/",
        access_mode="html",
        parser_name="aijobs_tech_fr_search",
        status="pending",
        notes="AI-focused board, French locale.",
    ),
    SourceDefinition(
        source_name="AIJobs.com",
        source_type="job_board",
        root_url="https://www.aijobs.com/",
        access_mode="html",
        parser_name="aijobs_com_search",
        status="seed",
        notes="Fixture-backed global AI jobs board, enabled as first worldwide source batch.",
    ),
    SourceDefinition(
        source_name="AIJobs.net",
        source_type="job_board",
        root_url="https://aijobs.net/",
        access_mode="html",
        parser_name="aijobs_net_search",
        status="seed",
        notes="Fixture-backed global AI jobs board, enabled as first worldwide source batch.",
    ),
    SourceDefinition(
        source_name="Hugging Face Jobs",
        source_type="job_board",
        root_url="https://apply.workable.com/huggingface/",
        access_mode="html",
        parser_name="huggingface_jobs",
        status="pending",
        notes="Hugging Face career listings, AI-focused.",
    ),
    SourceDefinition(
        source_name="ML Jobs List",
        source_type="job_board",
        root_url="https://mljobslist.com/jobs/",
        access_mode="html",
        parser_name="mljobslist_search",
        status="pending",
        notes="Machine learning specialized job board.",
    ),
    SourceDefinition(
        source_name="DataJobs.com",
        source_type="job_board",
        root_url="https://datajobs.com/",
        access_mode="html",
        parser_name="datajobs_search",
        status="pending",
        notes="Data science and analytics job board.",
    ),
    SourceDefinition(
        source_name="AI-Jobs.net",
        source_type="job_board",
        root_url="https://ai-jobs.net/",
        access_mode="html",
        parser_name="ai_jobs_net_search",
        status="pending",
        notes="AI and machine learning job aggregator.",
    ),

    # -----------------------------------------------------------------------
    # Remote-first / remote-focused boards
    # -----------------------------------------------------------------------
    SourceDefinition(
        source_name="Remote Rocketship",
        source_type="job_board",
        root_url=(
            "https://www.remoterocketship.com/fr/emplois/ingenieur-ia/?page=1"
            "&sort=DateAdded&jobTitle=AI+Engineer&locations=France"
        ),
        access_mode="html",
        parser_name="remoterocketship_ai_engineer_france_search",
        status="pending",
        notes="Remote Rocketship AI Engineer roles in France.",
    ),
    SourceDefinition(
        source_name="We Work Remotely",
        source_type="job_board",
        root_url="https://weworkremotely.com/categories/remote-programming-jobs",
        access_mode="html",
        parser_name="weworkremotely_programming",
        status="seed",
        notes="Major remote-only programming job board. Parser: weworkremotely.",
    ),
    SourceDefinition(
        source_name="We Work Remotely",
        source_type="job_board",
        root_url="https://weworkremotely.com/categories/remote-devops-sysadmin-jobs",
        access_mode="html",
        parser_name="weworkremotely_devops_sysadmin",
        status="seed",
        notes="WWR DevOps & SysAdmin remote jobs. Parser: weworkremotely.",
    ),
    SourceDefinition(
        source_name="We Work Remotely",
        source_type="job_board",
        root_url="https://weworkremotely.com/categories/remote-data-jobs",
        access_mode="html",
        parser_name="weworkremotely_data",
        status="seed",
        notes="WWR Data / AI / ML remote jobs. Parser: weworkremotely.",
    ),
    SourceDefinition(
        source_name="We Work Remotely",
        source_type="job_board",
        root_url="https://weworkremotely.com/categories/remote-product-jobs",
        access_mode="html",
        parser_name="weworkremotely_product",
        status="seed",
        notes="WWR Product remote jobs (technical product roles). Parser: weworkremotely.",
    ),
    SourceDefinition(
        source_name="We Work Remotely",
        source_type="job_board",
        root_url="https://weworkremotely.com/remote-jobs",
        access_mode="html",
        parser_name="weworkremotely_all",
        status="seed",
        notes="WWR all remote jobs (full listing). Parser: weworkremotely.",
    ),
    SourceDefinition(
        source_name="RemoteOK",
        source_type="job_board",
        root_url="https://remoteok.com/remote-dev-jobs",
        access_mode="html",
        parser_name="remoteok_dev",
        status="pending",
        notes="Remote dev jobs aggregator.",
    ),
    SourceDefinition(
        source_name="Working Nomads",
        source_type="job_board",
        root_url="https://www.workingnomads.com/jobs?category=development",
        access_mode="html",
        parser_name="workingnomads_dev",
        status="pending",
        notes="Digital nomad remote development jobs.",
    ),
    SourceDefinition(
        source_name="Remotive",
        source_type="job_board",
        root_url="https://remotive.com/remote-jobs/software-dev",
        access_mode="html",
        parser_name="remotive_softwaredev",
        status="pending",
        notes="Curated remote software dev jobs.",
    ),
    SourceDefinition(
        source_name="FlexJobs",
        source_type="job_board",
        root_url="https://www.flexjobs.com/remote-jobs/computer-it",
        access_mode="html",
        parser_name="flexjobs_computerit",
        status="pending",
        notes="Vetted remote and flexible IT jobs.",
    ),
    SourceDefinition(
        source_name="Jobgether",
        source_type="job_board",
        root_url="https://jobgether.com/search-offers",
        access_mode="html",
        parser_name="jobgether_search",
        status="pending",
        notes="Flexible and remote job aggregator.",
    ),
    SourceDefinition(
        source_name="Remote.co",
        source_type="job_board",
        root_url="https://remote.co/remote-jobs/developer/",
        access_mode="html",
        parser_name="remoteco_developer",
        status="pending",
        notes="Curated remote developer positions.",
    ),
    SourceDefinition(
        source_name="EuroRemote",
        source_type="job_board",
        root_url="https://euroremote.com/",
        access_mode="html",
        parser_name="euroremote_search",
        status="pending",
        notes="Europe-focused remote job board.",
    ),
    SourceDefinition(
        source_name="JustRemote",
        source_type="job_board",
        root_url="https://justremote.co/remote-developer-jobs",
        access_mode="html",
        parser_name="justremote_dev",
        status="pending",
        notes="Remote developer jobs aggregator.",
    ),

    # -----------------------------------------------------------------------
    # International general boards
    # -----------------------------------------------------------------------
    SourceDefinition(
        source_name="Indeed France",
        source_type="job_board",
        root_url="https://www.indeed.fr/emplois?q=d%C3%A9veloppeur&l=Toulouse",
        access_mode="html",
        parser_name="indeed_fr_search",
        status="pending",
        notes="Indeed France, Toulouse developer search.",
    ),
    SourceDefinition(
        source_name="Glassdoor France",
        source_type="job_board",
        root_url="https://www.glassdoor.fr/Emploi/toulouse-developpeur-emplois-SRCH_IL.0,8_IC2310474_KO9,20.htm",
        access_mode="html",
        parser_name="glassdoor_fr_search",
        status="pending",
        notes="Glassdoor France, Toulouse developer listings.",
    ),
    SourceDefinition(
        source_name="LinkedIn Jobs",
        source_type="job_board",
        root_url="https://www.linkedin.com/jobs/search/?keywords=developer&location=Toulouse",
        access_mode="html",
        parser_name="linkedin_jobs_search",
        status="pending",
        notes="LinkedIn job search for developers in Toulouse area.",
    ),
    SourceDefinition(
        source_name="Monster France",
        source_type="job_board",
        root_url="https://www.monster.fr/emploi/recherche/?q=d%C3%A9veloppeur&where=Toulouse",
        access_mode="html",
        parser_name="monster_fr_search",
        status="pending",
        notes="Monster France, Toulouse developer jobs.",
    ),
    SourceDefinition(
        source_name="Talent.com France",
        source_type="job_board",
        root_url="https://fr.talent.com/jobs?k=d%C3%A9veloppeur&l=Toulouse",
        access_mode="html",
        parser_name="talent_com_fr_search",
        status="pending",
        notes="Talent.com France, Toulouse developer listings.",
    ),
    SourceDefinition(
        source_name="SimplyHired France",
        source_type="job_board",
        root_url="https://www.simplyhired.fr/search?q=d%C3%A9veloppeur&l=Toulouse",
        access_mode="html",
        parser_name="simplyhired_fr_search",
        status="pending",
        notes="SimplyHired France, Toulouse developer aggregation.",
    ),
    SourceDefinition(
        source_name="Jooble France",
        source_type="job_board",
        root_url="https://fr.jooble.org/emploi-d%C3%A9veloppeur/Toulouse",
        access_mode="html",
        parser_name="jooble_fr_search",
        status="pending",
        notes="Jooble France, Toulouse developer jobs aggregator.",
    ),

    # -----------------------------------------------------------------------
    # Startup / tech ecosystem boards
    # -----------------------------------------------------------------------
    SourceDefinition(
        source_name="AngelList / Wellfound",
        source_type="job_board",
        root_url="https://wellfound.com/jobs",
        access_mode="html",
        parser_name="wellfound_jobs",
        status="pending",
        notes="Startup-focused global jobs board.",
    ),
    SourceDefinition(
        source_name="Y Combinator Work at a Startup",
        source_type="job_board",
        root_url="https://www.workatastartup.com/jobs",
        access_mode="html",
        parser_name="workatastartup_jobs",
        status="pending",
        notes="YC-backed startup jobs board.",
    ),
    SourceDefinition(
        source_name="Hacker News Who Is Hiring",
        source_type="job_board",
        root_url="https://hnhiring.com/",
        access_mode="html",
        parser_name="hnhiring_search",
        status="pending",
        notes="HN monthly who-is-hiring aggregator.",
    ),
    SourceDefinition(
        source_name="French Tech Toulouse",
        source_type="job_board",
        root_url="https://www.frenchtoulouser.re/offres-emploi",
        access_mode="html",
        parser_name="frenchtech_toulouse",
        status="pending",
        notes="Toulouse French Tech local listings.",
    ),
    SourceDefinition(
        source_name="La French Tech",
        source_type="job_board",
        root_url="https://lafrenchtech.com/fr/les-offres-demploi/",
        access_mode="html",
        parser_name="lafrenchtech_jobs",
        status="pending",
        notes="National French Tech ecosystem job listings.",
    ),
    SourceDefinition(
        source_name="Station F Jobs",
        source_type="job_board",
        root_url="https://jobs.stationf.co/",
        access_mode="html",
        parser_name="stationf_jobs",
        status="pending",
        notes="Station F startup campus job board.",
    ),

    # -----------------------------------------------------------------------
    # Company careers aggregators / tech-specific
    # -----------------------------------------------------------------------
    SourceDefinition(
        source_name="BuiltIn",
        source_type="job_board",
        root_url="https://builtin.com/jobs/dev-engineering",
        access_mode="html",
        parser_name="builtin_deveng",
        status="pending",
        notes="BuiltIn tech company jobs, dev/engineering.",
    ),
    SourceDefinition(
        source_name="Hired",
        source_type="job_board",
        root_url="https://hired.com/",
        access_mode="html",
        parser_name="hired_search",
        status="pending",
        notes="Recruited-by-companies marketplace for tech roles.",
    ),
    SourceDefinition(
        source_name="StackOverflow Jobs",
        source_type="job_board",
        root_url="https://stackoverflow.com/jobs",
        access_mode="html",
        parser_name="stackoverflow_jobs",
        status="pending",
        notes="StackOverflow developer-focused jobs (redirect to Talent).",
    ),
    SourceDefinition(
        source_name="TopTal",
        source_type="job_board",
        root_url="https://www.toptal.com/freelance-jobs",
        access_mode="html",
        parser_name="toptal_freelance",
        status="pending",
        notes="TopTal freelance tech roles marketplace.",
    ),
    SourceDefinition(
        source_name="Otta",
        source_type="job_board",
        root_url="https://otta.com/",
        access_mode="html",
        parser_name="otta_search",
        status="pending",
        notes="Tech startup job matching platform.",
    ),
    SourceDefinition(
        source_name="Triplebyte / Karat",
        source_type="job_board",
        root_url="https://triplebyte.com/",
        access_mode="html",
        parser_name="triplebyte_search",
        status="pending",
        notes="Technical interview-first matching, now part of Karat.",
    ),
    SourceDefinition(
        source_name="Cord",
        source_type="job_board",
        root_url="https://cord.co/",
        access_mode="html",
        parser_name="cord_search",
        status="pending",
        notes="Direct messaging to tech candidates platform.",
    ),

    # -----------------------------------------------------------------------
    # ESN / consulting / services companies (French market)
    # -----------------------------------------------------------------------
    SourceDefinition(
        source_name="Apside",
        source_type="careers_site",
        root_url="https://www.apside.com/offres-emploi/",
        access_mode="html",
        parser_name="apside_careers",
        status="pending",
        notes="French ESN, developer roles.",
    ),
    SourceDefinition(
        source_name="Sopra Steria",
        source_type="careers_site",
        root_url="https://www.soprasteria.com/fr/carrieres",
        access_mode="html",
        parser_name="soprasteria_careers",
        status="pending",
        notes="Large French ESN, Toulouse presence.",
    ),
    SourceDefinition(
        source_name="Capgemini",
        source_type="careers_site",
        root_url="https://www.capgemini.com/fr-fr/carrieres/offres-d-emploi/",
        access_mode="html",
        parser_name="capgemini_careers",
        status="pending",
        notes="Global ESN, strong Toulouse presence.",
    ),
    SourceDefinition(
        source_name="Atos / Eviden",
        source_type="careers_site",
        root_url="https://jobs.atos.net/",
        access_mode="html",
        parser_name="atos_careers",
        status="pending",
        notes="Atos/Eviden, Toulouse tech hub.",
    ),
    SourceDefinition(
        source_name="CGI",
        source_type="careers_site",
        root_url="https://www.cgi.com/france/fr-fr/carrieres",
        access_mode="html",
        parser_name="cgi_careers",
        status="pending",
        notes="Large ESN, good Toulouse coverage.",
    ),

    # -----------------------------------------------------------------------
    # Aerospace / Toulouse industrial tech
    # -----------------------------------------------------------------------
    SourceDefinition(
        source_name="Airbus Careers",
        source_type="careers_site",
        root_url="https://www.airbus.com/en/careers",
        access_mode="html",
        parser_name="airbus_careers",
        status="pending",
        notes="Airbus career portal, large Toulouse employer.",
    ),
    SourceDefinition(
        source_name="Thales Careers",
        source_type="careers_site",
        root_url="https://www.thalesgroup.com/fr/candidat",
        access_mode="html",
        parser_name="thales_careers",
        status="pending",
        notes="Thales career portal, defense/aerospace, Toulouse.",
    ),
    SourceDefinition(
        source_name="Continental Automotive",
        source_type="careers_site",
        root_url="https://www.continental.com/en/career/",
        access_mode="html",
        parser_name="continental_careers",
        status="pending",
        notes="Continental automotive tech, Toulouse site.",
    ),
)


@dataclass(frozen=True, slots=True)
class SourceSeedReport:
    definition_count: int
    created_count: int
    existing_count: int
    registered_sources: tuple[RegisteredSource, ...]

    def __post_init__(self) -> None:
        if self.definition_count < 0:
            raise ValueError("definition_count must be non-negative")
        if self.created_count < 0:
            raise ValueError("created_count must be non-negative")
        if self.existing_count < 0:
            raise ValueError("existing_count must be non-negative")
        if len(self.registered_sources) != self.definition_count:
            raise ValueError(
                "registered_sources length must match definition_count"
            )
        if self.created_count + self.existing_count != self.definition_count:
            raise ValueError(
                "created_count plus existing_count must match definition_count"
            )


def _deduplicate_definitions(
    definitions: Iterable[SourceDefinition],
) -> tuple[SourceDefinition, ...]:
    unique_by_lookup_key: dict[tuple[str, str, str | None], SourceDefinition] = {}
    ordered_definitions: list[SourceDefinition] = []

    for definition in definitions:
        existing = unique_by_lookup_key.get(definition.lookup_key)
        if existing is None:
            unique_by_lookup_key[definition.lookup_key] = definition
            ordered_definitions.append(definition)
            continue

        differing_fields = existing.differing_fields(definition)
        if differing_fields:
            field_list = ", ".join(differing_fields)
            raise SourceDefinitionConflictError(
                "conflicting source seed definition for "
                f"{definition.lookup_key!r}: differing fields {field_list}"
            )

    return tuple(ordered_definitions)


def _preflight_existing_conflicts(
    repository: SourceRegistryRepository,
    definitions: tuple[SourceDefinition, ...],
) -> dict[tuple[str, str, str | None], RegisteredSource]:
    existing_by_lookup_key: dict[
        tuple[str, str, str | None], RegisteredSource
    ] = {}

    for definition in definitions:
        existing = repository.get_by_lookup_key(
            source_name=definition.source_name,
            source_type=definition.source_type,
            root_url=definition.root_url,
        )
        if existing is None:
            continue

        differing_fields = existing.definition.differing_fields(definition)
        if differing_fields:
            field_list = ", ".join(differing_fields)
            raise SourceDefinitionConflictError(
                "conflicting existing source definition for "
                f"{definition.lookup_key!r}: differing fields {field_list}"
            )

        existing_by_lookup_key[definition.lookup_key] = existing

    return existing_by_lookup_key


def seed_source_definitions(
    repository: SourceRegistryRepository,
    definitions: Iterable[SourceDefinition],
) -> SourceSeedReport:
    unique_definitions = _deduplicate_definitions(definitions)
    existing_by_lookup_key = _preflight_existing_conflicts(
        repository,
        unique_definitions,
    )
    registered_sources = repository.register_many(unique_definitions)
    created_count = sum(
        1
        for registered_source in registered_sources
        if registered_source.definition.lookup_key not in existing_by_lookup_key
    )

    return SourceSeedReport(
        definition_count=len(unique_definitions),
        created_count=created_count,
        existing_count=len(unique_definitions) - created_count,
        registered_sources=registered_sources,
    )


def seed_curated_sources(
    repository: SourceRegistryRepository,
) -> SourceSeedReport:
    return seed_source_definitions(repository, CURATED_SOURCE_DEFINITIONS)
