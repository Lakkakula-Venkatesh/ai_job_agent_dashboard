import os
import sys
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv(dotenv_path=".env")

# Allow the wrapper to import the agent modules as top-level modules by adding the agent directory to sys.path.
BASE_DIR = os.path.dirname(__file__)
AGENT_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "ai_job_agent"))
if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)

import main as agent_main

DASHBOARD_STATE_FILE = "dashboard_state.json"


def _load_state():
    if os.path.exists(DASHBOARD_STATE_FILE):
        try:
            with open(DASHBOARD_STATE_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    return json.loads(content)
        except Exception:
            pass
    return {
        "last_run": None,
        "current_stage": "idle",
        "metrics": {},
        "history": [],
        "messages": [],
        "stage_history": [],
    }


def _save_state(state):
    with open(DASHBOARD_STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, default=str)


def _set_stage(stage):
    state = _load_state()
    now = datetime.utcnow()
    now_iso = now.isoformat() + "Z"

    if "stage_history" not in state:
        state["stage_history"] = []

    if state["stage_history"] and state["stage_history"][-1].get("end_at") is None:
        previous = state["stage_history"][-1]
        previous["end_at"] = now_iso
        try:
            prev_start = datetime.fromisoformat(previous["start_at"].replace("Z", "+00:00"))
            previous["duration_seconds"] = (now - prev_start).total_seconds()
        except Exception:
            previous["duration_seconds"] = None

    state["stage_history"].append({
        "stage": stage,
        "start_at": now_iso,
        "end_at": None,
        "duration_seconds": None,
    })
    state["current_stage"] = stage
    _save_state(state)


def get_dashboard_state():
    return _load_state()


def get_history():
    return _load_state().get("history", [])


def _add_message(message):
    state = _load_state()
    timestamp = datetime.utcnow().isoformat() + "Z"
    state.setdefault("messages", []).append(f"[{timestamp}] {message}")
    _save_state(state)


def _update_state(stage=None, metrics=None, last_run=None):
    state = _load_state()
    if stage is not None:
        state["current_stage"] = stage
    if metrics is not None:
        state["metrics"].update(metrics)
    if last_run is not None:
        state["last_run"] = last_run
    _save_state(state)


def _record_history(record):
    state = _load_state()
    state.setdefault("history", []).append(record)
    _save_state(state)


def run_agent_with_dashboard():
    state = _load_state()
    state["stage_history"] = []
    _save_state(state)
    _set_stage("starting")
    _update_state(last_run=datetime.utcnow().isoformat() + "Z")
    _add_message("Dashboard triggered agent run.")

    record = {
        "started_at": datetime.utcnow().isoformat() + "Z",
        "searches": 0,
        "jobs_found": 0,
        "evaluated": 0,
        "high_fit": 0,
        "notifications": 0,
        "errors": [],
        "details": [],
    }

    try:
        original_run_agent = agent_main.run_agent

        def patched_print(*args, **kwargs):
            text = " ".join(str(a) for a in args)
            if "Searching for" in text:
                record["searches"] += 1
                _set_stage("searching")
            if "Found" in text and "potential job listings" in text:
                parts = text.split("Found ")[-1].split(" potential job listings")[0]
                try:
                    count = int(parts)
                    record["jobs_found"] += count
                except Exception:
                    pass
            if "Fit Score" in text:
                record["evaluated"] += 1
                _set_stage("evaluating")
            if "High match detected" in text:
                record["high_fit"] += 1
                _set_stage("tailoring")
            if "Slack notification" in text or "Telegram broadcast" in text:
                record["notifications"] += 1
                _set_stage("notifying")
            if "ERROR" in text or "⚠️" in text:
                record["errors"].append(text)
                _add_message(text)
            _add_message(text)
            return original_print(*args, **kwargs)

        import builtins
        original_print = builtins.print
        builtins.print = patched_print

        try:
            agent_main.run_agent()
        finally:
            builtins.print = original_print

        record["completed_at"] = datetime.utcnow().isoformat() + "Z"
        _record_history(record)
        _set_stage("idle")
        _update_state(metrics=record, last_run=record["completed_at"])
        _add_message("Agent run completed successfully.")
    except Exception as exc:
        _add_message(f"Run failed: {exc}")
        record["errors"].append(str(exc))
        record["completed_at"] = datetime.utcnow().isoformat() + "Z"
        _record_history(record)
        _update_state(stage="error", metrics=record, last_run=record.get("completed_at"))


if __name__ == "__main__":
    run_agent_with_dashboard()
