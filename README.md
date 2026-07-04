# AI Job Agent Dashboard

A FastAPI dashboard for the `ai_job_agent` workflow, showing live run stages, metrics, and history.

## Setup

1. Create a Python virtual environment:

```bash
cd /Users/vikky/Desktop/AI/Agents/ai_job_agent_dashboard
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. Copy `.env` values from `../ai_job_agent/.env` and configure the same OpenAI/Slack/Telegram settings.

3. Start the dashboard:

```bash
uvicorn app:app --reload
```

4. Open the dashboard in your browser:

http://127.0.0.1:8000

## Features

- Live workflow stage updates while the agent runs
- Historical run records of job search, evaluation, tailoring, and notifications
- Simple FastAPI backend with a lightweight frontend
- Local JSON persistence for run history
