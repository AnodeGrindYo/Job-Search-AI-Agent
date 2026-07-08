from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CommercialChatFastPathTests(unittest.TestCase):
    def test_auth_me_returns_before_onboarding_resolution(self) -> None:
        source = (ROOT / "src/app/server/routes/auth.py").read_text(
            encoding="utf-8"
        )
        get_me_start = source.index("def get_me(")
        onboarding_call = source.index("get_onboarding_state(connection, user.id)")
        cheap_context = source.index("_read_fast_onboarding_context(", get_me_start)
        cheap_return = source.index('"onboarding_complete": onboarding', get_me_start)

        self.assertLess(cheap_context, cheap_return)
        self.assertLess(cheap_return, onboarding_call)

    def test_auth_context_uses_cached_identity_for_first_paint(self) -> None:
        source = (ROOT / "ui/src/state/AuthContext.tsx").read_text(
            encoding="utf-8"
        )

        self.assertIn("const ME_STORAGE_KEY = \"fastjob.me\"", source)
        self.assertIn("function readCachedMe()", source)
        self.assertIn("useState<Me | null>(() => readCachedMe())", source)
        self.assertIn('readCachedMe() ? "authenticated" : "loading"', source)
        self.assertIn("record.token !== token", source)
        self.assertIn("JSON.stringify({ token, identity })", source)
        self.assertIn("storeCachedMe(identity)", source)
        self.assertIn("clearCachedMe()", source)
        self.assertIn("invalidateQueryCache()", source)

    def test_chat_uses_local_intents_before_backend_streaming(self) -> None:
        source = (ROOT / "ui/src/features/assistant/ChatHomePage.tsx").read_text(
            encoding="utf-8"
        )

        local_route = source.index("const localReply = routeIntent(text);")
        stream_route = source.index("assistantApi\n      .respondStream")

        self.assertLess(local_route, stream_route)
        self.assertIn("if (localReply.matched)", source)

    def test_profile_intent_does_not_surface_github_by_default(self) -> None:
        source = (ROOT / "ui/src/features/assistant/intents.tsx").read_text(
            encoding="utf-8"
        )
        profile_block_start = source.index('id: "profile"')
        profile_block_end = source.index('id: "sources"')
        profile_block = source[profile_block_start:profile_block_end]

        self.assertNotIn("GitHub", profile_block)
        self.assertNotIn("github", profile_block.lower())

    def test_link_widget_tiles_are_real_navigation_links(self) -> None:
        source = (
            ROOT / "ui/src/features/assistant/widgets/LinkWidget.tsx"
        ).read_text(encoding="utf-8")

        self.assertIn('import { Link } from "react-router-dom";', source)
        self.assertIn("<Link", source)
        self.assertIn("to={action.to}", source)
        self.assertNotIn("<article", source)

    def test_empty_openings_guard_ignores_default_any_remote_level(self) -> None:
        source = (ROOT / "ui/src/features/openings/OpeningsPage.tsx").read_text(
            encoding="utf-8"
        )

        self.assertIn('["any", "indifferent", "none"].includes(remoteLevel)', source)
        self.assertIn("meaningfulRemoteLevel ? remoteLevel : \"\"", source)
        self.assertIn('cacheKey: "profile.current"', source)
        self.assertIn("enabled: profileReady", source)
        self.assertIn('"openings.list"', source)
        self.assertNotIn("Promise.resolve({ items: [], total: 0 })", source)

    def test_async_view_keeps_existing_content_during_refresh(self) -> None:
        source = (ROOT / "ui/src/components/ui/AsyncView.tsx").read_text(
            encoding="utf-8"
        )

        self.assertIn("if (loading && data === null)", source)
        self.assertIn("if (error && data === null)", source)
        self.assertIn("Chargement...", source)
        self.assertNotIn("\u00c3", source)
        self.assertNotIn("\u00e2", source)

    def test_common_chat_and_viewmode_labels_are_clean(self) -> None:
        chat_source = (ROOT / "ui/src/components/ui/ChatConversation.tsx").read_text(
            encoding="utf-8"
        )
        viewmode_source = (
            ROOT / "ui/src/components/layout/ViewModeToggle.tsx"
        ).read_text(encoding="utf-8")

        self.assertIn("Votre reponse...", chat_source)
        self.assertIn("Entree pour envoyer - Maj+Entree", chat_source)
        self.assertIn("Mode avance", viewmode_source)
        self.assertIn("Masquer les ecrans avances", viewmode_source)
        for source in [chat_source, viewmode_source]:
            self.assertNotIn("\u00c3", source)
            self.assertNotIn("\u00e2", source)

    def test_first_run_chat_and_cv_import_are_customer_ready(self) -> None:
        chat_source = (ROOT / "ui/src/features/assistant/ChatHomePage.tsx").read_text(
            encoding="utf-8"
        )
        cv_import_source = (
            ROOT / "ui/src/features/profile/CvImportPanel.tsx"
        ).read_text(encoding="utf-8")
        cv_page_source = (ROOT / "ui/src/features/cv/CvPage.tsx").read_text(
            encoding="utf-8"
        )
        cv_start_source = (
            ROOT / "ui/src/features/assistant/widgets/CvStartWidget.tsx"
        ).read_text(encoding="utf-8")
        login_source = (ROOT / "ui/src/features/login/LoginPage.tsx").read_text(
            encoding="utf-8"
        )

        self.assertIn("je le construis avec vous dans cette discussion", chat_source)
        self.assertNotIn("construisez votre base", chat_source)
        self.assertIn("const { advanced } = useViewMode();", cv_import_source)
        self.assertIn("{advanced && (", cv_import_source)
        self.assertIn("Coller le texte du CV", cv_import_source)
        self.assertIn("skipLlm: false", cv_import_source)
        self.assertIn("confirm: true", cv_import_source)
        self.assertIn("ExtractedProfileSummary", cv_import_source)
        self.assertIn("Analyse du CV en cours", cv_import_source)
        self.assertIn("asString(item.job_title", cv_import_source)
        self.assertNotIn("Relisez le texte avant l'analyse", cv_import_source)
        self.assertNotIn("Analyser et enrichir mon profil", cv_import_source)
        self.assertNotIn("Utilisation du moteur IA FastJob", cv_import_source)
        self.assertNotIn("Option technique", cv_import_source)
        self.assertNotIn('onImported={() => setTab("manual")}', cv_page_source)
        self.assertNotIn("Je n'ai pas de fichier CV", cv_page_source)
        self.assertIn("onImportStateChange={setImportActive}", cv_start_source)
        self.assertIn("{!importActive && (", cv_start_source)
        self.assertIn('autoComplete="username"', login_source)
        self.assertIn('autoComplete="current-password"', login_source)

    def test_profile_mutations_invalidate_cached_context(self) -> None:
        use_query_source = (ROOT / "ui/src/hooks/useQuery.ts").read_text(
            encoding="utf-8"
        )
        preferences_source = (
            ROOT / "ui/src/features/profile/PreferencesForm.tsx"
        ).read_text(encoding="utf-8")
        cv_import_source = (
            ROOT / "ui/src/features/profile/CvImportPanel.tsx"
        ).read_text(encoding="utf-8")
        chat_source = (ROOT / "ui/src/features/assistant/ChatHomePage.tsx").read_text(
            encoding="utf-8"
        )
        settings_source = (
            ROOT / "ui/src/features/settings/SettingsPage.tsx"
        ).read_text(encoding="utf-8")

        self.assertIn("export function invalidateQueryCache", use_query_source)
        for source in [preferences_source, cv_import_source, chat_source]:
            self.assertIn('invalidateQueryCache("profile.")', source)
            self.assertIn('invalidateQueryCache("assistant.")', source)
            self.assertIn('invalidateQueryCache("openings.")', source)

        self.assertIn("invalidateQueryCache();", settings_source)

    def test_cv_pages_cache_data_and_do_not_load_github_by_default(self) -> None:
        next_steps_source = (
            ROOT / "ui/src/features/cv/CvNextStepsPanel.tsx"
        ).read_text(encoding="utf-8")
        builder_source = (ROOT / "ui/src/features/cv/CvBuilderForm.tsx").read_text(
            encoding="utf-8"
        )
        documents_source = (
            ROOT / "ui/src/features/cv/CvDocumentsPanel.tsx"
        ).read_text(encoding="utf-8")

        for expected in [
            'cacheKey: "profile.current"',
            'cacheKey: "cv.profile"',
            'cacheKey: "auth.onboarding-gate"',
            'cacheKey: "cv.documents.latest"',
            'cacheKey: "profile.skill-gaps"',
            "enabled: githubRelevant",
        ]:
            self.assertIn(expected, next_steps_source)

        self.assertIn('cacheKey: "cv.profile"', builder_source)
        self.assertIn('invalidateQueryCache("cv.")', builder_source)
        self.assertIn("CV de reference", builder_source)
        self.assertIn("Responsable support client", builder_source)

        self.assertIn('"cv.documents"', documents_source)
        self.assertIn("CV generes", documents_source)
        self.assertIn("Aucun CV genere", documents_source)
        self.assertNotIn("\u00c3", builder_source + documents_source)
        self.assertNotIn("\u00e2", builder_source + documents_source)

    def test_github_detection_banner_waits_for_detected_username(self) -> None:
        source = (
            ROOT / "ui/src/features/profile/GithubDetectionBanner.tsx"
        ).read_text(encoding="utf-8")

        self.assertIn("enabled: Boolean(username)", source)
        self.assertIn('cacheKey: "github.status"', source)
        self.assertLess(source.index("enabled: Boolean(username)"), source.index("if (!username)"))

    def test_dashboard_surfaces_share_cached_summary(self) -> None:
        sources = [
            (ROOT / "ui/src/features/dashboard/DashboardPage.tsx").read_text(
                encoding="utf-8"
            ),
            (ROOT / "ui/src/features/assistant/widgets/OverviewWidget.tsx").read_text(
                encoding="utf-8"
            ),
            (ROOT / "ui/src/features/assistant/widgets/ScaleWidget.tsx").read_text(
                encoding="utf-8"
            ),
        ]

        for source in sources:
            self.assertIn('cacheKey: "dashboard.current"', source)
            self.assertNotIn("\u00c3", source)
            self.assertNotIn("\u00e2", source)

        self.assertIn("Reponses", sources[1])
        self.assertIn("Candidatures preparees", sources[2])

    def test_autopilot_panels_cache_status_and_permissions(self) -> None:
        expectations = [
            ("ui/src/features/autopilot/EnginePanel.tsx", 'cacheKey: "workflow.status"'),
            ("ui/src/features/autopilot/CommandCenterPanel.tsx", 'cacheKey: "game.state"'),
            ("ui/src/features/autopilot/ConsentCard.tsx", 'cacheKey: "game.consent"'),
            ("ui/src/features/autopilot/SessionCard.tsx", 'cacheKey: "game.session"'),
        ]

        for relative_path, expected in expectations:
            source = (ROOT / relative_path).read_text(encoding="utf-8")
            self.assertIn(expected, source)

    def test_autopilot_customer_surfaces_hide_technical_jargon(self) -> None:
        engine_source = (ROOT / "ui/src/features/autopilot/EnginePanel.tsx").read_text(
            encoding="utf-8"
        )
        last_cycle_source = (
            ROOT / "ui/src/features/dashboard/LastCycleCard.tsx"
        ).read_text(encoding="utf-8")

        self.assertIn("Preparation uniquement: aucune action externe", engine_source)
        self.assertIn("Etape terminee. L'historique detaille", engine_source)
        self.assertNotIn("JSON.stringify(runStep.result", engine_source)
        self.assertNotIn("Simulation (dry-run)", engine_source)

        self.assertIn("preparation uniquement", last_cycle_source)
        self.assertNotIn("simulation (dry-run)", last_cycle_source)
        self.assertNotIn("\u00c3", last_cycle_source)
        self.assertNotIn("\u00e2", last_cycle_source)

    def test_autopilot_run_history_is_cached_and_readable(self) -> None:
        history_source = (
            ROOT / "ui/src/features/autopilot/RunsHistoryPanel.tsx"
        ).read_text(encoding="utf-8")
        badge_source = (ROOT / "ui/src/components/ui/Badge.tsx").read_text(
            encoding="utf-8"
        )

        self.assertIn('cacheKey: `workflow.runs.${statusFilter || "all"}.${offset}`', history_source)
        self.assertIn("enabled: selectedRunId !== null", history_source)
        self.assertIn('cacheKey: `workflow.run.${selectedRunId ?? "none"}`', history_source)
        self.assertIn("Preparation uniquement", history_source)
        self.assertIn("Temps reel connecte", history_source)
        self.assertIn("Session no", history_source)
        self.assertNotIn("StatusBadge status=\"dry_run\"", history_source)
        self.assertNotIn("\u00c3", history_source)
        self.assertNotIn("\u00e2", history_source)

        self.assertIn('dry_run: "Preparation uniquement"', badge_source)
        self.assertIn('in_progress: "En cours"', badge_source)
        self.assertNotIn("\u00e2", badge_source)

    def test_customer_panels_do_not_render_raw_json(self) -> None:
        key_value_source = (ROOT / "ui/src/components/ui/KeyValueList.tsx").read_text(
            encoding="utf-8"
        )
        panels = [
            ROOT / "ui/src/features/companies/CompanyIntelligencePanel.tsx",
            ROOT / "ui/src/features/interviews/CompanyBriefCard.tsx",
            ROOT / "ui/src/features/interviews/SalaryPrepCard.tsx",
        ]

        self.assertIn("export function StructuredKeyValueList", key_value_source)
        for path in panels:
            source = path.read_text(encoding="utf-8")
            self.assertIn("StructuredKeyValueList", source)
            self.assertNotIn("JSON.stringify", source)
            self.assertNotIn("Simulation", source)
            self.assertNotIn("dry-run", source)
            self.assertNotIn("\u00c3", source)
            self.assertNotIn("\u00e2", source)

    def test_candidature_action_panels_hide_operator_jargon(self) -> None:
        panels = [
            ROOT / "ui/src/features/applications/LetterBatchModal.tsx",
            ROOT / "ui/src/features/qualification/QualificationPage.tsx",
            ROOT / "ui/src/features/forms/FillPlanPanel.tsx",
        ]

        letter_source = panels[0].read_text(encoding="utf-8")
        qualification_source = panels[1].read_text(encoding="utf-8")
        fill_source = panels[2].read_text(encoding="utf-8")

        self.assertIn("Preparation uniquement: aucune lettre creee", letter_source)
        self.assertIn("StructuredKeyValueList", letter_source)
        self.assertIn("Preparation uniquement: ne rien modifier", qualification_source)
        self.assertIn("qualification.summary.${boardVersion}", qualification_source)
        self.assertIn("qualification.stats.${boardVersion}", qualification_source)
        self.assertIn("StructuredKeyValueList", fill_source)
        for path in panels:
            source = path.read_text(encoding="utf-8")
            self.assertNotIn("JSON.stringify", source)
            self.assertNotIn("Simulation (dry-run)", source)
            self.assertNotIn("\u00c3", source)
            self.assertNotIn("\u00e2", source)

    def test_operator_routes_are_hidden_outside_advanced_mode(self) -> None:
        source = (ROOT / "ui/src/app/routes.tsx").read_text(encoding="utf-8")

        self.assertIn("function AdvancedRoute", source)
        self.assertIn("const { advanced } = useViewMode();", source)
        self.assertIn("if (!advanced || (adminOnly && !me?.is_admin))", source)
        self.assertIn('path="/sources"', source)
        self.assertIn('path="/sources/:sourceId"', source)
        self.assertIn('path="/discovery"', source)
        self.assertIn('path="/exports"', source)
        self.assertEqual(source.count("<AdvancedRoute adminOnly>"), 2)

    def test_settings_hides_product_config_in_simple_mode(self) -> None:
        source = (ROOT / "ui/src/features/settings/SettingsPage.tsx").read_text(
            encoding="utf-8"
        )

        self.assertIn("const { advanced } = useViewMode();", source)
        self.assertIn("{advanced && (", source)
        self.assertIn('Card title="Configuration du produit"', source)
        self.assertIn("Etat de votre compte, acces et limites de securite.", source)
        self.assertNotIn("Configuration visible du produit", source)

    def test_assistant_operational_widgets_keep_cached_content(self) -> None:
        expectations = [
            (
                "ui/src/features/assistant/widgets/OnboardingChecklistWidget.tsx",
                [
                    'cacheKey: "onboarding.progress"',
                    'cacheKey: "auth.onboarding-gate"',
                    'invalidateQueryCache("onboarding.")',
                    'invalidateQueryCache("assistant.")',
                ],
            ),
            (
                "ui/src/features/assistant/widgets/ClarificationTasksWidget.tsx",
                [
                    'cacheKey: "workflow.clarification-tasks"',
                    'invalidateQueryCache("workflow.clarification-tasks")',
                    'invalidateQueryCache("assistant.")',
                ],
            ),
            (
                "ui/src/features/assistant/widgets/QualificationWidget.tsx",
                ['cacheKey: "qualification.summary"', "Tri des offres termine"],
            ),
            (
                "ui/src/features/assistant/widgets/InterviewsWidget.tsx",
                ['cacheKey: "assistant.interviews.upcoming.5"', "Entretiens a venir"],
            ),
        ]

        for relative_path, snippets in expectations:
            source = (ROOT / relative_path).read_text(encoding="utf-8")
            for snippet in snippets:
                self.assertIn(snippet, source)
            self.assertNotIn("\u00c3", source)
            self.assertNotIn("\u00e2", source)

    def test_dedicated_operational_pages_keep_cached_content(self) -> None:
        expectations = [
            (
                "ui/src/features/onboarding/OnboardingPage.tsx",
                [
                    'cacheKey: "onboarding.progress"',
                    'invalidateQueryCache("onboarding.")',
                    'invalidateQueryCache("assistant.")',
                ],
            ),
            (
                "ui/src/features/interviews/InterviewsPage.tsx",
                [
                    'cacheKey: "interviews.upcoming.50"',
                    'invalidateQueryCache("interviews.upcoming")',
                    'invalidateQueryCache("assistant.interviews")',
                ],
            ),
            (
                "ui/src/features/interviews/InterviewDetailPage.tsx",
                ["enabled: validId", "cacheKey: `interviews.detail.${id}`"],
            ),
            (
                "ui/src/features/interviews/TechniquesPanel.tsx",
                [
                    'cacheKey: "interviews.techniques"',
                    "enabled: Boolean(selectedId)",
                    'cacheKey: `interviews.technique.${selectedId ?? "none"}`',
                ],
            ),
            (
                "ui/src/features/interviews/SimulationCard.tsx",
                ["cacheKey: `interviews.detail.${sessionId}`"],
            ),
            (
                "ui/src/features/interviews/CompanyBriefCard.tsx",
                ["cacheKey: `interviews.company-brief.${sessionId}`"],
            ),
            (
                "ui/src/features/companies/CompanyDetailPage.tsx",
                ["enabled: validId", "cacheKey: `companies.detail.${id}`"],
            ),
            (
                "ui/src/features/companies/CompanyOpeningsPanel.tsx",
                ["cacheKey: `companies.openings.${companyId}`"],
            ),
            (
                "ui/src/features/companies/CompanyApplicationsPanel.tsx",
                ["cacheKey: `companies.applications.${companyId}`"],
            ),
            (
                "ui/src/features/companies/CompanyIntelligencePanel.tsx",
                ["cacheKey: `companies.intelligence.${companyId}`"],
            ),
        ]

        for relative_path, snippets in expectations:
            source = (ROOT / relative_path).read_text(encoding="utf-8")
            for snippet in snippets:
                self.assertIn(snippet, source)

    def test_assistant_openings_widget_requires_profile_before_fetching(self) -> None:
        source = (
            ROOT / "ui/src/features/assistant/widgets/OpeningsWidget.tsx"
        ).read_text(encoding="utf-8")

        self.assertIn("profileReady = hasUsableProfile(profile.data)", source)
        self.assertIn("enabled: profileReady", source)
        self.assertIn('cacheKey: "assistant.openings.profiled.5"', source)
        self.assertIn("openingsApi.list", source)
        self.assertIn("Donnez-moi d'abord un CV", source)

    def test_chat_widgets_do_not_embed_profile_forms(self) -> None:
        source = (ROOT / "src/app/assistant/concierge.py").read_text(encoding="utf-8")
        blocked_start = source.index("def _blocked_widgets")
        blocked_end = source.index("def _profile_actions")
        blocked = source[blocked_start:blocked_end]

        self.assertNotIn('AssistantWidget(type="profile_preferences")', blocked)
        self.assertNotIn('AssistantWidget(type="onboarding_checklist")', blocked)

    def test_assistant_companies_widget_requires_mission_before_fetching(self) -> None:
        source = (
            ROOT / "ui/src/features/assistant/widgets/CompaniesWidget.tsx"
        ).read_text(encoding="utf-8")

        self.assertIn("missionReady = hasUsableMission(profile.data)", source)
        self.assertIn("enabled: missionReady", source)
        self.assertIn('cacheKey: "assistant.companies.priority.5"', source)
        self.assertIn("Donnez-moi d'abord votre CV", source)
        self.assertIn('cacheKey: "profile.current"', source)

    def test_assistant_applications_widget_reads_paginated_items(self) -> None:
        source = (
            ROOT / "ui/src/features/assistant/widgets/ApplicationsWidget.tsx"
        ).read_text(encoding="utf-8")

        self.assertIn("pickList<Record<string, unknown>>(query.data)", source)
        self.assertNotIn('pickList<Record<string, unknown>>(query.data, "applications")', source)
        self.assertIn("missionReady = hasUsableMission(profile.data)", source)
        self.assertIn("enabled: missionReady", source)
        self.assertIn('cacheKey: "assistant.applications.recent.5"', source)
        self.assertIn("Construire mon dossier", source)

    def test_empty_account_stats_and_autopilot_are_gated(self) -> None:
        analytics_source = (
            ROOT / "ui/src/features/assistant/widgets/AnalyticsWidget.tsx"
        ).read_text(encoding="utf-8")
        autopilot_source = (
            ROOT / "ui/src/features/assistant/widgets/AutopilotWidget.tsx"
        ).read_text(encoding="utf-8")

        for source in [analytics_source, autopilot_source]:
            self.assertIn("missionReady = hasUsableMission(profile.data)", source)
            self.assertIn("enabled: missionReady", source)
            self.assertIn('cacheKey: "profile.current"', source)

        self.assertIn("Les statistiques apparaitront apres une premiere mission", analytics_source)
        self.assertIn('cacheKey: "assistant.analytics.funnel"', analytics_source)
        self.assertIn("actions={", autopilot_source)
        self.assertIn("missionReady ? (", autopilot_source)
        self.assertIn("Completer la mission", autopilot_source)
        self.assertIn('cacheKey: "assistant.workflow.status"', autopilot_source)

    def test_companies_intent_uses_guarded_widget(self) -> None:
        source = (ROOT / "ui/src/features/assistant/intents.tsx").read_text(
            encoding="utf-8"
        )
        companies_block_start = source.index('id: "companies"')
        companies_block_end = source.index('id: "autopilot"')
        companies_block = source[companies_block_start:companies_block_end]

        self.assertIn('widgets: [{ type: "companies" }]', companies_block)
        self.assertNotIn("Voir les entreprises", companies_block)

    def test_empty_account_dedicated_pages_are_gated(self) -> None:
        pages = [
            (
                "ui/src/features/applications/ApplicationsPage.tsx",
                "Aucune candidature a suivre pour l'instant",
                "applications.list",
            ),
            (
                "ui/src/features/analytics/AnalyticsPage.tsx",
                "Les statistiques apparaitront apres une premiere mission",
                "analytics.funnel",
            ),
            (
                "ui/src/features/companies/CompaniesPage.tsx",
                "Aucune entreprise a prioriser pour l'instant",
                "companies.list",
            ),
        ]

        for relative_path, empty_message, cache_key in pages:
            source = (ROOT / relative_path).read_text(encoding="utf-8")
            self.assertIn("missionReady = hasUsableMission(profileQuery.data)", source)
            self.assertIn('cacheKey: "profile.current"', source)
            self.assertIn("enabled: missionReady", source)
            self.assertIn(cache_key, source)
            self.assertIn(empty_message, source)
            self.assertIn("{missionReady &&", source)

    def test_analytics_page_has_clean_customer_labels(self) -> None:
        source = (ROOT / "ui/src/features/analytics/AnalyticsPage.tsx").read_text(
            encoding="utf-8"
        )

        for expected in [
            "Periode",
            "Offres collectees",
            "Qualifiees",
            "Reponses",
            "Decouverte",
            "Performance des etapes",
            "Aucune execution sur la periode",
        ]:
            self.assertIn(expected, source)
        self.assertNotIn("\u00c3", source)
        self.assertNotIn("\u00e2", source)

    def test_top_bar_status_does_not_start_global_websocket(self) -> None:
        source = (
            ROOT / "ui/src/components/layout/WorkflowStatusPill.tsx"
        ).read_text(encoding="utf-8")

        self.assertNotIn("useRealtimeEffect", source)
        self.assertNotIn("Realtime", source)

    def test_realtime_provider_starts_only_on_subscription(self) -> None:
        source = (ROOT / "ui/src/state/RealtimeContext.tsx").read_text(
            encoding="utf-8"
        )

        effect_start = source.index("useEffect(")
        subscribe_start = source.index("client.start();")
        self.assertGreater(subscribe_start, effect_start)

    def test_frontend_telemetry_route_does_not_resolve_full_onboarding(self) -> None:
        source = (ROOT / "src/app/server/routes/telemetry.py").read_text(
            encoding="utf-8"
        )

        self.assertNotIn("get_onboarding_state", source)
        self.assertIn("PRAGMA busy_timeout = 100", source)

    def test_main_chat_uses_contextual_cv_builder_reply(self) -> None:
        source = (ROOT / "ui/src/features/assistant/ChatHomePage.tsx").read_text(
            encoding="utf-8"
        )

        self.assertIn("respondCvBuilderStream", source)
        self.assertIn("buildCvBuilderAgentText(", source)
        self.assertNotIn("`${turn.ack} ${nextTurn.question}`", source)
        self.assertIn("const { me, status, refreshMe } = useAuth();", source)
        self.assertIn('invalidateQueryCache("onboarding.")', source)
        self.assertIn('invalidateQueryCache("auth.onboarding-gate")', source)
        self.assertIn('invalidateQueryCache("cv.")', source)
        self.assertIn("void refreshMe();", source)
        self.assertNotIn("void refreshContext();", source[source.index("if (isLast)") : source.index("} catch", source.index("if (isLast)"))])
        self.assertLess(
            source.index("await assistantApi.respondCvBuilderStream"),
            source.index("await onboardingApi.submitStep"),
        )

    def test_cv_builder_reply_handles_confused_answers(self) -> None:
        source = (ROOT / "ui/src/features/cv/CvChatBuilder.tsx").read_text(
            encoding="utf-8"
        )

        for expected in [
            "dates comme approximatives",
            "Version exploitable pour le CV",
            "Competences reperees",
            "outils incertains comme hypotheses",
            "contraintes pour eviter les offres incompatibles",
            "isCvBuilderAnswerUsable",
            "Je ne vais pas transformer ce message en information de CV",
            "j[' ]?ai faim",
            "optionalNo",
        ]:
            self.assertIn(expected, source)
        self.assertNotIn("await onboardingApi.submitStep", source)
        self.assertNotIn("pending={pending}", source)
        self.assertIn('invalidateQueryCache("onboarding.")', source)
        self.assertIn('invalidateQueryCache("cv.")', source)
        self.assertLess(
            source.index('append({ id: nextId(), role: "user", content: text });'),
            source.index("void onboardingApi"),
        )

        chat_source = (ROOT / "ui/src/features/assistant/ChatHomePage.tsx").read_text(
            encoding="utf-8"
        )
        api_source = (ROOT / "ui/src/api/endpoints/assistant.ts").read_text(
            encoding="utf-8"
        )
        self.assertIn("const answerUsable = isCvBuilderAnswerUsable(turn, text);", chat_source)
        self.assertLess(
            chat_source.index("if (!answerUsable)"),
            chat_source.index("await onboardingApi.submitStep"),
        )
        self.assertIn("/assistant/cv-builder/respond-stream", api_source)

    def test_cv_page_does_not_render_competing_chat_builder(self) -> None:
        source = (ROOT / "ui/src/features/cv/CvPage.tsx").read_text(
            encoding="utf-8"
        )

        self.assertNotIn("CvChatBuilder", source)
        self.assertIn("Reprendre dans l'assistant", source)
        self.assertIn("fil principal", source)

    def test_cv_live_preview_is_available_from_top_bar(self) -> None:
        topbar_source = (ROOT / "ui/src/components/layout/TopBar.tsx").read_text(
            encoding="utf-8"
        )
        panel_source = (
            ROOT / "ui/src/components/layout/CvLivePreviewPanel.tsx"
        ).read_text(encoding="utf-8")
        progress_source = (
            ROOT / "ui/src/features/cv/cvBuilderProgress.ts"
        ).read_text(encoding="utf-8")
        store_source = (
            ROOT / "ui/src/features/assistant/conversationStore.ts"
        ).read_text(encoding="utf-8")
        chat_source = (ROOT / "ui/src/components/ui/ChatConversation.tsx").read_text(
            encoding="utf-8"
        )

        self.assertIn("CvLivePreviewPanel", topbar_source)
        self.assertIn("Voir le CV en construction", topbar_source)
        self.assertIn("loadCvBuilderProgress", panel_source)
        self.assertIn("ASSISTANT_CONVERSATION_CHANGED", panel_source)
        self.assertIn("cvApi.profilePdf()", panel_source)
        self.assertIn("progress.complete", panel_source)
        self.assertIn('className="cv-preview-pdf"', panel_source)
        self.assertIn("fastjob:chat-prefill", panel_source)
        self.assertIn("Je veux corriger la partie", panel_source)
        self.assertIn("window.setTimeout(dispatchPrefill, 300)", panel_source)
        self.assertIn("CV_BUILDER_TURNS", progress_source)
        self.assertIn("answerWasAccepted", progress_source)
        self.assertIn("acceptedByKey.size > 0", progress_source)
        self.assertIn("ASSISTANT_CONVERSATION_CHANGED", store_source)
        self.assertIn("window.dispatchEvent", store_source)
        self.assertIn("fastjob:chat-prefill", chat_source)
        for source in [topbar_source, panel_source, progress_source, store_source]:
            self.assertNotIn("\u00c3", source)
            self.assertNotIn("\u00e2", source)

    def test_send_card_does_not_show_raw_json_or_dry_run_jargon(self) -> None:
        source = (ROOT / "ui/src/features/applications/SendCard.tsx").read_text(
            encoding="utf-8"
        )

        self.assertNotIn("JSON.stringify", source)
        self.assertNotIn("(dry-run)", source)
        self.assertIn("A corriger avant envoi", source)
        self.assertIn("disabled={!ready}", source)
        self.assertIn("preflightSlow", source)
        self.assertIn("sendSlow", source)
        self.assertIn("setTimeout(() => setPreflightSlow(true), 4000)", source)
        self.assertIn("setTimeout(() => setSendSlow(true), 4000)", source)
        self.assertIn("La verification prend plus longtemps que prevu", source)
        self.assertIn("L'envoi prend plus longtemps que prevu", source)

    def test_empty_openings_states_delegate_instead_of_filtering_manually(self) -> None:
        page_source = (ROOT / "ui/src/features/openings/OpeningsPage.tsx").read_text(
            encoding="utf-8"
        )
        widget_source = (
            ROOT / "ui/src/features/assistant/widgets/OpeningsWidget.tsx"
        ).read_text(encoding="utf-8")

        self.assertIn("emptyAction=", page_source)
        self.assertIn("Confier ma recherche a FastJob", page_source)
        self.assertIn("sans vous demander de filtrer a la main", page_source)
        self.assertNotIn("Elargissez vos filtres", page_source)
        self.assertIn("emptyAction=", widget_source)
        self.assertIn("Confier une mission", widget_source)

    def test_analytics_intent_names_statistics(self) -> None:
        source = (ROOT / "ui/src/features/assistant/intents.tsx").read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "Voici vos statistiques et votre entonnoir de conversion.",
            source,
        )

    def test_detail_pages_have_loading_fallbacks_and_id_guards(self) -> None:
        pages = [
            (
                "ui/src/features/openings/OpeningDetailPage.tsx",
                "Ouverture de l'offre",
                "Retour aux offres",
                "openingsApi.get(id)",
            ),
            (
                "ui/src/features/applications/ApplicationDetailPage.tsx",
                "Ouverture de la candidature",
                "Retour aux candidatures",
                "applicationsApi.get(id)",
            ),
        ]

        for relative_path, loading_title, back_label, api_call in pages:
            source = (ROOT / relative_path).read_text(encoding="utf-8")
            self.assertIn("const validId = Number.isInteger(id) && id > 0", source)
            self.assertIn(api_call, source)
            self.assertIn("enabled: validId", source)
            self.assertIn("cacheKey:", source)
            self.assertIn("if (query.loading)", source)
            self.assertIn("LoadingFallback", source)
            self.assertIn(loading_title, source)
            self.assertIn(back_label, source)
            self.assertIn("emptyAction=", source)

    def test_detail_endpoints_avoid_preliminary_record_fetch(self) -> None:
        openings_source = (ROOT / "src/app/server/routes/openings.py").read_text(
            encoding="utf-8"
        )
        applications_source = (
            ROOT / "src/app/server/routes/applications.py"
        ).read_text(encoding="utf-8")

        get_opening_block = openings_source[openings_source.index("def get_opening("):]
        get_application_block = applications_source[
            applications_source.index("def get_application("):
            applications_source.index("@router.post(", applications_source.index("def get_application("))
        ]

        self.assertNotIn("get_job_opening_by_id", get_opening_block)
        self.assertIn("a.user_id = ?", openings_source)
        self.assertNotIn("get_application_by_id", get_application_block)
        self.assertIn("def _get_saved_application_detail", applications_source)


if __name__ == "__main__":
    unittest.main()
