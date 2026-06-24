from fastapi import APIRouter

from app.server.routes.admin_reporting import router as admin_reporting_router
from app.server.routes.admin_sources import router as admin_sources_router
from app.server.routes.applications import router as applications_router
from app.server.routes.assistant import router as assistant_router
from app.server.routes.companies import router as companies_router
from app.server.routes.cv import router as cv_router
from app.server.routes.dashboard import router as dashboard_router
from app.server.routes.forms import router as forms_router
from app.server.routes.github_skills import router as github_skills_router
from app.server.routes.health import router as health_router
from app.server.routes.interview import router as interview_router
from app.server.routes.learning import router as learning_router
from app.server.routes.openings import router as openings_router
from app.server.routes.profile import router as profile_router
from app.server.routes.settings import router as settings_router
from app.server.routes.telemetry import router as telemetry_router
from app.server.routes.sources import (
    candidates_router,
    sources_router,
)
from app.server.routes.workflow import router as workflow_router
from app.server.routes.workflow_clarifications import (
    router as workflow_clarifications_router,
)
from app.server.routes.workflow_composite import router as workflow_composite_router
from app.server.routes.onboarding import router as onboarding_router
from app.server.routes.followup import router as followup_router
from app.server.routes.game import router as game_router
from app.server.routes.auth import admin_auth_router, router as auth_router
from app.server.routes.admin_console import router as admin_console_router
from app.server.routes.admin_llm_observability import router as admin_llm_observability_router
from app.server.routes.admin_llm_models import router as admin_llm_models_router
from app.server.routes.admin_usage import router as admin_usage_router
from app.server.routes.infra import router as infra_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(assistant_router)
api_router.include_router(admin_reporting_router)
api_router.include_router(admin_sources_router)
api_router.include_router(applications_router)
api_router.include_router(companies_router)
api_router.include_router(cv_router)
api_router.include_router(dashboard_router)
api_router.include_router(forms_router)
api_router.include_router(github_skills_router)
api_router.include_router(interview_router)
api_router.include_router(learning_router)
api_router.include_router(openings_router)
api_router.include_router(profile_router)
api_router.include_router(settings_router)
api_router.include_router(telemetry_router)
api_router.include_router(sources_router)
api_router.include_router(candidates_router)
api_router.include_router(workflow_router)
api_router.include_router(workflow_clarifications_router)
api_router.include_router(workflow_composite_router)
api_router.include_router(onboarding_router)
api_router.include_router(followup_router)
api_router.include_router(game_router)
api_router.include_router(auth_router)
api_router.include_router(admin_auth_router)
api_router.include_router(admin_console_router)
api_router.include_router(admin_llm_observability_router)
api_router.include_router(admin_llm_models_router)
api_router.include_router(admin_usage_router)
api_router.include_router(infra_router)

__all__ = ["api_router"]
