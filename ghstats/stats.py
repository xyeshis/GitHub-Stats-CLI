"""Агрегация и подсчёт статистики поверх сырых данных GitHub API."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from ghstats.api import GitHubClient


@dataclass
class UserStats:
    login: str
    name: str | None
    bio: str | None
    company: str | None
    location: str | None
    blog: str | None
    followers: int
    following: int
    public_repos: int
    created_at: datetime
    avatar_url: str
    html_url: str

    total_stars: int = 0
    total_forks: int = 0
    total_watchers: int = 0
    languages: dict[str, int] = field(default_factory=dict)
    top_repos: list[dict] = field(default_factory=list)


@dataclass
class RepoStats:
    full_name: str
    description: str | None
    html_url: str
    stars: int
    forks: int
    watchers: int
    open_issues: int
    default_branch: str
    license_name: str | None
    created_at: datetime
    updated_at: datetime
    pushed_at: datetime
    size_kb: int
    languages: dict[str, int]
    contributors: list[dict]
    topics: list[str] = field(default_factory=list)


def _parse_dt(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def collect_user_stats(client: GitHubClient, username: str, top_n: int = 5) -> UserStats:
    user = client.user(username)
    repos = client.user_repos(username)

    non_forks = [r for r in repos if not r.get("fork")]

    total_stars = sum(r.get("stargazers_count", 0) for r in non_forks)
    total_forks = sum(r.get("forks_count", 0) for r in non_forks)
    total_watchers = sum(r.get("watchers_count", 0) for r in non_forks)

    languages: dict[str, int] = {}
    for repo in non_forks:
        lang = repo.get("language")
        if lang:
            languages[lang] = languages.get(lang, 0) + 1

    top_repos = sorted(
        non_forks,
        key=lambda r: r.get("stargazers_count", 0),
        reverse=True,
    )[:top_n]

    return UserStats(
        login=user["login"],
        name=user.get("name"),
        bio=user.get("bio"),
        company=user.get("company"),
        location=user.get("location"),
        blog=user.get("blog") or None,
        followers=user.get("followers", 0),
        following=user.get("following", 0),
        public_repos=user.get("public_repos", 0),
        created_at=_parse_dt(user.get("created_at")),
        avatar_url=user.get("avatar_url", ""),
        html_url=user.get("html_url", ""),
        total_stars=total_stars,
        total_forks=total_forks,
        total_watchers=total_watchers,
        languages=dict(sorted(languages.items(), key=lambda kv: kv[1], reverse=True)),
        top_repos=[
            {
                "name": r["name"],
                "full_name": r["full_name"],
                "html_url": r["html_url"],
                "description": r.get("description"),
                "stars": r.get("stargazers_count", 0),
                "forks": r.get("forks_count", 0),
                "language": r.get("language"),
            }
            for r in top_repos
        ],
    )


def collect_repo_stats(
    client: GitHubClient,
    owner: str,
    name: str,
    contributors_limit: int = 10,
) -> RepoStats:
    repo = client.repo(owner, name)
    languages = client.repo_languages(owner, name)
    contributors = client.repo_contributors(owner, name, limit=contributors_limit)

    license_info = repo.get("license") or {}

    return RepoStats(
        full_name=repo["full_name"],
        description=repo.get("description"),
        html_url=repo.get("html_url", ""),
        stars=repo.get("stargazers_count", 0),
        forks=repo.get("forks_count", 0),
        watchers=repo.get("subscribers_count", repo.get("watchers_count", 0)),
        open_issues=repo.get("open_issues_count", 0),
        default_branch=repo.get("default_branch", "main"),
        license_name=license_info.get("name"),
        created_at=_parse_dt(repo.get("created_at")),
        updated_at=_parse_dt(repo.get("updated_at")),
        pushed_at=_parse_dt(repo.get("pushed_at")),
        size_kb=repo.get("size", 0),
        languages=dict(sorted(languages.items(), key=lambda kv: kv[1], reverse=True)),
        contributors=[
            {
                "login": c.get("login"),
                "contributions": c.get("contributions", 0),
                "html_url": c.get("html_url", ""),
                "avatar_url": c.get("avatar_url", ""),
            }
            for c in contributors
            if c.get("login")
        ],
        topics=list(repo.get("topics", []) or []),
    )


def language_percentages(languages: dict[str, int]) -> list[tuple[str, float, int]]:
    """Превращает словарь {язык: байты} в [(язык, процент, байты), ...]."""
    total = sum(languages.values()) or 1
    result = [(name, value * 100 / total, value) for name, value in languages.items()]
    result.sort(key=lambda x: x[1], reverse=True)
    return result
