"""Экспорт статистики в Markdown — удобно вставлять в README профиля."""

from __future__ import annotations

from datetime import datetime, timezone

from ghstats.stats import RepoStats, UserStats, language_percentages


def _human_date(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d")


def _languages_block(languages: dict[str, int]) -> str:
    if not languages:
        return "_Нет данных._"
    lines = ["| Язык | Доля |", "| --- | ---: |"]
    for name, percent, _ in language_percentages(languages):
        bar_length = int(percent / 5)
        bar = "█" * bar_length + "░" * (20 - bar_length)
        lines.append(f"| {name} | `{bar}` {percent:5.1f}% |")
    return "\n".join(lines)


def user_to_markdown(stats: UserStats) -> str:
    parts: list[str] = []
    parts.append(f"# {stats.name or stats.login} ([@{stats.login}]({stats.html_url}))\n")

    if stats.bio:
        parts.append(f"> {stats.bio}\n")

    meta_rows: list[str] = []
    if stats.company:
        meta_rows.append(f"- **Компания:** {stats.company}")
    if stats.location:
        meta_rows.append(f"- **Локация:** {stats.location}")
    if stats.blog:
        meta_rows.append(f"- **Сайт:** {stats.blog}")
    meta_rows.append(f"- **На GitHub с:** {_human_date(stats.created_at)}")
    parts.append("\n".join(meta_rows) + "\n")

    parts.append("## Сводка\n")
    parts.append(
        "| Метрика | Значение |\n| --- | ---: |\n"
        f"| Подписчики | {stats.followers} |\n"
        f"| Подписки | {stats.following} |\n"
        f"| Публичных репозиториев | {stats.public_repos} |\n"
        f"| Звёзд (всего) | {stats.total_stars} |\n"
        f"| Форков (всего) | {stats.total_forks} |\n"
    )

    parts.append("## Языки\n")
    parts.append(_languages_block({name: count for name, count in stats.languages.items()}))
    parts.append("")

    if stats.top_repos:
        parts.append("## Топ репозиториев\n")
        parts.append("| Репо | Звёзды | Форки | Язык | Описание |")
        parts.append("| --- | ---: | ---: | --- | --- |")
        for repo in stats.top_repos:
            description = (repo.get("description") or "").replace("|", "\\|")
            parts.append(
                f"| [{repo['name']}]({repo['html_url']}) "
                f"| {repo['stars']} | {repo['forks']} "
                f"| {repo.get('language') or '—'} | {description} |"
            )
        parts.append("")

    parts.append(f"\n_Сгенерировано: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}_")
    return "\n".join(parts)


def repo_to_markdown(stats: RepoStats) -> str:
    parts: list[str] = []
    parts.append(f"# [{stats.full_name}]({stats.html_url})\n")

    if stats.description:
        parts.append(f"> {stats.description}\n")

    if stats.topics:
        parts.append(" ".join(f"`{topic}`" for topic in stats.topics) + "\n")

    parts.append("## Сводка\n")
    parts.append(
        "| Метрика | Значение |\n| --- | ---: |\n"
        f"| Звёзды | {stats.stars} |\n"
        f"| Форки | {stats.forks} |\n"
        f"| Watchers | {stats.watchers} |\n"
        f"| Open issues | {stats.open_issues} |\n"
        f"| Лицензия | {stats.license_name or '—'} |\n"
        f"| Ветка по умолчанию | `{stats.default_branch}` |\n"
        f"| Создан | {_human_date(stats.created_at)} |\n"
        f"| Последний push | {_human_date(stats.pushed_at)} |\n"
        f"| Размер | {stats.size_kb} KB |\n"
    )

    parts.append("## Языки\n")
    parts.append(_languages_block(stats.languages))
    parts.append("")

    if stats.contributors:
        parts.append("## Топ контрибьюторов\n")
        parts.append("| # | Логин | Коммиты |")
        parts.append("| ---: | --- | ---: |")
        for index, person in enumerate(stats.contributors, start=1):
            parts.append(
                f"| {index} | [{person['login']}]({person['html_url']}) "
                f"| {person['contributions']} |"
            )
        parts.append("")

    parts.append(f"\n_Сгенерировано: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}_")
    return "\n".join(parts)
