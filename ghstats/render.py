"""Красивый вывод статистики в терминал через библиотеку rich."""

from __future__ import annotations

from datetime import datetime, timezone

from rich.console import Console, Group
from rich.panel import Panel
from rich.progress_bar import ProgressBar
from rich.table import Table
from rich.text import Text

from ghstats.stats import RepoStats, UserStats, language_percentages

LANGUAGE_COLORS = {
    "Python": "bright_yellow",
    "JavaScript": "yellow",
    "TypeScript": "blue",
    "Go": "cyan",
    "Rust": "red",
    "C": "white",
    "C++": "magenta",
    "C#": "green",
    "Java": "red",
    "Kotlin": "magenta",
    "Swift": "bright_red",
    "Ruby": "red",
    "PHP": "blue",
    "HTML": "bright_red",
    "CSS": "bright_blue",
    "Shell": "bright_green",
    "Dockerfile": "blue",
    "Vue": "green",
    "Dart": "cyan",
    "Lua": "blue",
    "Haskell": "magenta",
}


def _color_for(language: str) -> str:
    return LANGUAGE_COLORS.get(language, "white")


def _human_date(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d")


def _format_number(value: int) -> str:
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if value >= 1_000:
        return f"{value / 1_000:.1f}k"
    return str(value)


def _languages_table(languages: dict[str, int], title: str = "Языки") -> Table:
    table = Table(title=title, show_header=True, header_style="bold cyan", box=None)
    table.add_column("Язык", style="bold")
    table.add_column("Доля", justify="right")
    table.add_column("Прогресс", ratio=2)

    if not languages:
        table.add_row("—", "—", "—")
        return table

    for name, percent, _ in language_percentages(languages):
        bar = ProgressBar(total=100, completed=percent, width=40)
        color = _color_for(name)
        table.add_row(
            Text(name, style=color),
            Text(f"{percent:5.1f}%", style="dim"),
            bar,
        )
    return table


def render_user(console: Console, stats: UserStats) -> None:
    header_lines: list[str | Text] = []
    header_lines.append(Text(stats.name or stats.login, style="bold magenta"))
    header_lines.append(Text(f"@{stats.login}", style="dim"))
    if stats.bio:
        header_lines.append(Text(stats.bio, style="italic"))

    meta_table = Table.grid(padding=(0, 2))
    meta_table.add_column(style="cyan", no_wrap=True)
    meta_table.add_column()
    if stats.company:
        meta_table.add_row("Компания", stats.company)
    if stats.location:
        meta_table.add_row("Локация", stats.location)
    if stats.blog:
        meta_table.add_row("Сайт", stats.blog)
    meta_table.add_row("Профиль", stats.html_url)
    meta_table.add_row("На GitHub с", _human_date(stats.created_at))

    console.print(
        Panel(
            Group(*header_lines, Text(""), meta_table),
            title="Профиль",
            border_style="magenta",
        )
    )

    metrics = Table.grid(padding=(0, 4))
    for _ in range(5):
        metrics.add_column(justify="center")

    metrics.add_row(
        Text("Подписчики", style="dim"),
        Text("Подписки", style="dim"),
        Text("Репозитории", style="dim"),
        Text("Звёзды", style="dim"),
        Text("Форки", style="dim"),
    )
    metrics.add_row(
        Text(_format_number(stats.followers), style="bold green"),
        Text(_format_number(stats.following), style="bold green"),
        Text(_format_number(stats.public_repos), style="bold green"),
        Text(_format_number(stats.total_stars), style="bold yellow"),
        Text(_format_number(stats.total_forks), style="bold cyan"),
    )

    console.print(Panel(metrics, title="Сводка", border_style="green"))

    if stats.languages:
        languages_bytes = {name: count for name, count in stats.languages.items()}
        console.print(
            Panel(
                _languages_table(languages_bytes, title="Языки в репозиториях (по числу проектов)"),
                border_style="cyan",
            )
        )

    if stats.top_repos:
        repos_table = Table(
            title="Топ репозиториев",
            show_header=True,
            header_style="bold yellow",
        )
        repos_table.add_column("Репо", style="bold")
        repos_table.add_column("Звёзды", justify="right")
        repos_table.add_column("Форки", justify="right")
        repos_table.add_column("Язык")
        repos_table.add_column("Описание", overflow="fold")

        for repo in stats.top_repos:
            language = repo.get("language") or "—"
            repos_table.add_row(
                repo["name"],
                _format_number(repo["stars"]),
                _format_number(repo["forks"]),
                Text(language, style=_color_for(language)),
                repo.get("description") or "",
            )

        console.print(repos_table)


def render_repo(console: Console, stats: RepoStats) -> None:
    header_lines: list[str | Text] = []
    header_lines.append(Text(stats.full_name, style="bold magenta"))
    if stats.description:
        header_lines.append(Text(stats.description, style="italic"))
    if stats.topics:
        header_lines.append(Text("Темы: " + ", ".join(stats.topics), style="dim"))

    meta_table = Table.grid(padding=(0, 2))
    meta_table.add_column(style="cyan", no_wrap=True)
    meta_table.add_column()
    meta_table.add_row("URL", stats.html_url)
    meta_table.add_row("Ветка по умолчанию", stats.default_branch)
    meta_table.add_row("Лицензия", stats.license_name or "—")
    meta_table.add_row("Создан", _human_date(stats.created_at))
    meta_table.add_row("Последний push", _human_date(stats.pushed_at))
    meta_table.add_row("Размер", f"{stats.size_kb} KB")

    console.print(
        Panel(
            Group(*header_lines, Text(""), meta_table),
            title="Репозиторий",
            border_style="magenta",
        )
    )

    metrics = Table.grid(padding=(0, 4))
    for _ in range(4):
        metrics.add_column(justify="center")
    metrics.add_row(
        Text("Звёзды", style="dim"),
        Text("Форки", style="dim"),
        Text("Watchers", style="dim"),
        Text("Open issues", style="dim"),
    )
    metrics.add_row(
        Text(_format_number(stats.stars), style="bold yellow"),
        Text(_format_number(stats.forks), style="bold cyan"),
        Text(_format_number(stats.watchers), style="bold green"),
        Text(_format_number(stats.open_issues), style="bold red"),
    )
    console.print(Panel(metrics, title="Сводка", border_style="green"))

    if stats.languages:
        console.print(
            Panel(
                _languages_table(stats.languages, title="Языки (по байтам кода)"),
                border_style="cyan",
            )
        )

    if stats.contributors:
        contrib = Table(
            title="Топ контрибьюторов",
            show_header=True,
            header_style="bold yellow",
        )
        contrib.add_column("#", justify="right", style="dim")
        contrib.add_column("Логин", style="bold")
        contrib.add_column("Коммиты", justify="right")
        contrib.add_column("Профиль")
        for index, person in enumerate(stats.contributors, start=1):
            contrib.add_row(
                str(index),
                person["login"],
                _format_number(person["contributions"]),
                person["html_url"],
            )
        console.print(contrib)
