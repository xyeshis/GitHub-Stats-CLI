"""Тонкая обёртка над GitHub REST API.

Поддерживает:
- опциональный персональный токен (увеличивает лимит с 60 до 5000 запросов/час);
- автоматическую пагинацию через заголовок ``Link``;
- понятные исключения с информацией о лимите.
"""

from __future__ import annotations

import os
import time
from typing import Any, Iterator

import requests

GITHUB_API = "https://api.github.com"
DEFAULT_TIMEOUT = 15


class GitHubAPIError(RuntimeError):
    """Базовая ошибка обращения к GitHub API."""


class RateLimitError(GitHubAPIError):
    """Лимит запросов исчерпан. ``reset_at`` — UNIX-время сброса."""

    def __init__(self, message: str, reset_at: int | None = None) -> None:
        super().__init__(message)
        self.reset_at = reset_at


class GitHubClient:
    def __init__(self, token: str | None = None, session: requests.Session | None = None) -> None:
        self.token = token or os.environ.get("GITHUB_TOKEN")
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "ghstats-cli",
            }
        )
        if self.token:
            self.session.headers["Authorization"] = f"Bearer {self.token}"

    def _request(self, path: str, params: dict[str, Any] | None = None) -> requests.Response:
        url = path if path.startswith("http") else f"{GITHUB_API}{path}"
        response = self.session.get(url, params=params, timeout=DEFAULT_TIMEOUT)

        if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
            reset = int(response.headers.get("X-RateLimit-Reset", "0"))
            wait_seconds = max(0, reset - int(time.time()))
            raise RateLimitError(
                f"Превышен лимит GitHub API. Сброс через ~{wait_seconds} сек. "
                f"Передай токен через --token или переменную GITHUB_TOKEN.",
                reset_at=reset,
            )

        if response.status_code == 404:
            raise GitHubAPIError(f"Не найдено: {url}")

        if not response.ok:
            raise GitHubAPIError(
                f"GitHub API вернул {response.status_code}: {response.text[:200]}"
            )

        return response

    def get_json(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return self._request(path, params).json()

    def paginate(self, path: str, params: dict[str, Any] | None = None) -> Iterator[dict]:
        """Итерируется по всем страницам ответа GitHub API."""
        params = {"per_page": 100, **(params or {})}
        url: str | None = path
        first = True
        while url:
            response = self._request(url, params if first else None)
            data = response.json()
            if isinstance(data, list):
                yield from data
            else:
                yield data
                return
            url = response.links.get("next", {}).get("url")
            first = False

    def user(self, username: str) -> dict:
        return self.get_json(f"/users/{username}")

    def user_repos(self, username: str) -> list[dict]:
        return list(
            self.paginate(
                f"/users/{username}/repos",
                params={"type": "owner", "sort": "updated"},
            )
        )

    def repo(self, owner: str, name: str) -> dict:
        return self.get_json(f"/repos/{owner}/{name}")

    def repo_languages(self, owner: str, name: str) -> dict[str, int]:
        return self.get_json(f"/repos/{owner}/{name}/languages")

    def repo_contributors(self, owner: str, name: str, limit: int = 10) -> list[dict]:
        contributors: list[dict] = []
        for item in self.paginate(
            f"/repos/{owner}/{name}/contributors",
            params={"per_page": min(limit, 100)},
        ):
            contributors.append(item)
            if len(contributors) >= limit:
                break
        return contributors

    def rate_limit(self) -> dict:
        return self.get_json("/rate_limit")
