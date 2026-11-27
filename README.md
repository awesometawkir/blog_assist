# Blog Assist (TrendSurfer)

An AI agent that automates the blog content lifecycle: discovering high-demand topics, auditing existing posts for freshness and generating drafts.

## Use cases

- Find content gaps from Reddit and Stack Overflow demand
- Flag stale posts that need updating
- Generate first drafts with Claude

## Features

- Daily monitoring job (`run_daily_monitoring`)
- AI generator with prompt templates (`core/ai/`)
- Celery + celery-beat scheduling
- Admin UI for topics and posts

## Tech stack

Python, Django 5, Celery, Anthropic API

## Getting started

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...
python manage.py migrate
python manage.py runserver
celery -A TrendSurfer worker -B -l info
```

## Usage

```bash
python manage.py run_daily_monitoring   # one discovery/audit pass
See QUICK_START.md and DEPLOYMENT_GUIDE.md for details.
```

## Project structure

- `TrendSurfer/`: settings and Celery app
- `core/`: models, AI generator, management commands

## Status

Personal project.
