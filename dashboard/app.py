"""Necromancer web dashboard."""

import json
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from server.config import PROGRAM_CONFIGS

PROJECT_ROOT = Path(__file__).resolve().parents[1]

app = FastAPI(
    title="Necromancer Dashboard",
    description="Dashboard for the Necromancer COBOL-to-MCP bridge.",
    version="0.1.0",
)

app.mount(
    "/static",
    StaticFiles(directory=PROJECT_ROOT / "dashboard" / "static"),
    name="static",
)

templates = Jinja2Templates(
    directory=PROJECT_ROOT / "dashboard" / "templates"
)


def get_dashboard_data() -> dict:
    """Read the current configured programs and their readiness."""

    programs = []

    for config in PROGRAM_CONFIGS:
        interface_path = Path(config["interface_path"])
        executable_path = Path(config["executable_path"])

        interface_exists = interface_path.is_file()
        executable_exists = executable_path.is_file()

        programs.append({
            "name": config["tool_name"],
            "description": config["description"],
            "interface_ready": interface_exists,
            "executable_ready": executable_exists,
            "ready": interface_exists and executable_exists,
        })

    ready_count = sum(program["ready"] for program in programs)

    return {
        "programs": programs,
        "program_count": len(programs),
        "ready_count": ready_count,
        "tool_count": len(programs),
        "project_status": (
            "Ready" if ready_count == len(programs) and programs
            else "Needs attention"
        ),
    }


@app.get("/")
async def dashboard_home(request: Request):
    """Render the dashboard homepage."""

    data = get_dashboard_data()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context=data,
    )


@app.get("/api/status")
async def dashboard_status():
    """Return dashboard status as JSON."""

    return get_dashboard_data()


@app.get("/healthz")
async def health_check():
    """Simple health-check endpoint."""

    return {"status": "ok", "service": "necromancer-dashboard"}
