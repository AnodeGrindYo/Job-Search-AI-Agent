from __future__ import annotations

import mimetypes
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from app.server.config import ServerConfig


mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".mjs")


_ADMIN_CONSOLE_HTML = """<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>FastJob Admin</title>
  <style>
    :root { color-scheme: dark; font-family: Inter, system-ui, sans-serif; }
    body { margin: 0; background: #080d16; color: #ecf2ff; }
    main { max-width: 1120px; margin: 0 auto; padding: 32px 20px 56px; }
    h1, h2 { margin: 0; }
    h1 { font-size: 28px; }
    h2 { font-size: 17px; }
    p { color: #aab7d2; line-height: 1.5; }
    label { display: grid; gap: 7px; font-size: 13px; color: #c8d6f2; }
    input, button, textarea {
      border-radius: 8px; border: 1px solid #283852; background: #101827;
      color: #ecf2ff; padding: 10px 12px; font: inherit;
    }
    button { cursor: pointer; background: #705cf6; border-color: #705cf6; font-weight: 700; white-space: nowrap; }
    button.secondary { background: transparent; border-color: #334765; }
    button.danger { background: #b42342; border-color: #b42342; }
    code, pre { background: #0b1220; border: 1px solid #253653; border-radius: 8px; }
    pre { overflow: auto; padding: 12px; max-height: 280px; }
    .hero { display: grid; grid-template-columns: 1fr auto; gap: 20px; align-items: end; margin-bottom: 20px; }
    .filters { display: flex; gap: 10px; flex-wrap: wrap; align-items: end; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }
    .grid-wide { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(360px, .85fr); gap: 16px; }
    .kpi-grid { display: grid; grid-template-columns: repeat(5, minmax(150px, 1fr)); gap: 12px; margin: 16px 0; }
    .kpi { background: #111a2b; border: 1px solid #24334d; border-radius: 8px; padding: 14px; min-height: 88px; }
    .kpi span { display: block; color: #93a4c2; font-size: 12px; }
    .kpi strong { display: block; margin-top: 8px; font-size: 25px; }
    .card { background: #111a2b; border: 1px solid #24334d; border-radius: 8px; padding: 16px; }
    .row { display: flex; gap: 10px; align-items: end; flex-wrap: wrap; }
    .row > label { flex: 1 1 180px; }
    .toolbar { display: flex; gap: 10px; flex-wrap: wrap; margin: 18px 0; }
    .muted { color: #8797b8; }
    .error { color: #ff7d94; }
    .success { color: #82e6ad; }
    .warn { color: #ffd166; }
    .table-wrap { overflow: auto; max-height: 420px; border: 1px solid #22324d; border-radius: 8px; }
    table { width: 100%; border-collapse: collapse; margin-top: 10px; }
    .table-wrap table { margin-top: 0; }
    th, td { text-align: left; padding: 9px; border-bottom: 1px solid #24334d; }
    th { color: #adc1e6; font-size: 12px; text-transform: uppercase; }
    tr[data-user-id] { cursor: pointer; }
    tr[data-user-id]:hover { background: #17233a; }
    .right { text-align: right; }
    .pill { display: inline-flex; align-items: center; border-radius: 999px; padding: 3px 8px; background: #1a2942; color: #c4d5f4; font-size: 12px; }
    .mono { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }
    .compact { max-height: 160px; font-size: 12px; }
    @media (max-width: 980px) {
      .hero, .grid-wide { grid-template-columns: 1fr; }
      .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
  </style>
</head>
<body>
  <main>
    <h1>FastJob Admin</h1>
    <p>Console separee de l'application utilisateur. Le token admin reste dans sessionStorage et n'est pas partage avec le token utilisateur.</p>

    <section class="card" id="login-panel">
      <h2>Connexion admin</h2>
      <form id="login-form" class="row">
        <label>Mot de passe admin
          <input id="admin-password" type="password" autocomplete="current-password" required>
        </label>
        <button type="submit">Ouvrir la console</button>
      </form>
      <p id="login-status" class="muted"></p>
    </section>

    <section id="console-panel" hidden>
      <div class="hero">
        <div>
          <h1>Tableau de bord admin</h1>
          <p>Suivi local des couts LLM, de l'activite produit et des comptes beta.</p>
        </div>
        <div class="filters">
          <label>Periode
            <select id="period-select">
              <option value="all">Tout</option>
              <option value="7d">7 jours</option>
              <option value="30d">30 jours</option>
              <option value="90d">90 jours</option>
            </select>
          </label>
          <label>Trafic
            <select id="scope-select">
              <option value="human">Humain</option>
              <option value="all">Tout</option>
              <option value="synthetic">Tests/synthetique</option>
            </select>
          </label>
          <button id="refresh-button" type="button">Rafraichir</button>
          <button id="logout-button" type="button" class="secondary">Fermer</button>
        </div>
      </div>
      <div class="kpi-grid">
        <div class="kpi"><span>Tokens LLM</span><strong id="kpi-tokens">-</strong></div>
        <div class="kpi"><span>Cout verifie</span><strong id="kpi-cost">-</strong></div>
        <div class="kpi"><span>Utilisateurs actifs</span><strong id="kpi-users">-</strong></div>
        <div class="kpi"><span>Pages vues</span><strong id="kpi-pages">-</strong></div>
        <div class="kpi"><span>Actions UI</span><strong id="kpi-actions">-</strong></div>
      </div>
      <section class="card">
        <h2>Observabilite LLM et prompt evaluation</h2>
        <div class="kpi-grid">
          <div class="kpi"><span>Appels observes</span><strong id="kpi-llm-events">-</strong></div>
          <div class="kpi"><span>Erreurs LLM</span><strong id="kpi-llm-errors">-</strong></div>
          <div class="kpi"><span>Latence moyenne</span><strong id="kpi-llm-latency">-</strong></div>
          <div class="kpi"><span>TTFT moyen</span><strong id="kpi-llm-ttft">-</strong></div>
          <div class="kpi"><span>Services actifs</span><strong id="kpi-integrations">-</strong></div>
        </div>
        <div class="grid">
          <div>
            <h2>Services self-hosted</h2>
            <div id="integrations-output" class="table-wrap"></div>
          </div>
          <div>
            <h2>Versions de prompts</h2>
            <div id="prompts-output" class="table-wrap"></div>
          </div>
          <div>
            <h2>Evals recentes</h2>
            <div id="evals-output" class="table-wrap"></div>
          </div>
        </div>
      </section>
      <section class="card">
        <h2>Business plan LLM reel</h2>
        <p class="muted">Les tokens sont mesures. Le cout reste non calcule tant qu'aucun profil tarifaire verifie n'est selectionne.</p>
        <div class="kpi-grid">
          <div class="kpi"><span>Min tokens / user</span><strong id="bp-user-min">-</strong></div>
          <div class="kpi"><span>Moy tokens / user</span><strong id="bp-user-avg">-</strong></div>
          <div class="kpi"><span>Mediane / user</span><strong id="bp-user-med">-</strong></div>
          <div class="kpi"><span>P95 / user</span><strong id="bp-user-p95">-</strong></div>
          <div class="kpi"><span>Max / campagne</span><strong id="bp-campaign-max">-</strong></div>
        </div>
        <div class="grid">
          <div>
            <h2>Par operation</h2>
            <div id="bp-operations-output" class="table-wrap"></div>
          </div>
          <div>
            <h2>Par campagne</h2>
            <div id="bp-campaigns-output" class="table-wrap"></div>
          </div>
          <div>
            <h2>Profil cout</h2>
            <pre id="bp-cost-output" class="compact">Non charge.</pre>
          </div>
        </div>
      </section>
      <div class="grid">
        <section class="card">
          <h2>Creer un utilisateur</h2>
          <form id="user-form" class="row">
            <label>Email
              <input id="new-user-email" type="email" required>
            </label>
            <label>Nom
              <input id="new-user-name" required>
            </label>
            <button type="submit">Creer</button>
          </form>
        </section>
        <section class="card">
          <h2>Creer un token</h2>
          <form id="token-form" class="row">
            <label>Email utilisateur
              <input id="token-email" type="email" required>
            </label>
            <label>Libelle
              <input id="token-label" value="beta-access">
            </label>
            <button type="submit">Generer</button>
          </form>
        </section>
      </div>
      <p id="action-status" class="muted"></p>
      <div class="grid-wide">
        <section class="card">
          <h2>Consommation LLM par utilisateur</h2>
          <div id="users-output" class="table-wrap"></div>
        </section>
        <section class="card">
          <h2>Token genere</h2>
          <pre id="token-output" class="compact">Aucun token genere dans cette session.</pre>
          <h2 style="margin-top:16px">Par modele</h2>
          <div id="models-output" class="table-wrap"></div>
        </section>
      </div>
      <div class="grid-wide" style="margin-top:16px">
        <section class="card">
          <h2>Comportement application</h2>
          <div class="grid">
            <div>
              <h2>Pages frequentes</h2>
              <div id="pages-output" class="table-wrap"></div>
            </div>
            <div>
              <h2>Actions frequentes</h2>
              <div id="actions-output" class="table-wrap"></div>
            </div>
          </div>
          <h2 style="margin-top:16px">Evenements recents</h2>
          <div id="events-output" class="table-wrap"></div>
        </section>
        <section class="card">
          <h2>Utilisateur selectionne</h2>
          <p id="selected-user-hint" class="muted">Cliquez un utilisateur pour voir son activite, son funnel et sa consommation.</p>
          <div id="selected-user-output"></div>
        </section>
      </div>
      <section class="card">
        <h2>Activite utilisateur</h2>
        <form id="activity-form" class="row">
          <label>ID utilisateur
            <input id="activity-user-id" type="number" min="1" required>
          </label>
          <button type="submit" class="secondary">Charger</button>
        </form>
        <pre id="activity-output">Aucune activite chargee.</pre>
      </section>
    </section>
  </main>
  <script>
    const tokenKey = "fastjob.admin.token";
    const $ = (id) => document.getElementById(id);

    function setStatus(id, text, tone) {
      const el = $(id);
      el.textContent = text || "";
      el.className = tone || "muted";
    }

    function token() {
      return sessionStorage.getItem(tokenKey) || "";
    }

    function fmtInt(value) {
      return new Intl.NumberFormat("fr-FR").format(Number(value || 0));
    }

    function fmtMoney(value) {
      if (value === null || value === undefined) return "non configure";
      return "$" + Number(value || 0).toFixed(4);
    }

    function sinceParam() {
      const value = $("period-select").value;
      if (value === "all") return "";
      const days = value === "7d" ? 7 : value === "30d" ? 30 : 90;
      const since = new Date(Date.now() - days * 24 * 60 * 60 * 1000);
      return since.toISOString();
    }

    function query(params) {
      const pairs = [];
      for (const [key, value] of Object.entries(params)) {
        if (value !== undefined && value !== null && value !== "") {
          pairs.push(encodeURIComponent(key) + "=" + encodeURIComponent(value));
        }
      }
      return pairs.length ? "?" + pairs.join("&") : "";
    }

    async function api(path, options = {}) {
      const headers = Object.assign({}, options.headers || {});
      if (token()) headers.Authorization = "Bearer " + token();
      if (options.body && !(options.body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
      }
      const response = await fetch("/api/v1" + path, Object.assign({}, options, { headers }));
      const body = (response.headers.get("content-type") || "").includes("json")
        ? await response.json().catch(() => null)
        : await response.text();
      if (!response.ok) {
        const detail = body && body.detail ? body.detail : "Erreur HTTP " + response.status;
        throw new Error(detail);
      }
      return body;
    }

    function showConsole(open) {
      $("login-panel").hidden = open;
      $("console-panel").hidden = !open;
    }

    function renderUsers(users) {
      const rows = Array.isArray(users) ? users : [];
      $("users-output").innerHTML = "<table><thead><tr><th>ID</th><th>Email</th><th>Statut</th><th>Type</th><th class='right'>Requetes</th><th class='right'>Tokens</th><th class='right'>Cout</th></tr></thead><tbody>"
        + rows.map((user) => "<tr data-user-id='" + user.user_id + "'><td>" + user.user_id + "</td><td>" + (user.email || "-") + "</td><td><span class='pill'>" + user.status
          + "</span></td><td>" + (user.account_kind || (user.is_admin ? "admin" : "tester")) + "</td><td class='right'>" + fmtInt(user.events)
          + "</td><td class='right mono'>" + fmtInt(user.total_tokens) + "</td><td class='right mono'>" + fmtMoney(user.estimated_cost_usd) + "</td></tr>").join("")
        + "</tbody></table>";
      document.querySelectorAll("[data-user-id]").forEach((row) => {
        row.addEventListener("click", () => loadUserActivity(row.getAttribute("data-user-id")));
      });
    }

    function renderModels(models) {
      const rows = Array.isArray(models) ? models : [];
      $("models-output").innerHTML = "<table><thead><tr><th>Modele</th><th class='right'>Requetes</th><th class='right'>Input</th><th class='right'>Output</th><th class='right'>Cout</th></tr></thead><tbody>"
        + rows.map((model) => "<tr><td>" + model.model + "</td><td class='right'>" + fmtInt(model.events) + "</td><td class='right mono'>" + fmtInt(model.prompt_tokens)
          + "</td><td class='right mono'>" + fmtInt(model.completion_tokens) + "</td><td class='right mono'>" + fmtMoney(model.estimated_cost_usd) + "</td></tr>").join("")
        + "</tbody></table>";
    }

    function renderCountTable(id, rows, firstKey, firstLabel) {
      const data = Array.isArray(rows) ? rows : [];
      $(id).innerHTML = "<table><thead><tr><th>" + firstLabel + "</th><th class='right'>Events</th></tr></thead><tbody>"
        + data.map((row) => "<tr><td>" + (row[firstKey] || "-") + "</td><td class='right mono'>" + fmtInt(row.events) + "</td></tr>").join("")
        + "</tbody></table>";
    }

    function renderEvents(events) {
      const rows = Array.isArray(events) ? events : [];
      $("events-output").innerHTML = "<table><thead><tr><th>Date</th><th>User</th><th>Event</th><th>Path</th><th>Target</th></tr></thead><tbody>"
        + rows.map((event) => "<tr><td class='mono'>" + (event.created_at || "-") + "</td><td>" + (event.user_id || "-") + "</td><td>" + event.event
          + "</td><td>" + (event.path || "-") + "</td><td>" + (event.target || "-") + "</td></tr>").join("")
        + "</tbody></table>";
    }

    function renderIntegrations(rows) {
      const data = Array.isArray(rows) ? rows : [];
      $("integrations-output").innerHTML = "<table><thead><tr><th>Service</th><th>Statut</th><th>URL</th></tr></thead><tbody>"
        + data.map((item) => "<tr><td>" + item.label + "</td><td><span class='pill'>" + item.status + "</span></td><td class='mono'>" + (item.url || "-") + "</td></tr>").join("")
        + "</tbody></table>";
    }

    function renderPrompts(rows) {
      const data = Array.isArray(rows) ? rows : [];
      $("prompts-output").innerHTML = "<table><thead><tr><th>Prompt</th><th>Version</th><th>Actif</th></tr></thead><tbody>"
        + data.map((item) => "<tr><td>" + item.name + "</td><td class='mono'>" + item.version + "</td><td>" + (item.active ? "oui" : "non") + "</td></tr>").join("")
        + "</tbody></table>";
    }

    function renderEvaluations(rows) {
      const data = Array.isArray(rows) ? rows : [];
      $("evals-output").innerHTML = "<table><thead><tr><th>Prompt</th><th>Eval</th><th class='right'>Score</th><th>Label</th></tr></thead><tbody>"
        + data.map((item) => "<tr><td>" + item.prompt_name + "</td><td>" + item.evaluator + "</td><td class='right mono'>" + Number(item.score || 0).toFixed(3) + "</td><td><span class='pill'>" + item.label + "</span></td></tr>").join("")
        + "</tbody></table>";
    }

    function renderBusinessPlan(businessPlan) {
      const data = businessPlan || {};
      const dist = data.distributions || {};
      const userTokens = dist.tokens_per_user || {};
      const campaignTokens = dist.tokens_per_campaign || {};
      $("bp-user-min").textContent = fmtInt(userTokens.min);
      $("bp-user-avg").textContent = fmtInt(userTokens.avg);
      $("bp-user-med").textContent = fmtInt(userTokens.median);
      $("bp-user-p95").textContent = fmtInt(userTokens.p95);
      $("bp-campaign-max").textContent = fmtInt(campaignTokens.max);
      const operations = Array.isArray(data.by_operation) ? data.by_operation : [];
      $("bp-operations-output").innerHTML = "<table><thead><tr><th>Operation</th><th class='right'>Calls</th><th class='right'>Input</th><th class='right'>Output</th><th class='right'>Total</th></tr></thead><tbody>"
        + operations.map((row) => "<tr><td>" + row.operation + "</td><td class='right'>" + fmtInt(row.events) + "</td><td class='right mono'>" + fmtInt(row.prompt_tokens)
          + "</td><td class='right mono'>" + fmtInt(row.completion_tokens) + "</td><td class='right mono'>" + fmtInt(row.total_tokens) + "</td></tr>").join("")
        + "</tbody></table>";
      const campaigns = Array.isArray(data.by_campaign) ? data.by_campaign : [];
      $("bp-campaigns-output").innerHTML = "<table><thead><tr><th>Run</th><th>Status</th><th class='right'>Calls</th><th class='right'>Tokens</th></tr></thead><tbody>"
        + campaigns.map((row) => "<tr><td>#" + row.workflow_run_id + " " + row.workflow_name + "</td><td>" + row.status + "</td><td class='right'>" + fmtInt(row.events)
          + "</td><td class='right mono'>" + fmtInt(row.total_tokens) + "</td></tr>").join("")
        + "</tbody></table>";
      const cost = data.totals && data.totals.cost ? data.totals.cost : {};
      $("bp-cost-output").textContent = JSON.stringify(cost, null, 2);
    }

    function renderSelectedUser(activity) {
      const usage = activity.usage || { totals: {}, by_model: [] };
      const funnel = activity.funnel || {};
      const behavior = activity.behavior || { summary: { totals: {} } };
      const totals = usage.totals || {};
      $("selected-user-hint").textContent = "Utilisateur #" + activity.user.user_id + " - " + activity.user.display_name;
      $("selected-user-output").innerHTML =
        "<div class='kpi-grid' style='grid-template-columns:repeat(2,minmax(0,1fr))'>"
        + "<div class='kpi'><span>Tokens</span><strong>" + fmtInt(totals.total_tokens) + "</strong></div>"
        + "<div class='kpi'><span>Cout verifie</span><strong>" + fmtMoney(totals.estimated_cost_usd) + "</strong></div>"
        + "<div class='kpi'><span>Workflows</span><strong>" + fmtInt(funnel.workflows_started) + "</strong></div>"
        + "<div class='kpi'><span>Actions UI</span><strong>" + fmtInt((behavior.summary && behavior.summary.totals && behavior.summary.totals.actions) || 0) + "</strong></div>"
        + "</div>"
        + "<h2>Funnel</h2>"
        + "<table><tbody>"
        + "<tr><td>Onboarding termine</td><td class='right'>" + fmtInt(funnel.onboarding_completed) + "</td></tr>"
        + "<tr><td>Profils sauvegardes</td><td class='right'>" + fmtInt(funnel.profiles_saved) + "</td></tr>"
        + "<tr><td>Lettres generees</td><td class='right'>" + fmtInt(funnel.letters_generated) + "</td></tr>"
        + "<tr><td>Envois tentes</td><td class='right'>" + fmtInt(funnel.sends_attempted) + "</td></tr>"
        + "</tbody></table>";
    }

    async function refresh() {
      setStatus("action-status", "Chargement...", "muted");
      const since = sinceParam();
      const scope = $("scope-select").value;
      const health = await api("/admin/console/health");
      const usage = await api("/admin/usage/summary" + query({ scope, since }));
      const behavior = await api("/admin/console/behavior" + query({ since, limit: 80 }));
      const llmObs = await api("/admin/llm-observability/summary");
      const promptVersions = await api("/admin/llm-observability/prompts");
      const promptEvals = await api("/admin/llm-observability/evaluations" + query({ limit: 80 }));
      const businessPlan = await api("/admin/usage/business-plan" + query({ scope, since }));
      const data = usage.data || {};
      const totals = data.totals || {};
      const obsData = llmObs.data || {};
      const obsTotals = (obsData.observability && obsData.observability.totals) || {};
      const integrations = obsData.integrations || [];
      $("kpi-tokens").textContent = fmtInt(totals.total_tokens);
      $("kpi-cost").textContent = fmtMoney(totals.estimated_cost_usd);
      $("kpi-users").textContent = fmtInt(totals.distinct_users);
      $("kpi-pages").textContent = fmtInt(behavior.summary.totals.page_views);
      $("kpi-actions").textContent = fmtInt(behavior.summary.totals.actions);
      $("kpi-llm-events").textContent = fmtInt(obsTotals.events);
      $("kpi-llm-errors").textContent = fmtInt(obsTotals.errors);
      $("kpi-llm-latency").textContent = fmtInt(obsTotals.avg_latency_ms) + " ms";
      $("kpi-llm-ttft").textContent = fmtInt(obsTotals.avg_time_to_first_token_ms) + " ms";
      $("kpi-integrations").textContent = fmtInt(integrations.filter((item) => item.status === "configured").length);
      renderUsers(data.by_user || []);
      renderModels(data.by_model || []);
      renderIntegrations(integrations);
      renderPrompts(promptVersions.data || []);
      renderEvaluations(promptEvals.data || []);
      renderBusinessPlan(businessPlan.data || {});
      renderCountTable("pages-output", behavior.summary.top_pages, "path", "Page");
      renderCountTable("actions-output", behavior.summary.top_actions, "target", "Action");
      renderEvents(behavior.recent_events || []);
      const healthMessage = health.recent_errors_count
        ? "Console a jour. " + health.recent_errors_count + " erreurs recentes a surveiller."
        : "Console a jour.";
      setStatus("action-status", healthMessage, health.recent_errors_count ? "warn" : "success");
    }

    async function loadUserActivity(userId) {
      if (!userId) return;
      const since = sinceParam();
      $("activity-user-id").value = userId;
      const result = await api("/admin/console/users/" + userId + "/activity" + query({ since }));
      renderSelectedUser(result);
      $("activity-output").textContent = JSON.stringify(result, null, 2);
    }

    $("login-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      setStatus("login-status", "Connexion...", "muted");
      try {
        const result = await api("/admin/auth/password-login", {
          method: "POST",
          body: JSON.stringify({
            password: $("admin-password").value,
            label: "standalone-admin-console",
          }),
        });
        sessionStorage.setItem(tokenKey, result.token);
        $("admin-password").value = "";
        showConsole(true);
        await refresh();
      } catch (error) {
        setStatus("login-status", error.message, "error");
      }
    });

    $("refresh-button").addEventListener("click", () => refresh().catch((error) => setStatus("action-status", error.message, "error")));
    $("period-select").addEventListener("change", () => refresh().catch((error) => setStatus("action-status", error.message, "error")));
    $("scope-select").addEventListener("change", () => refresh().catch((error) => setStatus("action-status", error.message, "error")));
    $("logout-button").addEventListener("click", () => {
      sessionStorage.removeItem(tokenKey);
      showConsole(false);
      setStatus("login-status", "Session admin fermee.", "muted");
    });

    $("user-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        await api("/auth/users", {
          method: "POST",
          body: JSON.stringify({
            email: $("new-user-email").value,
            display_name: $("new-user-name").value,
          }),
        });
        setStatus("action-status", "Utilisateur cree.", "success");
        await refresh();
      } catch (error) {
        setStatus("action-status", error.message, "error");
      }
    });

    $("token-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        const result = await api("/auth/sessions", {
          method: "POST",
          body: JSON.stringify({
            email: $("token-email").value,
            label: $("token-label").value || "beta-access",
          }),
        });
        $("token-output").textContent = result.token;
        setStatus("action-status", "Token genere. Il ne sera plus recuperable ensuite.", "success");
        await refresh();
      } catch (error) {
        setStatus("action-status", error.message, "error");
      }
    });

    $("activity-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        const result = await api("/admin/console/users/" + $("activity-user-id").value + "/activity" + query({ since: sinceParam() }));
        renderSelectedUser(result);
        $("activity-output").textContent = JSON.stringify(result, null, 2);
      } catch (error) {
        $("activity-output").textContent = error.message;
      }
    });

    if (token()) {
      showConsole(true);
      refresh().catch((error) => {
        sessionStorage.removeItem(tokenKey);
        showConsole(false);
        setStatus("login-status", error.message, "error");
      });
    }
  </script>
</body>
</html>
"""


