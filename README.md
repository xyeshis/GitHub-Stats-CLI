# ghstats

Маленькая, но полезная CLI-тулка на Python, которая показывает красивую статистику по пользователям и репозиториям GitHub прямо в терминале и умеет экспортировать отчёт в Markdown — удобно вставлять в README профиля.

## Возможности

- Сводка по профилю пользователя: подписчики, репозитории, суммарные звёзды и форки.
- Топ репозиториев пользователя с описанием и языком.
- Детальная статистика по конкретному репозиторию: звёзды, форки, watchers, лицензия, темы.
- Разбивка по языкам с прогресс-барами (по числу проектов для пользователя и по байтам кода для репо).
- Топ контрибьюторов репозитория.
- Экспорт отчёта в Markdown (`--export-md report.md`).
- Поддержка персонального токена (опционально) — повышает лимит GitHub API с 60 до 5000 запросов в час.
- Понятные сообщения об ошибках, обработка rate limit, автоматическая пагинация.

## Установка

Требуется Python 3.10+.

```bash
git clone https://github.com/<your-username>/ghstats.git
cd ghstats
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

## Использование

Все команды запускаются как модуль:

```bash
python -m ghstats <command> [options]
```

### Статистика по пользователю

```bash
python -m ghstats user torvalds
python -m ghstats user torvalds --top 10
python -m ghstats user torvalds --export-md reports/torvalds.md
```

### Статистика по репозиторию

```bash
python -m ghstats repo torvalds/linux
python -m ghstats repo torvalds/linux --contributors 20
python -m ghstats repo torvalds/linux --export-md reports/linux.md
```

### Текущий лимит GitHub API

```bash
python -m ghstats limit
```

## Токен GitHub (опционально, но рекомендуется)

Без токена GitHub разрешает только **60 запросов в час** на IP — этого хватит на пару прогонов. С токеном — 5000 в час.

1. Создай токен с правами `public_repo` (или вообще без скоупов, если нужен только доступ к публичным данным): <https://github.com/settings/tokens>.
2. Передай токен одним из способов:

```bash
# через переменную окружения (рекомендуется)
export GITHUB_TOKEN=ghp_xxx          # Linux / macOS
$env:GITHUB_TOKEN="ghp_xxx"          # Windows PowerShell

# или через флаг
python -m ghstats user torvalds --token ghp_xxx
```

## Структура проекта

```
ghstats/
├── __init__.py
├── __main__.py     # точка входа (python -m ghstats)
├── api.py          # обёртка над GitHub REST API
├── cli.py          # разбор аргументов
├── export.py       # экспорт отчётов в Markdown
├── render.py       # красивый вывод в терминал (rich)
└── stats.py        # агрегация статистики
```

## Лицензия

MIT.
