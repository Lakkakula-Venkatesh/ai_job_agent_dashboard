import os
import json
from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

from ai_job_agent_wrapper import run_agent_with_dashboard, get_dashboard_state, get_history

load_dotenv(dotenv_path=".env")

app = FastAPI(title="AI Job Agent Dashboard")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    state = get_dashboard_state()
    history = get_history()
    return templates.TemplateResponse("index.html", {"request": request, "state": state, "history": history})


@app.post("/run")
def run_agent(background_tasks: BackgroundTasks):
    background_tasks.add_task(run_agent_with_dashboard)
    return RedirectResponse(url="/", status_code=303)


@app.post("/clear_history")
def clear_history():
    state = get_dashboard_state()
    state["history"] = []
    state["last_run"] = None
    state["metrics"] = {}
    state["stage_history"] = []
    save_dashboard_state(state)
    return RedirectResponse(url="/", status_code=303)


@app.get("/api/state")
def api_state():
    return get_dashboard_state()


@app.get("/api/history")
def api_history():
    return get_history()


def save_dashboard_state(state):
    with open("dashboard_state.json", "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, default=str)


def ensure_dashboard_state():
    if not os.path.exists("dashboard_state.json"):
        state = {
            "last_run": None,
            "current_stage": "idle",
            "metrics": {},
            "history": [],
            "messages": [],
            "stage_history": [],
        }
        save_dashboard_state(state)


@app.on_event("startup")
def startup_event():
    ensure_dashboard_state()
