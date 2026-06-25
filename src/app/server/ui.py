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
    * { box-sizing: border-box; }
    body { margin: 0; background: #0b0b0f; color: #f4f6fb; }
    main { max-width: 1360px; margin: 0 auto; padding: 28px 24px 56px; }
    h1, h2 { margin: 0; }
    h1 { font-size: 28px; }
    h2 { font-size: 17px; }
    p { color: #aab7d2; line-height: 1.5; }
    label { display: grid; gap: 7px; font-size: 13px; color: #c8d6f2; }
    input, button, textarea, select {
      border-radius: 8px; border: 1px solid #343743; background: #12131a;
      color: #f4f6fb; padding: 10px 12px; font: inherit;
    }
    button { cursor: pointer; background: #705cf6; border-color: #705cf6; font-weight: 700; white-space: nowrap; }
    button:hover { filter: brightness(1.08); }
    button.secondary { background: transparent; border-color: #334765; }
    button.danger { background: #b42342; border-color: #b42342; }
    code, pre { background: #0f1016; border: 1px solid #303441; border-radius: 8px; }
    pre { overflow: auto; padding: 12px; max-height: 280px; }
    .hero { display: grid; grid-template-columns: 1fr auto; gap: 20px; align-items: end; margin-bottom: 18px; }
    .filters { display: flex; gap: 10px; flex-wrap: wrap; align-items: end; }
    .admin-layout { display: grid; grid-template-columns: 220px minmax(0, 1fr); gap: 18px; align-items: start; }
    .side-nav { position: sticky; top: 18px; display: grid; gap: 8px; background: #15161d; border: 1px solid #303441; border-radius: 8px; padding: 10px; }
    .side-nav button { text-align: left; background: transparent; border-color: transparent; color: #c5c9d6; }
    .side-nav button.active { background: #241f43; border-color: #705cf6; color: #fff; }
    .admin-content { display: grid; gap: 16px; min-width: 0; }
    .panel { display: none; gap: 16px; min-width: 0; }
    .panel.active { display: grid; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
    .grid-wide { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(380px, .65fr); gap: 16px; }
    .users-layout { display: grid; grid-template-columns: 1fr; gap: 16px; align-items: start; }
    .model-layout { display: grid; grid-template-columns: 1fr; gap: 16px; align-items: start; }
    .model-tables { display: grid; grid-template-columns: 1fr; gap: 16px; }
    .kpi-grid { display: grid; grid-template-columns: repeat(5, minmax(150px, 1fr)); gap: 12px; margin: 16px 0; }
    .kpi { background: #161820; border: 1px solid #303441; border-radius: 8px; padding: 14px; min-height: 88px; }
    .kpi span { display: block; color: #a7adbd; font-size: 12px; }
    .kpi strong { display: block; margin-top: 8px; font-size: 25px; }
    .card { background: #161820; border: 1px solid #303441; border-radius: 8px; padding: 16px; min-width: 0; }
    .section-title { display: flex; align-items: start; justify-content: space-between; gap: 16px; margin-bottom: 12px; }
    .section-title p { margin: 4px 0 0; }
    .row { display: flex; gap: 10px; align-items: end; flex-wrap: wrap; }
    .row > label { flex: 1 1 180px; }
    .toolbar { display: flex; gap: 10px; flex-wrap: wrap; margin: 18px 0; }
    .muted { color: #a7adbd; }
    .error { color: #ff7d94; }
    .success { color: #82e6ad; }
    .warn { color: #ffd166; }
    .table-wrap { overflow-x: auto; border: 1px solid #303441; border-radius: 8px; }
    .table-scroll { max-height: 520px; overflow: auto; }
    table { width: 100%; border-collapse: collapse; margin-top: 10px; }
    .table-wrap table { margin-top: 0; }
    th, td { text-align: left; padding: 9px; border-bottom: 1px solid #303441; }
    th { color: #c9d2e8; font-size: 12px; text-transform: uppercase; }
    .table-scroll th { position: sticky; top: 0; background: #161820; z-index: 1; }
    tr[data-user-id] { cursor: pointer; }
    tr[data-user-id]:hover { background: #202331; }
    .actions-cell { display: flex; gap: 6px; flex-wrap: wrap; min-width: 0; }
    .actions-cell button { padding: 7px 9px; font-size: 13px; }
    .right { text-align: right; }
    .pill { display: inline-flex; align-items: center; border-radius: 999px; padding: 3px 8px; background: #242838; color: #d6def2; font-size: 12px; }
    .mono { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }
    .compact { max-height: 220px; font-size: 12px; }
    .empty-state { color: #a7adbd; padding: 16px; border: 1px dashed #3a3f4c; border-radius: 8px; }
    .fact-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }
    .fact { border: 1px solid #303441; border-radius: 8px; padding: 12px; background: #12131a; min-width: 0; }
    .fact span { display: block; color: #a7adbd; font-size: 12px; margin-bottom: 6px; }
    .fact strong { display: block; overflow-wrap: break-word; }
    .model-list { display: grid; gap: 10px; }
    .model-card { display: grid; grid-template-columns: minmax(0, 1.7fr) repeat(3, minmax(84px, .45fr)) minmax(118px, auto); gap: 12px; align-items: center; border: 1px solid #303441; border-radius: 8px; padding: 12px; background: #12131a; }
    .model-name { min-width: 0; overflow-wrap: break-word; }
    .model-actions { display: flex; gap: 8px; justify-content: flex-end; flex-wrap: wrap; }
    .user-list { display: grid; gap: 10px; }
    .user-card { display: grid; grid-template-columns: minmax(0, 1fr) repeat(3, minmax(94px, 130px)); gap: 14px; align-items: center; border: 1px solid #303441; border-radius: 8px; padding: 12px; background: #12131a; }
    .user-main { min-width: 0; overflow-wrap: break-word; }
    .user-card .actions-cell { grid-column: 1 / -1; }
    .integration-list { display: grid; gap: 10px; }
    .integration-card { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 8px 12px; align-items: start; border: 1px solid #303441; border-radius: 8px; padding: 12px; background: #12131a; }
    .integration-reason { grid-column: 1 / -1; overflow-wrap: anywhere; }
    .usage-list { display: grid; gap: 10px; }
    .usage-sections { display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 16px; align-items: start; }
    .usage-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(96px, 1fr)); gap: 12px; align-items: center; border: 1px solid #303441; border-radius: 8px; padding: 12px; background: #12131a; min-width: 0; width: 100%; }
    .usage-label { grid-column: 1 / -1; min-width: 0; overflow-wrap: break-word; }
    .prompt-workspace { display: grid; grid-template-columns: minmax(280px, .9fr) minmax(0, 1.1fr); gap: 16px; align-items: start; }
    .prompt-list { display: grid; gap: 10px; }
    .prompt-card { display: grid; gap: 8px; border: 1px solid #303441; border-radius: 8px; padding: 12px; background: #12131a; min-width: 0; }
    .prompt-meta { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; color: #a7adbd; font-size: 12px; }
    .prompt-actions { display: flex; gap: 8px; flex-wrap: wrap; }
    .prompt-text { width: 100%; min-height: 280px; resize: vertical; font-family: ui-monospace, SFMono-Regular, Consolas, monospace; line-height: 1.45; }
    .prompt-compare { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
    .prompt-compare pre { max-height: none; white-space: pre-wrap; overflow-wrap: anywhere; }
    .status-configured { background: #123826; color: #9ef1bd; }
    .status-degraded { background: #3a2d12; color: #ffd166; }
    .status-disabled { background: #2a2d38; color: #c5c9d6; }
    .status-error { background: #421923; color: #ff9aaa; }
    @media (max-width: 980px) {
      main { padding: 20px 14px 44px; }
      .hero, .admin-layout, .grid-wide, .users-layout, .model-layout, .model-tables, .prompt-workspace, .prompt-compare { grid-template-columns: 1fr; }
      .side-nav { position: static; grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .model-card, .user-card, .integration-card, .usage-row { grid-template-columns: 1fr; }
      .model-actions { justify-content: flex-start; }
    }
  </style>
</head>
<body>
  <main>
    <header id="standalone-header">
      <h1>FastJob Admin</h1>
      <p>Console separee de l'application utilisateur. Le token admin reste dans sessionStorage et n'est pas partage avec le token utilisateur.</p>
    </header>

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
      <p id="action-status" class="muted"></p>
      <div class="admin-layout">
        <nav class="side-nav" aria-label="Navigation admin">
          <button type="button" class="active" data-tab="users">Utilisateurs</button>
          <button type="button" data-tab="llm">Modeles LLM</button>
          <button type="button" data-tab="business">Couts LLM</button>
          <button type="button" data-tab="observability">Observabilite</button>
          <button type="button" data-tab="behavior">Comportement</button>
        </nav>
        <div class="admin-content">
          <section class="panel active" data-panel="users">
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
            <div class="users-layout">
              <section class="card">
                <div class="section-title">
                  <div>
                    <h2>Utilisateurs</h2>
                    <p class="muted">Comptes, sessions, tokens et statut d'acces.</p>
                  </div>
                </div>
                <div id="users-output" class="user-list"></div>
              </section>
              <section class="card">
                <h2>Utilisateur selectionne</h2>
                <p id="selected-user-hint" class="muted">Cliquez un utilisateur pour voir son activite, son funnel et sa consommation.</p>
                <div id="selected-user-output"></div>
                <h2 style="margin-top:16px">Token genere</h2>
                <pre id="token-output" class="compact">Aucun token genere dans cette session.</pre>
              </section>
            </div>
            <section class="card">
              <h2>Activite utilisateur brute</h2>
              <form id="activity-form" class="row">
                <label>ID utilisateur
                  <input id="activity-user-id" type="number" min="1" required>
                </label>
                <button type="submit" class="secondary">Charger</button>
              </form>
              <pre id="activity-output">Aucune activite chargee.</pre>
            </section>
          </section>

          <section class="panel" data-panel="llm">
            <section class="card">
              <div class="section-title">
                <div>
                  <h2>Modeles LLM locaux</h2>
                  <p class="muted">Gestion Ollama locale: modeles installes, modeles charges, pull, suppression et test rapide.</p>
                </div>
              </div>
              <div class="row">
                <label>Modele a installer
                  <input id="pull-model-name" placeholder="qwen3:8b">
                </label>
                <button id="pull-model-button" type="button">Telecharger</button>
              </div>
              <div class="model-layout" style="margin-top:16px">
                <div>
                  <h2>Etat Ollama</h2>
                  <div id="llm-model-status-output" class="fact-grid"></div>
                  <h2 style="margin-top:16px">Par modele</h2>
                  <div id="models-output"></div>
                </div>
                <div class="model-tables">
                  <div>
                    <h2>Modeles installes</h2>
                    <div id="llm-models-output" class="model-list"></div>
                  </div>
                  <div>
                    <h2>Modeles en memoire</h2>
                    <div id="llm-running-models-output" class="model-list"></div>
                  </div>
                </div>
              </div>
            </section>
          </section>

          <section class="panel" data-panel="business">
            <section class="card">
              <div class="section-title">
                <div>
                  <h2>Usage et couts LLM</h2>
                  <p class="muted">Tokens mesures par utilisateur, operation, campagne et etape workflow. Les couts restent vides sans profil tarifaire verifie.</p>
                </div>
              </div>
              <div class="kpi-grid">
                <div class="kpi"><span>Min tokens / user</span><strong id="bp-user-min">-</strong></div>
                <div class="kpi"><span>Moy tokens / user</span><strong id="bp-user-avg">-</strong></div>
                <div class="kpi"><span>Mediane / user</span><strong id="bp-user-med">-</strong></div>
                <div class="kpi"><span>P95 / user</span><strong id="bp-user-p95">-</strong></div>
                <div class="kpi"><span>Max / campagne</span><strong id="bp-campaign-max">-</strong></div>
              </div>
              <div class="usage-sections">
                <div>
                  <h2>Par operation</h2>
                  <div id="bp-operations-output" class="usage-list"></div>
                </div>
                <div>
                  <h2>Par campagne</h2>
                  <div id="bp-campaigns-output" class="usage-list"></div>
                </div>
                <div>
                  <h2>Par etape workflow</h2>
                  <div id="bp-steps-output" class="usage-list"></div>
                </div>
                <div>
                  <h2>Profil cout</h2>
                  <div id="bp-cost-output" class="fact-grid"></div>
                </div>
              </div>
            </section>
          </section>

          <section class="panel" data-panel="observability">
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
                  <div id="stack-output" class="integration-list" style="margin-bottom:12px"></div>
                  <div id="integrations-output" class="integration-list"></div>
                </div>
                <div>
                  <h2>Evals recentes</h2>
                  <div id="evals-output" class="table-wrap"></div>
                </div>
              </div>
              <h2 style="margin-top:16px">Prompts applicatifs</h2>
              <div class="prompt-workspace">
                <div>
                  <div id="prompts-output" class="prompt-list"></div>
                </div>
                <div>
                  <div id="prompt-detail-output" class="empty-state">Selectionnez un prompt pour voir son contenu.</div>
                  <h2 style="margin-top:16px">Comparaison</h2>
                  <div id="prompt-compare-output" class="prompt-compare"></div>
                </div>
              </div>
            </section>
          </section>

          <section class="panel" data-panel="behavior">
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
          </section>
        </div>
      </div>
    </section>
  </main>
  <script>
    const tokenKey = "fastjob.admin.token";
    const $ = (id) => document.getElementById(id);
    const adminState = {
      activeTab: "users",
      accounts: [],
      usage: { data: { totals: {}, by_user: [], by_model: [] } },
      behavior: null,
      health: null,
      prompts: [],
      promptCompare: { left: null, right: null },
    };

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

    function fmtBytes(value) {
      const bytes = Number(value || 0);
      if (!bytes) return "-";
      const units = ["B", "KB", "MB", "GB", "TB"];
      let size = bytes;
      let unit = 0;
      while (size >= 1024 && unit < units.length - 1) {
        size = size / 1024;
        unit += 1;
      }
      return size.toFixed(unit === 0 ? 0 : 1) + " " + units[unit];
    }

    function esc(value) {
      return String(value === null || value === undefined ? "" : value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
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
      $("standalone-header").hidden = open;
    }

    function showTab(name) {
      adminState.activeTab = name || "users";
      document.querySelectorAll("[data-tab]").forEach((button) => {
        button.classList.toggle("active", button.getAttribute("data-tab") === adminState.activeTab);
      });
      document.querySelectorAll("[data-panel]").forEach((panel) => {
        panel.classList.toggle("active", panel.getAttribute("data-panel") === adminState.activeTab);
      });
    }

    function emptyTable(message) {
      return "<div class='empty-state'>" + message + "</div>";
    }

    function renderUsers(accounts, usageRows) {
      const rows = Array.isArray(accounts) ? accounts : [];
      const usageByUser = new Map((Array.isArray(usageRows) ? usageRows : []).map((row) => [String(row.user_id), row]));
      if (!rows.length) {
        $("users-output").innerHTML = emptyTable("Aucun utilisateur.");
        return;
      }
      $("users-output").innerHTML = rows.map((user) => {
          const usage = usageByUser.get(String(user.user_id)) || {};
          const action = user.status === "active" ? "suspend" : "enable";
          return "<div class='user-card' data-user-id='" + user.user_id + "'><div class='user-main'><strong>" + (user.display_name || "-") + "</strong><div class='muted'>" + (user.email || "-") + "</div><div class='mono muted'>#" + user.user_id + "</div></div>"
            + "<div><span class='muted'>Statut</span><div><span class='pill'>" + user.status + "</span></div></div>"
            + "<div><span class='muted'>Type</span><div>" + (user.account_kind || (user.is_admin ? "admin" : "tester")) + "</div></div>"
            + "<div><span class='muted'>Usage</span><div class='mono'>" + fmtInt(usage.total_tokens) + " tokens</div><div class='mono muted'>" + fmtInt(user.sessions_count) + " sessions</div></div>"
            + "<div class='actions-cell'><button class='secondary' data-user-action='open' data-user-id='" + user.user_id + "'>Voir</button> "
            + "<button class='secondary' data-user-action='token' data-user-id='" + user.user_id + "'>Token</button> "
            + "<button class='" + (action === "suspend" ? "danger" : "secondary") + "' data-user-action='" + action + "' data-user-id='" + user.user_id + "'>" + (action === "suspend" ? "Suspendre" : "Activer") + "</button> "
            + "<button class='danger' data-user-action='revoke' data-user-id='" + user.user_id + "'>Revoquer sessions</button></div></div>";
        }).join("");
      document.querySelectorAll("[data-user-id]").forEach((row) => {
        if (row.classList.contains("user-card")) {
          row.addEventListener("click", () => loadUserActivity(row.getAttribute("data-user-id")));
        }
      });
      document.querySelectorAll("[data-user-action]").forEach((button) => {
        button.addEventListener("click", (event) => {
          event.stopPropagation();
          handleUserAction(button.getAttribute("data-user-action"), button.getAttribute("data-user-id")).catch((error) => setStatus("action-status", error.message, "error"));
        });
      });
    }

    function renderModels(models) {
      const rows = Array.isArray(models) ? models : [];
      if (!rows.length) {
        $("models-output").innerHTML = emptyTable("Aucune consommation par modele.");
        return;
      }
      $("models-output").innerHTML = "<div class='model-list'>"
        + rows.map((model) => "<div class='model-card'><div class='model-name'><strong>" + model.model + "</strong><div class='muted'>" + fmtInt(model.events) + " requetes</div></div>"
          + "<div><span class='muted'>Input</span><div class='mono'>" + fmtInt(model.prompt_tokens) + "</div></div>"
          + "<div><span class='muted'>Output</span><div class='mono'>" + fmtInt(model.completion_tokens) + "</div></div>"
          + "<div><span class='muted'>Cout</span><div class='mono'>" + fmtMoney(model.estimated_cost_usd) + "</div></div>"
          + "<div></div></div>").join("")
        + "</div>";
    }

    function renderCountTable(id, rows, firstKey, firstLabel) {
      const data = Array.isArray(rows) ? rows : [];
      if (!data.length) {
        $(id).innerHTML = emptyTable("Aucune donnee.");
        return;
      }
      $(id).innerHTML = "<table><thead><tr><th>" + firstLabel + "</th><th class='right'>Events</th></tr></thead><tbody>"
        + data.map((row) => "<tr><td>" + (row[firstKey] || "-") + "</td><td class='right mono'>" + fmtInt(row.events) + "</td></tr>").join("")
        + "</tbody></table>";
    }

    function renderEvents(events) {
      const rows = Array.isArray(events) ? events : [];
      if (!rows.length) {
        $("events-output").innerHTML = emptyTable("Aucun evenement recent.");
        return;
      }
      $("events-output").innerHTML = "<table><thead><tr><th>Date</th><th>User</th><th>Event</th><th>Path</th><th>Target</th></tr></thead><tbody>"
        + rows.map((event) => "<tr><td class='mono'>" + (event.created_at || "-") + "</td><td>" + (event.user_id || "-") + "</td><td>" + event.event
          + "</td><td>" + (event.path || "-") + "</td><td>" + (event.target || "-") + "</td></tr>").join("")
        + "</tbody></table>";
    }

    function renderIntegrations(rows) {
      const data = Array.isArray(rows) ? rows : [];
      if (!data.length) {
        $("integrations-output").innerHTML = emptyTable("Aucune integration configuree.");
        return;
      }
      $("integrations-output").innerHTML = data.map((item) => {
        const statusClass = item.status === "configured" ? "status-configured" : item.status === "degraded" ? "status-degraded" : item.status === "error" ? "status-error" : "status-disabled";
        return "<div class='integration-card'><strong>" + item.label + "</strong><span class='pill " + statusClass + "'>" + item.status + "</span><div class='integration-reason'><div class='mono'>" + (item.url || "-") + "</div><p class='muted'>" + (item.reason || "Configuration non renseignee.") + "</p></div></div>";
      }).join("");
    }

    function renderStackStatus(stack) {
      const data = stack || {};
      const statusClass = data.status === "running" ? "status-configured" : data.status === "starting" || data.status === "ready" ? "status-degraded" : data.status === "error" ? "status-error" : "status-disabled";
      const services = Array.isArray(data.services) ? data.services.join(", ") : "-";
      const running = Array.isArray(data.running) && data.running.length ? data.running.join(", ") : "aucun";
      const startControl = data.status === "running" || data.status === "starting"
        ? "<p class='muted'>Demarrage automatique actif au lancement du serveur.</p>"
        : "<button type='button' id='stack-start-button'>Relancer la stack</button>";
      $("stack-output").innerHTML =
        "<div class='integration-card'><strong>Stack locale Docker Compose</strong><span class='pill " + statusClass + "'>" + esc(data.status || "unknown") + "</span>"
        + "<div class='integration-reason'><div class='mono'>" + esc(data.compose_file || "-") + "</div>"
        + "<p class='muted'>" + esc(data.message || "Statut indisponible.") + "</p>"
        + "<p class='muted'>Services inclus: " + esc(services) + "</p>"
        + "<p class='muted'>Services en cours: " + esc(running) + "</p>"
        + startControl + "</div></div>";
      const startButton = $("stack-start-button");
      if (!startButton) {
        return;
      }
      startButton.addEventListener("click", async () => {
        setStatus("action-status", "Demarrage de la stack observabilite...", "muted");
        try {
          const result = await api("/admin/llm-observability/stack/start", { method: "POST" });
          renderStackStatus(result.data || {});
          await loadObservabilityPanel();
          const stackStatus = result.data && result.data.status ? result.data.status : "";
          const statusKind = stackStatus === "running" || stackStatus === "ready" || stackStatus === "starting" ? "success" : "error";
          setStatus("action-status", result.data && result.data.message ? result.data.message : "Action stack terminee.", statusKind);
        } catch (error) {
          setStatus("action-status", error.message, "error");
        }
      });
    }

    function renderPrompts(rows) {
      const data = Array.isArray(rows) ? rows : [];
      adminState.prompts = data;
      if (!data.length) {
        $("prompts-output").innerHTML = emptyTable("Aucun prompt versionne.");
        $("prompt-detail-output").innerHTML = emptyTable("Aucun prompt applicatif trouve.");
        $("prompt-compare-output").innerHTML = "";
        return;
      }
      $("prompts-output").innerHTML = data.map((item, index) => {
        const metadata = item.metadata || {};
        return "<div class='prompt-card'>"
          + "<div><strong>" + esc(item.name) + "</strong><div class='muted'>" + esc(item.description || "Prompt applicatif") + "</div></div>"
          + "<div class='prompt-meta'><span class='pill'>" + esc(metadata.source_type || "registered") + "</span><span class='mono'>" + esc(item.version) + "</span><span>" + fmtInt(metadata.prompt_length) + " chars</span></div>"
          + "<div class='prompt-actions'><button class='secondary' data-prompt-view='" + index + "'>Voir</button><button class='secondary' data-prompt-left='" + index + "'>Comparer A</button><button class='secondary' data-prompt-right='" + index + "'>Comparer B</button></div>"
          + "</div>";
      }).join("");
      document.querySelectorAll("[data-prompt-view]").forEach((button) => {
        button.addEventListener("click", () => renderPromptDetail(data[Number(button.getAttribute("data-prompt-view"))]));
      });
      document.querySelectorAll("[data-prompt-left]").forEach((button) => {
        button.addEventListener("click", () => {
          adminState.promptCompare.left = data[Number(button.getAttribute("data-prompt-left"))];
          renderPromptCompare();
        });
      });
      document.querySelectorAll("[data-prompt-right]").forEach((button) => {
        button.addEventListener("click", () => {
          adminState.promptCompare.right = data[Number(button.getAttribute("data-prompt-right"))];
          renderPromptCompare();
        });
      });
      renderPromptDetail(data[0]);
      adminState.promptCompare.left = data[0];
      adminState.promptCompare.right = data[1] || null;
      renderPromptCompare();
    }

    function promptTextOrMetadata(item) {
      if (!item) return "";
      if (item.prompt_text) return item.prompt_text;
      const metadata = item.metadata || {};
      return "Texte non stocke. Empreinte: " + (metadata.prompt_fingerprint || "-") + "\\nLongueur: " + fmtInt(metadata.prompt_length) + " caracteres";
    }

    function renderPromptDetail(item) {
      if (!item) {
        $("prompt-detail-output").innerHTML = emptyTable("Selectionnez un prompt.");
        return;
      }
      const metadata = item.metadata || {};
      const text = promptTextOrMetadata(item);
      $("prompt-detail-output").innerHTML =
        "<div class='card' style='padding:12px'><div class='section-title'><div><h2>" + esc(item.name) + "</h2><p class='muted'>" + esc(metadata.source || item.description || "") + "</p></div><span class='pill'>" + esc(item.version) + "</span></div>"
        + "<textarea id='prompt-editor' class='prompt-text'>" + esc(text) + "</textarea>"
        + "<div class='row' style='margin-top:10px'><label>Nouvelle version<input id='prompt-new-version' value='" + esc(item.version === "source" ? "v1" : item.version + "-copy") + "'></label>"
        + "<button type='button' id='prompt-save-version'>Creer version derivee</button></div>"
        + "<p class='muted'>Les templates applicatifs peuvent etre relus et compares ici. La version derivee enregistre une empreinte et des metadonnees, pas de contenu prive brut.</p></div>";
      $("prompt-save-version").addEventListener("click", () => {
        const version = $("prompt-new-version").value.trim();
        const promptText = $("prompt-editor").value;
        if (!version || !promptText) return;
        api("/admin/llm-observability/prompts", {
          method: "POST",
          body: JSON.stringify({
            name: item.name,
            version,
            description: "Derived from " + item.version,
            active: true,
            prompt_text: promptText,
            metadata: { derived_from: item.version, source_type: "registered" },
          }),
        })
          .then(() => loadObservabilityPanel())
          .catch((error) => setStatus("action-status", error.message, "error"));
      });
    }

    function renderPromptCompare() {
      const left = adminState.promptCompare.left;
      const right = adminState.promptCompare.right;
      if (!left && !right) {
        $("prompt-compare-output").innerHTML = emptyTable("Selectionnez deux prompts a comparer.");
        return;
      }
      const panel = (item, label) => "<div><h3>" + label + "</h3><div class='muted'>" + esc(item ? item.name + " / " + item.version : "-") + "</div><pre>" + esc(promptTextOrMetadata(item)) + "</pre></div>";
      $("prompt-compare-output").innerHTML = panel(left, "A") + panel(right, "B");
    }

    function renderEvaluations(rows) {
      const data = Array.isArray(rows) ? rows : [];
      if (!data.length) {
        $("evals-output").innerHTML = emptyTable("Aucune evaluation.");
        return;
      }
      $("evals-output").innerHTML = "<table><thead><tr><th>Prompt</th><th>Eval</th><th class='right'>Score</th><th>Label</th></tr></thead><tbody>"
        + data.map((item) => "<tr><td>" + item.prompt_name + "</td><td>" + item.evaluator + "</td><td class='right mono'>" + Number(item.score || 0).toFixed(3) + "</td><td><span class='pill'>" + item.label + "</span></td></tr>").join("")
        + "</tbody></table>";
    }

    function renderLocalModels(payload) {
      const data = payload && payload.data ? payload.data : {};
      const configured = data.configured_models || {};
      $("llm-model-status-output").innerHTML =
        "<div class='fact'><span>Ollama</span><strong>" + (data.reachable ? "joignable" : "indisponible") + "</strong></div>"
        + "<div class='fact'><span>Version</span><strong>" + (data.version || "-") + "</strong></div>"
        + "<div class='fact'><span>Modele primaire</span><strong>" + (configured.primary_model || "-") + "</strong></div>"
        + "<div class='fact'><span>Modele secondaire</span><strong>" + (configured.secondary_model || "-") + "</strong></div>"
        + (data.error ? "<div class='fact'><span>Erreur</span><strong>" + data.error + "</strong></div>" : "");
      const available = Array.isArray(data.available_models) ? data.available_models : [];
      if (!available.length) {
        $("llm-models-output").innerHTML = emptyTable(data.reachable ? "Aucun modele installe." : "Ollama indisponible.");
      } else {
      $("llm-models-output").innerHTML = available.map((model) => {
          const details = model.details || {};
          const name = model.name || model.model || "-";
          return "<div class='model-card'><div class='model-name'><strong class='mono'>" + name + "</strong><div class='muted'>" + (details.family || "-") + "</div></div>"
            + "<div><span class='muted'>Parametres</span><div>" + (details.parameter_size || "-") + "</div></div>"
            + "<div><span class='muted'>Taille</span><div class='mono'>" + fmtBytes(model.size) + "</div></div>"
            + "<div><span class='muted'>Format</span><div>" + (details.format || "-") + "</div></div>"
            + "<div class='model-actions'><button class='secondary' data-model-action='test' data-model-name='" + name + "'>Tester</button>"
            + "<button class='danger' data-model-action='delete' data-model-name='" + name + "'>Supprimer</button></div></div>";
        }).join("");
      }
      const running = Array.isArray(data.running_models) ? data.running_models : [];
      if (!running.length) {
        $("llm-running-models-output").innerHTML = emptyTable("Aucun modele charge.");
      } else {
      $("llm-running-models-output").innerHTML = running.map((model) => "<div class='model-card'><div class='model-name'><strong class='mono'>" + (model.name || model.model || "-") + "</strong></div>"
        + "<div><span class='muted'>VRAM</span><div class='mono'>" + fmtBytes(model.size_vram) + "</div></div>"
        + "<div><span class='muted'>Expire</span><div>" + (model.expires_at || "-") + "</div></div><div></div><div></div></div>").join("");
      }
      document.querySelectorAll("[data-model-action]").forEach((button) => {
        button.addEventListener("click", (event) => {
          event.stopPropagation();
          handleModelAction(button.getAttribute("data-model-action"), button.getAttribute("data-model-name")).catch((error) => setStatus("action-status", error.message, "error"));
        });
      });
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
      if (!operations.length) {
        $("bp-operations-output").innerHTML = emptyTable("Aucune operation LLM.");
      } else {
      $("bp-operations-output").innerHTML = operations.map((row) => "<div class='usage-row'><div class='usage-label'><strong>" + (row.operation || "unknown") + "</strong></div>"
        + "<div><span class='muted'>Calls</span><div class='mono'>" + fmtInt(row.events) + "</div></div>"
        + "<div><span class='muted'>Input</span><div class='mono'>" + fmtInt(row.prompt_tokens) + "</div></div>"
        + "<div><span class='muted'>Output</span><div class='mono'>" + fmtInt(row.completion_tokens) + "</div></div>"
        + "<div><span class='muted'>Total</span><div class='mono'>" + fmtInt(row.total_tokens) + "</div></div></div>").join("");
      }
      const campaigns = Array.isArray(data.by_campaign) ? data.by_campaign : [];
      if (!campaigns.length) {
        $("bp-campaigns-output").innerHTML = emptyTable("Aucune campagne mesuree.");
      } else {
      $("bp-campaigns-output").innerHTML = campaigns.map((row) => "<div class='usage-row'><div class='usage-label'><strong>#" + row.workflow_run_id + " " + (row.workflow_name || "") + "</strong><div class='muted'>" + (row.status || "-") + "</div></div>"
        + "<div><span class='muted'>Calls</span><div class='mono'>" + fmtInt(row.events) + "</div></div>"
        + "<div><span class='muted'>Tokens</span><div class='mono'>" + fmtInt(row.total_tokens) + "</div></div>"
        + "<div></div><div></div></div>").join("");
      }
      const steps = Array.isArray(data.by_workflow_step) ? data.by_workflow_step : [];
      if (!steps.length) {
        $("bp-steps-output").innerHTML = emptyTable("Aucune etape workflow mesuree.");
      } else {
      $("bp-steps-output").innerHTML = steps.map((row) => "<div class='usage-row'><div class='usage-label'><strong>" + (row.workflow_step_name || "unknown") + "</strong></div>"
        + "<div><span class='muted'>Calls</span><div class='mono'>" + fmtInt(row.events) + "</div></div>"
        + "<div><span class='muted'>Input</span><div class='mono'>" + fmtInt(row.prompt_tokens) + "</div></div>"
        + "<div><span class='muted'>Output</span><div class='mono'>" + fmtInt(row.completion_tokens) + "</div></div>"
        + "<div><span class='muted'>Total</span><div class='mono'>" + fmtInt(row.total_tokens) + "</div></div></div>").join("");
      }
      const cost = data.totals && data.totals.cost ? data.totals.cost : {};
      $("bp-cost-output").innerHTML =
        "<div class='fact'><span>Statut</span><strong>" + (cost.status || "not_configured") + "</strong></div>"
        + "<div class='fact'><span>Profil</span><strong>" + (cost.profile || "-") + "</strong></div>"
        + "<div class='fact'><span>Devise</span><strong>" + (cost.currency || "-") + "</strong></div>"
        + "<div class='fact'><span>Message</span><strong>" + (cost.message || "Aucun profil tarifaire verifie selectionne.") + "</strong></div>";
    }

    function renderSelectedUser(activity, sessionsPayload, inventoryPayload) {
      const usage = activity.usage || { totals: {}, by_model: [] };
      const funnel = activity.funnel || {};
      const behavior = activity.behavior || { summary: { totals: {} } };
      const totals = usage.totals || {};
      const sessions = sessionsPayload && Array.isArray(sessionsPayload.sessions) ? sessionsPayload.sessions : [];
      const inventory = inventoryPayload && Array.isArray(inventoryPayload.tables) ? inventoryPayload.tables : [];
      $("selected-user-hint").textContent = "Utilisateur #" + activity.user.user_id + " - " + activity.user.display_name;
      $("selected-user-output").innerHTML =
        "<div class='toolbar'>"
        + "<button class='secondary' data-user-action='token' data-user-id='" + activity.user.user_id + "'>Creer un token</button>"
        + "<button class='danger' data-user-action='purge' data-user-id='" + activity.user.user_id + "'>Supprimer donnees utilisateur</button>"
        + "</div>"
        + "<div class='kpi-grid' style='grid-template-columns:repeat(2,minmax(0,1fr))'>"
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
        + "</tbody></table>"
        + "<h2 style='margin-top:16px'>Sessions</h2>"
        + "<table><thead><tr><th>ID</th><th>Label</th><th>Etat</th><th>Empreinte</th><th>Action</th></tr></thead><tbody>"
        + sessions.map((session) => "<tr><td>" + session.session_id + "</td><td>" + (session.label || "-") + "</td><td>" + (session.revoked ? "revoquee" : "active") + "</td><td class='mono'>" + session.token_fingerprint + "</td><td>"
          + (session.revoked ? "-" : "<button class='danger' data-session-revoke='" + session.session_id + "' data-user-id='" + activity.user.user_id + "'>Revoquer</button>") + "</td></tr>").join("")
        + "</tbody></table>"
        + "<h2 style='margin-top:16px'>Inventaire donnees</h2>"
        + "<table><thead><tr><th>Table</th><th class='right'>Lignes</th></tr></thead><tbody>"
        + inventory.filter((row) => row.rows > 0).map((row) => "<tr><td>" + row.table + "</td><td class='right mono'>" + fmtInt(row.rows) + "</td></tr>").join("")
        + "</tbody></table>";
      document.querySelectorAll("[data-session-revoke]").forEach((button) => {
        button.addEventListener("click", (event) => {
          event.stopPropagation();
          const sessionId = button.getAttribute("data-session-revoke");
          const userId = button.getAttribute("data-user-id");
          api("/admin/console/users/" + userId + "/sessions/" + sessionId + "/revoke", { method: "POST" })
            .then(() => loadUserActivity(userId))
            .catch((error) => setStatus("action-status", error.message, "error"));
        });
      });
      document.querySelectorAll("#selected-user-output [data-user-action]").forEach((button) => {
        button.addEventListener("click", (event) => {
          event.stopPropagation();
          handleUserAction(button.getAttribute("data-user-action"), button.getAttribute("data-user-id"))
            .catch((error) => setStatus("action-status", error.message, "error"));
        });
      });
    }

    async function loadBaseData() {
      setStatus("action-status", "Chargement...", "muted");
      const since = sinceParam();
      const scope = $("scope-select").value;
      const [health, accounts, usage] = await Promise.all([
        api("/admin/console/health"),
        api("/admin/console/users"),
        api("/admin/usage/summary" + query({ scope, since })),
      ]);
      adminState.health = health;
      adminState.accounts = accounts || [];
      adminState.usage = usage || { data: { totals: {}, by_user: [], by_model: [] } };
      const data = usage.data || {};
      const totals = data.totals || {};
      $("kpi-tokens").textContent = fmtInt(totals.total_tokens);
      $("kpi-cost").textContent = fmtMoney(totals.estimated_cost_usd);
      $("kpi-users").textContent = fmtInt(totals.distinct_users);
      if (!adminState.behavior) {
        $("kpi-pages").textContent = "-";
        $("kpi-actions").textContent = "-";
      }
    }

    async function loadUsersPanel() {
      const data = adminState.usage.data || {};
      renderUsers(adminState.accounts || [], data.by_user || []);
    }

    async function loadLlmPanel() {
      const [localModels] = await Promise.all([
        api("/admin/llm-models/status"),
      ]);
      const data = adminState.usage.data || {};
      renderModels(data.by_model || []);
      renderLocalModels(localModels);
    }

    async function loadBusinessPanel() {
      const since = sinceParam();
      const scope = $("scope-select").value;
      const businessPlan = await api("/admin/usage/business-plan" + query({ scope, since }));
      renderBusinessPlan(businessPlan.data || {});
    }

    async function loadObservabilityPanel() {
      const [llmObs, promptVersions, promptEvals, stack] = await Promise.all([
        api("/admin/llm-observability/summary"),
        api("/admin/llm-observability/prompts"),
        api("/admin/llm-observability/evaluations" + query({ limit: 80 })),
        api("/admin/llm-observability/stack"),
      ]);
      const obsData = llmObs.data || {};
      const obsTotals = (obsData.observability && obsData.observability.totals) || {};
      const integrations = obsData.integrations || [];
      $("kpi-llm-events").textContent = fmtInt(obsTotals.events);
      $("kpi-llm-errors").textContent = fmtInt(obsTotals.errors);
      $("kpi-llm-latency").textContent = fmtInt(obsTotals.avg_latency_ms) + " ms";
      $("kpi-llm-ttft").textContent = fmtInt(obsTotals.avg_time_to_first_token_ms) + " ms";
      $("kpi-integrations").textContent = fmtInt(integrations.filter((item) => item.status === "configured").length);
      renderStackStatus(stack.data || {});
      renderIntegrations(integrations);
      renderPrompts(promptVersions.data || []);
      renderEvaluations(promptEvals.data || []);
    }

    async function loadBehaviorPanel() {
      const since = sinceParam();
      const behavior = await api("/admin/console/behavior" + query({ since, limit: 80 }));
      adminState.behavior = behavior;
      $("kpi-pages").textContent = fmtInt(behavior.summary.totals.page_views);
      $("kpi-actions").textContent = fmtInt(behavior.summary.totals.actions);
      renderCountTable("pages-output", behavior.summary.top_pages, "path", "Page");
      renderCountTable("actions-output", behavior.summary.top_actions, "target", "Action");
      renderEvents(behavior.recent_events || []);
    }

    async function loadActivePanel() {
      if (adminState.activeTab === "users") return loadUsersPanel();
      if (adminState.activeTab === "llm") return loadLlmPanel();
      if (adminState.activeTab === "business") return loadBusinessPanel();
      if (adminState.activeTab === "observability") return loadObservabilityPanel();
      if (adminState.activeTab === "behavior") return loadBehaviorPanel();
    }

    async function refresh() {
      await loadBaseData();
      await loadActivePanel();
      const health = adminState.health || {};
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
      const sessions = await api("/admin/console/users/" + userId + "/sessions");
      const inventory = await api("/admin/console/users/" + userId + "/data-inventory");
      renderSelectedUser(result, sessions, inventory);
      $("activity-output").textContent = JSON.stringify(result, null, 2);
    }

    async function handleUserAction(action, userId) {
      if (!action || !userId) return;
      if (action === "open") {
        await loadUserActivity(userId);
        return;
      }
      if (action === "token") {
        const result = await api("/admin/console/users/" + userId + "/sessions", {
          method: "POST",
          body: JSON.stringify({ label: "admin-console" }),
        });
        $("token-output").textContent = result.token;
        setStatus("action-status", "Token genere pour utilisateur #" + userId + ". Il ne sera plus recuperable ensuite.", "success");
        await refresh();
        return;
      }
      if (action === "suspend") {
        if (!confirm("Suspendre cet utilisateur et revoquer ses sessions ?")) return;
        await api("/admin/console/users/" + userId + "/disable", { method: "POST" });
      } else if (action === "enable") {
        await api("/admin/console/users/" + userId + "/enable", { method: "POST" });
      } else if (action === "revoke") {
        if (!confirm("Revoquer toutes les sessions de cet utilisateur ?")) return;
        await api("/admin/console/users/" + userId + "/revoke-sessions", { method: "POST" });
      } else if (action === "purge") {
        if (!confirm("Supprimer toutes les donnees workspace de cet utilisateur, sans supprimer ses tokens d'acces ?")) return;
        await api("/admin/console/users/" + userId + "/purge-workspace", {
          method: "POST",
          body: JSON.stringify({ confirm: true }),
        });
      }
      setStatus("action-status", "Action utilisateur appliquee.", "success");
      await refresh();
    }

    async function handleModelAction(action, modelName) {
      if (!action || !modelName) return;
      if (action === "test") {
        const result = await api("/admin/llm-models/test", {
          method: "POST",
          body: JSON.stringify({ name: modelName, prompt: "Reponds uniquement: OK" }),
        });
        const data = result.data || {};
        setStatus("action-status", data.ok ? ("Modele teste: " + modelName + " (" + fmtInt(data.latency_ms) + " ms)") : ("Test modele en erreur: " + data.error), data.ok ? "success" : "error");
        return;
      }
      if (action === "delete") {
        if (!confirm("Supprimer le modele Ollama " + modelName + " ?")) return;
        await api("/admin/llm-models/delete", {
          method: "POST",
          body: JSON.stringify({ name: modelName, confirm: true }),
        });
        setStatus("action-status", "Modele supprime: " + modelName, "success");
        await refresh();
      }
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
    document.querySelectorAll("[data-tab]").forEach((button) => {
      button.addEventListener("click", () => {
        showTab(button.getAttribute("data-tab"));
        setStatus("action-status", "Chargement de la section...", "muted");
        loadActivePanel()
          .then(() => setStatus("action-status", "Section a jour.", "success"))
          .catch((error) => setStatus("action-status", error.message, "error"));
      });
    });
    $("pull-model-button").addEventListener("click", async () => {
      const name = $("pull-model-name").value.trim();
      if (!name) {
        setStatus("action-status", "Nom de modele requis.", "error");
        return;
      }
      setStatus("action-status", "Telechargement du modele " + name + "...", "muted");
      try {
        await api("/admin/llm-models/pull", {
          method: "POST",
          body: JSON.stringify({ name }),
        });
        setStatus("action-status", "Modele installe: " + name, "success");
        await refresh();
      } catch (error) {
        setStatus("action-status", error.message, "error");
      }
    });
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
        const userId = $("activity-user-id").value;
        const result = await api("/admin/console/users/" + userId + "/activity" + query({ since: sinceParam() }));
        const sessions = await api("/admin/console/users/" + userId + "/sessions");
        const inventory = await api("/admin/console/users/" + userId + "/data-inventory");
        renderSelectedUser(result, sessions, inventory);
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
