"""Точка входа: разбор аргументов командной строки."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console

from ghstats import __version__
from ghstats.api import GitHubAPIError, GitHubClient, RateLimitError
from ghstats.export import repo_to_markdown, user_to_markdown
from ghstats.render import render_repo, render_user
from ghstats.stats import collect_repo_stats, collect_user_stats


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ghstats",
        description="Красивая статистика по пользователям и репозиториям GitHub.",
    )
    parser.add_argument("--version", action="version", version=f"ghstats {__version__}")
    parser.add_argument(
        "--token",
        help="Personal access token GitHub. По умолчанию берётся из переменной GITHUB_TOKEN.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    user_p = subparsers.add_parser("user", help="Статистика по пользователю.")
    user_p.add_argument("username", help="Логин пользователя на GitHub.")
    user_p.add_argument(
        "--top",
        type=int,
        default=5,
        help="Сколько топ-репозиториев показывать (по умолчанию 5).",
    )
    user_p.add_argument(
        "--export-md",
        type=Path,
        metavar="FILE",
        help="Сохранить отчёт в Markdown по указанному пути.",
    )

    repo_p = subparsers.add_parser("repo", help="Статистика по репозиторию.")
    repo_p.add_argument("repository", help="Репозиторий в формате owner/name.")
    repo_p.add_argument(
        "--contributors",
        type=int,
        default=10,
        help="Сколько контрибьюторов показывать (по умолчанию 10).",
    )
    repo_p.add_argument(
        "--export-md",
        type=Path,
        metavar="FILE",
        help="Сохранить отчёт в Markdown по указанному пути.",
    )

    subparsers.add_parser("limit", help="Показать текущий лимит обращений к GitHub API.")

    return parser


def _run_user(args: argparse.Namespace, client: GitHubClient, console: Console) -> int:
    stats = collect_user_stats(client, args.username, top_n=args.top)
    render_user(console, stats)

    if args.export_md:
        args.export_md.parent.mkdir(parents=True, exist_ok=True)
        args.export_md.write_text(user_to_markdown(stats), encoding="utf-8")
        console.print(f"\n[green]Markdown-отчёт сохранён:[/] {args.export_md}")
    return 0


def _run_repo(args: argparse.Namespace, client: GitHubClient, console: Console) -> int:
    if "/" not in args.repository:
        console.print("[red]Репозиторий нужно указывать в формате owner/name.[/]")
        return 2
    owner, name = args.repository.split("/", maxsplit=1)
    stats = collect_repo_stats(client, owner, name, contributors_limit=args.contributors)
    render_repo(console, stats)

    if args.export_md:
        args.export_md.parent.mkdir(parents=True, exist_ok=True)
        args.export_md.write_text(repo_to_markdown(stats), encoding="utf-8")
        console.print(f"\n[green]Markdown-отчёт сохранён:[/] {args.export_md}")
    return 0


def _run_limit(client: GitHubClient, console: Console) -> int:
    data = client.rate_limit().get("resources", {}).get("core", {})
    console.print(
        f"Лимит API: [bold]{data.get('remaining', '?')}[/] / "
        f"[bold]{data.get('limit', '?')}[/] запросов осталось.\n"
        f"Сброс: {data.get('reset', '?')} (UNIX time)."
    )
    if not client.token:
        console.print("[yellow]Совет: задай GITHUB_TOKEN, чтобы поднять лимит до 5000/час.[/]")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    console = Console()
    client = GitHubClient(token=args.token)

    try:
        if args.command == "user":
            return _run_user(args, client, console)
        if args.command == "repo":
            return _run_repo(args, client, console)
        if args.command == "limit":
            return _run_limit(client, console)
    except RateLimitError as error:
        console.print(f"[red]Rate limit:[/] {error}")
        return 3
    except GitHubAPIError as error:
        console.print(f"[red]Ошибка GitHub API:[/] {error}")
        return 1
    except KeyboardInterrupt:
        console.print("\n[yellow]Прервано пользователем.[/]")
        return 130

    parser.error("Неизвестная команда")
    return 2


if __name__ == "__main__":
    sys.exit(main())
