"""Necromancer web dashboard."""

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dashboard.generation_service import (
    ToolGenerationError,
    generate_uploaded_tool_specification,
)
from dashboard.analysis_service import (
    AnalysisServiceError,
    analyze_uploaded_program,
)
from dashboard.upload_service import (
    MAX_UPLOAD_SIZE,
    UPLOAD_DIR,
    UploadValidationError,
    list_source_files,
    store_source_file,
)

from server.config import PROGRAM_CONFIGS
from agent.orchestrator import AgentOrchestrator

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


@app.post("/api/uploads", status_code=201)
async def upload_source(file: UploadFile = File(...)):
    """Validate and store an uploaded COBOL source file.

    Uploaded files are stored as source only. They are never compiled
    or executed by this endpoint.
    """

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="A filename is required.",
        )

    chunks = []
    total_size = 0

    try:
        while True:
            chunk = await file.read(64 * 1024)

            if not chunk:
                break

            total_size += len(chunk)

            if total_size > MAX_UPLOAD_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail="File exceeds the 1 MB size limit.",
                )

            chunks.append(chunk)

        content = b"".join(chunks)

        result = store_source_file(
            filename=file.filename,
            content=content,
            upload_dir=UPLOAD_DIR,
        )

        return {
            "message": "Source file uploaded successfully.",
            "upload": result,
            "execution": "not_performed",
        }

    except UploadValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    finally:
        await file.close()

@app.get("/api/uploads")
async def get_uploads():
    """Return metadata for previously uploaded source files."""

    uploads = list_source_files(upload_dir=UPLOAD_DIR)

    return {
        "uploads": uploads,
        "count": len(uploads),
    }


@app.post("/api/analysis/{upload_id}")
async def analyze_upload(upload_id: str):
    """Analyze an uploaded COBOL program without executing it."""

    try:
        return analyze_uploaded_program(
            upload_id=upload_id,
            upload_dir=UPLOAD_DIR,
        )
    except AnalysisServiceError as exc:
        status_code = 404 if str(exc) == "Uploaded source was not found." else 400
        raise HTTPException(
            status_code=status_code,
            detail=str(exc),
        ) from exc


class ToolGenerationRequest(BaseModel):
    """Request fields for MCP tool specification generation."""

    tool_name: str
    description: str


class AgentRequest(BaseModel):
    """Natural-language request submitted to the Necromancer agent."""

    request: str = Field(min_length=1, max_length=2000)


@app.post("/api/agent")
async def run_agent(payload: AgentRequest):
    """Process a natural-language request using trusted MCP tools."""

    result = await AgentOrchestrator().process(payload.request)

    return {
        "success": result.success,
        "message": result.message,
        "tool_name": result.tool_name,
        "tool_result": result.tool_result,
    }


@app.post("/api/generation/{upload_id}")
async def generate_tool(upload_id: str, payload: ToolGenerationRequest):
    """Generate an MCP specification without executing uploaded source."""

    try:
        return generate_uploaded_tool_specification(
            upload_id=upload_id,
            tool_name=payload.tool_name,
            description=payload.description,
            upload_dir=UPLOAD_DIR,
        )
    except ToolGenerationError as exc:
        status_code = (
            404
            if str(exc) == "Uploaded source was not found."
            else 400
        )
        raise HTTPException(
            status_code=status_code,
            detail=str(exc),
        ) from exc



@app.get("/healthz")
async def health_check():
    """Simple health-check endpoint."""

    return {"status": "ok", "service": "necromancer-dashboard"}
