"""Minimal GitHub API client for skill extraction.

Uses only the Python standard library so the extractor stays dependency-free.
"""
from __future__ import annotations

import base64
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from app.github_skills.config import DEFAULT_MAX_REPOS


class GitHubHTTPError(RuntimeError):
    def __init__(
        self,
        status_code: int,
        url: str,
        body: str = "",
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(f"GitHub HTTP {status_code} on {url}: {body[:200]}")
        self.status_code = status_code
        self.url = url
        self.body = body
        self.headers = headers or {}


class GitHubHTTP:
    api = "https://api.github.com"

    def __init__(self, username: str, token: str = "", *, timeout: float = 30.0) -> None:
        self.username = username
        self.token = token
        self.timeout = timeout

    def _request(self, path_or_url: str) -> Any:
        url = (
            path_or_url
            if path_or_url.startswith("http://") or path_or_url.startswith("https://")
            else f"{self.api}{path_or_url}"
        )
        request = urllib.request.Request(url)
        request.add_header("Accept", "application/vnd.github+json")
        request.add_header("X-GitHub-Api-Version", "2022-11-28")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")

        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                self._respect_rate_limit(dict(response.headers))
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            headers = dict(exc.headers)
            self._respect_rate_limit(headers)
            body = exc.read().decode("utf-8", errors="replace")
            raise GitHubHTTPError(exc.code, url, body, headers) from exc

        if not body:
            return None
        return json.loads(body)

    def _respect_rate_limit(self, headers: dict[str, str]) -> None:
        remaining = headers.get("X-RateLimit-Remaining")
        reset_at = headers.get("X-RateLimit-Reset")
        if remaining != "0" or not reset_at:
            return
        try:
            delay = max(0.0, float(reset_at) - time.time())
        except ValueError:
            return
        if delay > 0:
            time.sleep(min(delay, 60.0))

    def get_repos(
        self,
        *,
        max_repos: int = DEFAULT_MAX_REPOS,
        include_private: bool = True,
    ) -> list[dict[str, Any]]:
        repos: list[dict[str, Any]] = []
        endpoint = "/user/repos" if include_private and self.token else f"/users/{self.username}/repos"
        page = 1
        per_page = min(100, max(1, max_repos))

        while len(repos) < max_repos:
            query = urllib.parse.urlencode(
                {"type": "all", "sort": "pushed", "per_page": per_page, "page": page}
            )
            try:
                batch = self._request(f"{endpoint}?{query}")
            except GitHubHTTPError as exc:
                if endpoint == "/user/repos" and exc.status_code in {401, 403}:
                    endpoint = f"/users/{self.username}/repos"
                    page = 1
                    repos = []
                    continue
                raise

            if not isinstance(batch, list) or not batch:
                break
            repos.extend(batch)
            if len(batch) < per_page:
                break
            page += 1

        return repos[:max_repos]

    def get_repo_languages(self, owner: str, repo: str) -> dict[str, int]:
        data = self._request(f"/repos/{owner}/{repo}/languages")
        if not isinstance(data, dict):
            return {}
        return {str(key): int(value) for key, value in data.items()}

    def get_repo_tree(self, owner: str, repo: str, ref: str = "HEAD") -> list[str]:
        quoted_ref = urllib.parse.quote(ref, safe="")
        data = self._request(f"/repos/{owner}/{repo}/git/trees/{quoted_ref}?recursive=1")
        if isinstance(data, dict):
            return [
                item["path"]
                for item in data.get("tree", [])
                if isinstance(item, dict) and item.get("type") != "tree" and item.get("path")
            ]
        return []

    def get_file(
        self,
        owner: str,
        repo: str,
        path: str,
        ref: str = "HEAD",
    ) -> str | None:
        quoted_path = urllib.parse.quote(path, safe="/")
        quoted_ref = urllib.parse.quote(ref, safe="")
        try:
            data = self._request(f"/repos/{owner}/{repo}/contents/{quoted_path}?ref={quoted_ref}")
        except GitHubHTTPError as exc:
            if exc.status_code == 404:
                return None
            raise

        if not isinstance(data, dict):
            return None
        content = data.get("content")
        if not isinstance(content, str):
            return None
        if data.get("encoding") == "base64":
            try:
                return base64.b64decode(content).decode("utf-8", errors="replace")
            except ValueError:
                return None
        return content

    def get_repo_readme(self, owner: str, repo: str, ref: str = "HEAD") -> str | None:
        for path in ("README.md", "README.rst", "README.txt", "readme.md"):
            content = self.get_file(owner, repo, path, ref)
            if content:
                return content
        return None
