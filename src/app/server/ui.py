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
    button { cursor: pointer; background: #705cf6; border-color: #705cf6; font-weight: 700; }
    button.secondary { background: transparent; border-color: #334765; }
    button.danger { background: #b42342; border-color: #b42342; }
    code, pre { background: #0b1220; border: 1px solid #253653; border-radius: 8px; }
    pre { overflow: auto; padding: 12px; max-height: 280px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }
    .card { background: #111a2b; border: 1px solid #24334d; border-radius: 8px; padding: 16px; }
    .row { display: flex; gap: 10px; align-items: end; flex-wrap: wrap; }
    .row > label { flex: 1 1 180px; }
    .toolbar { display: flex; gap: 10px; flex-wrap: wrap; margin: 18px 0; }
    .muted { color: #8797b8; }
    .error { color: #ff7d94; }
    .success { color: #82e6ad; }
    table { width: 100%; border-collapse: collapse; margin-top: 10px; }
    th, td { text-align: left; padding: 9px; border-bottom: 1px solid #24334d; }
    th { color: #adc1e6; font-size: 12px; text-transform: uppercase; }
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
      <div class="toolbar">
        <button id="refresh-button" type="button">Rafraichir</button>
        <button id="logout-button" type="button" class="secondary">Fermer la session</button>
      </div>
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
      <section class="card">
        <h2>Token genere</h2>
        <pre id="token-output">Aucun token genere dans cette session.</pre>
      </section>
      <div class="grid">
        <section class="card">
          <h2>Sante console</h2>
          <pre id="health-output">Chargement...</pre>
        </section>
        <section class="card">
          <h2>Utilisateurs</h2>
          <div id="users-output"></div>
        </section>
        <section class="card">
          <h2>Consommation globale</h2>
          <pre id="usage-output">Chargement...</pre>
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
      $("users-output").innerHTML = "<table><thead><tr><th>ID</th><th>Email</th><th>Statut</th><th>Admin</th><th>Tokens</th></tr></thead><tbody>"
        + rows.map((user) => "<tr><td>" + user.user_id + "</td><td>" + user.email + "</td><td>" + user.status
          + "</td><td>" + (user.is_admin ? "oui" : "non") + "</td><td>" + (user.active_sessions ?? "-") + "</td></tr>").join("")
        + "</tbody></table>";
    }

    async function refresh() {
      setStatus("action-status", "Chargement...", "muted");
      const health = await api("/admin/console/health");
      const users = await api("/auth/users");
      const usage = await api("/admin/usage/summary?scope=all");
      $("health-output").textContent = JSON.stringify(health, null, 2);
      renderUsers(users);
      $("usage-output").textContent = JSON.stringify(usage, null, 2);
      setStatus("action-status", "Console a jour.", "success");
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
        const result = await api("/admin/console/users/" + $("activity-user-id").value + "/activity");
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