def _is_spa_route(path: str) -> bool:
    return "." not in path


def _resolve_ui_file(ui_dist_dir: Path, relative_path: str) -> Path | None:
    candidate = (ui_dist_dir / relative_path).resolve()
    try:
        candidate.relative_to(ui_dist_dir.resolve())
    except ValueError:
        return None

    if candidate.is_file():
        return candidate
    return None


def _media_type_for_ui_file(path: Path) -> str | None:
    media_type, _ = mimetypes.guess_type(str(path))
    return media_type


def configure_ui_routes(app: FastAPI, config: ServerConfig) -> None:
    ui_dist_dir = config.ui_dist_dir
    index_path = ui_dist_dir / "index.html"
    api_prefix = config.api_prefix.lstrip("/")
    demo_path = config.resolved_root_dir / "demo" / "index.html"

    @app.get("/admin-console", include_in_schema=False)
    @app.get("/admin-console.html", include_in_schema=False)
    async def serve_admin_console() -> HTMLResponse:
        return HTMLResponse(_ADMIN_CONSOLE_HTML)

    if demo_path.exists():
        @app.get("/demo.html", include_in_schema=False)
        async def serve_demo() -> FileResponse:
            return FileResponse(demo_path, media_type="text/html")

    if not index_path.exists():
        return

    @app.get("/", include_in_schema=False)
    async def serve_ui_index() -> FileResponse:
        return FileResponse(index_path, media_type=_media_type_for_ui_file(index_path))

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_ui_asset_or_index(full_path: str) -> FileResponse:
        if full_path == "":
            return FileResponse(index_path, media_type=_media_type_for_ui_file(index_path))

        if full_path == api_prefix or full_path.startswith(f"{api_prefix}/"):
            raise HTTPException(status_code=404, detail="Not Found")

        if full_path == "ws" or full_path.startswith("ws/"):
            raise HTTPException(status_code=404, detail="Not Found")

        asset = _resolve_ui_file(ui_dist_dir, full_path)
        if asset is not None:
            return FileResponse(asset, media_type=_media_type_for_ui_file(asset))

        if _is_spa_route(full_path):
            return FileResponse(index_path, media_type=_media_type_for_ui_file(index_path))

        raise HTTPException(status_code=404, detail="Not Found")
