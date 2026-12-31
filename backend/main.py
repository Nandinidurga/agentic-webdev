"""
Agentic Full-Stack Web Development Studio - Core FastAPI Backend

Coordinates the multi-agent cognitive loop powered by LangGraph:
- Orchestrator: System architecture, API spec planning & pre-build Demo Picture rendering
- Knowledge Dual RAG: Context retrieval for backend and frontend libraries
- Coder: Modular generation of Node.js/Express and React + Tailwind code
- Reviewer: Deterministic AST & static validator suite with structured errors
"""

import asyncio
import base64
import io
import logging
import os
import threading
import time
import uuid
from typing import Any, Optional

from dotenv import find_dotenv, load_dotenv
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

load_dotenv(find_dotenv())

if "HF_TOKEN" in os.environ and "HUGGINGFACEHUB_API_TOKEN" not in os.environ:
    os.environ["HUGGINGFACEHUB_API_TOKEN"] = os.environ["HF_TOKEN"]

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("agentic-studio")

START_TIME = time.time()
MAX_PROMPT_LENGTH = int(os.getenv("MAX_PROMPT_LENGTH", "8000"))
GENERATION_TIMEOUT_SECONDS = int(os.getenv("GENERATION_TIMEOUT", "180"))

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Agentic Full-Stack Studio Backend",
    version="2.2.0",
    description="Multi-Agent Full-Stack Software Engineering Engine",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

raw_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001",
)
allowed_origins = [orig.strip() for orig in raw_origins.split(",") if orig.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|100\.\d+\.\d+\.\d+)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

_graph = None


def get_graph():
    global _graph
    if _graph is None:
        try:
            from graph import create_graph

            _graph = create_graph()
        except Exception as e:
            logger.error(f"Failed to initialize multi-agent LangGraph workflow: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Graph initialization failed: {e}",
            )
    return _graph


class AttachmentItem(BaseModel):
    name: str
    mime_type: Optional[str] = "text/plain"
    content: str
    is_base64: bool = False


class PromptRequest(BaseModel):
    prompt: str = Field(..., description="Application specification prompt", min_length=1)
    ui_theme: Optional[str] = "dark"
    attachments: Optional[list[AttachmentItem]] = None
    existing_files: Optional[dict[str, str]] = None
    approved_plan: Optional[str] = None
    approved_api_spec: Optional[list[dict[str, Any]]] = None
    approved_demo_spec: Optional[dict[str, Any]] = None
    approved_sdlc_report: Optional[dict[str, Any]] = None
    sdlc_approved: Optional[bool] = None

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("Prompt cannot be empty or whitespace only.")
        if len(clean) > MAX_PROMPT_LENGTH:
            raise ValueError(
                f"Prompt length exceeds maximum allowed length of {MAX_PROMPT_LENGTH} characters "
                f"(received {len(clean)} characters)."
            )
        return clean


def _normalize_attachments(items: Optional[list[AttachmentItem]]) -> list[dict[str, Any]]:
    if not items:
        return []
    normalized: list[dict[str, Any]] = []
    for item in items[:10]:
        name = (item.name or "file").strip()
        mime = (item.mime_type or "text/plain").lower()
        content = item.content or ""

        if item.is_base64 and (name.lower().endswith(".pdf") or "pdf" in mime):
            try:
                from pypdf import PdfReader

                raw_b64 = content.split(",", 1)[1] if "," in content else content
                pdf_bytes = base64.b64decode(raw_b64)
                reader = PdfReader(io.BytesIO(pdf_bytes))
                extracted = "\n".join(
                    page.extract_text() or "" for page in reader.pages[:15]
                ).strip()
                normalized.append(
                    {
                        "name": name,
                        "mime_type": "text/plain",
                        "content": extracted[:12000] if extracted else "[Empty PDF document]",
                        "is_base64": False,
                    }
                )
            except Exception as pdf_err:
                normalized.append(
                    {
                        "name": name,
                        "mime_type": "text/plain",
                        "content": f"[PDF uploaded; text extraction failed: {pdf_err}]",
                        "is_base64": False,
                    }
                )
            continue

        normalized.append(
            {
                "name": name,
                "mime_type": mime,
                "content": content[:200000] if item.is_base64 else content[:15000],
                "is_base64": item.is_base64,
            }
        )
    return normalized


@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "Agentic Full-Stack Studio Backend",
        "version": "2.2.0",
        "docs": "/docs",
    }


@app.get("/health")
def health_check():
    groq_configured = bool(os.getenv("GROQ_API_KEY"))
    gemini_configured = bool(os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"))
    chroma_exists = os.path.exists("./chroma_db")

    return {
        "status": "healthy",
        "uptime": round(time.time() - START_TIME, 2),
        "llm_providers": {
            "groq_configured": groq_configured,
            "gemini_configured": gemini_configured,
            "active_model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
            if groq_configured
            else os.getenv("LLM_MODEL", "gemini-2.5-flash"),
        },
        "rag_vector_store": {"chroma_db_present": chroma_exists},
        "config": {
            "max_attempts": int(os.getenv("MAX_ATTEMPTS", "3")),
            "generation_timeout": GENERATION_TIMEOUT_SECONDS,
        },
    }


@app.post("/preview")
def preview_app(body: PromptRequest):
    """Generates an architectural blueprint & UI demo pictures for user approval before full generation."""
    try:
        from agents.orchestrator import orchestrator_node

        theme = "light" if (body.ui_theme or "").lower() == "light" else "dark"
        state = {
            "prompt": body.prompt,
            "ui_theme": theme,
            "attachments": _normalize_attachments(body.attachments),
            "existing_files": body.existing_files or {},
            "attempt": 0,
        }
        result = orchestrator_node(state)

        return {
            "status": "preview",
            "message": "Demo picture & SDLC specification ready for review — confirm SDLC gate and click Start Build",
            "plan": result.get("plan"),
            "api_spec": result.get("api_spec", []),
            "demo_spec": result.get("demo_spec", {}),
            "demo_image": result.get("demo_image", ""),
            "demo_images": result.get("demo_images", {}),
            "sdlc_report": result.get("sdlc_report", {}),
        }
    except Exception as e:
        req_id = str(uuid.uuid4())
        logger.error(f"[Request ID {req_id}] Preview generation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "message": "Failed to generate demo preview.",
                "request_id": req_id,
            },
        )


@app.post("/generate")
@limiter.limit(os.getenv("RATE_LIMIT", "10/minute"))
async def generate_app(request: Request, body: PromptRequest):
    """
    Main agentic entry point: runs the LangGraph cognitive loop
    (Orchestrator -> Knowledge Dual RAG -> Coder -> Reviewer Static Validators).
    Includes slowapi rate limiting, per-attempt generation timeout, and sanitized error responses.
    """
    cancel_event = threading.Event()
    max_attempts = int(os.getenv("MAX_ATTEMPTS", "3"))
    attempt_timeout = float(GENERATION_TIMEOUT_SECONDS)
    total_timeout = attempt_timeout * max_attempts + 30.0

    try:
        if body.sdlc_approved is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="SDLC Pre-Generation Gate blocked build: confirm the SDLC & Software Engineering checklist before generating code.",
            )
        if body.approved_sdlc_report and body.approved_sdlc_report.get("passed") is False:
            issues = "; ".join(body.approved_sdlc_report.get("blocking_issues") or [])
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"SDLC Pre-Generation Gate failed: {issues or 'Mandatory SDLC criteria not satisfied.'}",
            )

        graph = get_graph()
        theme = "light" if (body.ui_theme or "").lower() == "light" else "dark"
        initial_state: dict[str, Any] = {
            "prompt": body.prompt,
            "ui_theme": theme,
            "attachments": _normalize_attachments(body.attachments),
            "existing_files": body.existing_files or {},
            "sdlc_approved": True if body.sdlc_approved is None else body.sdlc_approved,
            "attempt": 0,
            "cancel_event": cancel_event,
        }
        if body.approved_plan and body.approved_api_spec:
            initial_state["plan"] = body.approved_plan
            initial_state["api_spec"] = body.approved_api_spec
            if body.approved_demo_spec:
                initial_state["demo_spec"] = body.approved_demo_spec
        if body.approved_sdlc_report:
            initial_state["sdlc_report"] = body.approved_sdlc_report

        result = await asyncio.wait_for(
            asyncio.to_thread(graph.invoke, initial_state),
            timeout=total_timeout,
        )

        raw_errors = result.get("errors")
        errors_list: list[Any] = []
        if isinstance(raw_errors, list):
            errors_list = raw_errors
        elif isinstance(raw_errors, str) and raw_errors.strip():
            errors_list = [
                {
                    "file": "general",
                    "line": 1,
                    "rule": "general",
                    "message": raw_errors.strip(),
                }
            ]

        has_remaining_errors = bool(errors_list)

        return {
            "status": "partial" if has_remaining_errors else "success",
            "message": (
                "Workflow completed with non-fatal issues"
                if has_remaining_errors
                else "Workflow completed"
            ),
            "plan": result.get("plan"),
            "code": result.get("code"),
            "files": result.get("files", {}),
            "backend_files": result.get("backend_files", {}),
            "frontend_files": result.get("frontend_files", {}),
            "api_spec": result.get("api_spec", []),
            "demo_spec": result.get("demo_spec", {}),
            "sdlc_report": result.get("sdlc_report", {}),
            "execution_result": result.get("execution_result"),
            "backend_test_results": result.get("backend_test_results"),
            "errors": errors_list,
            "attempt": result.get("attempt", 1),
        }
    except TimeoutError as te:
        cancel_event.set()
        req_id = str(uuid.uuid4())
        logger.error(f"[Request ID {req_id}] Generation timed out: {te}")
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail={
                "message": (
                    f"Generation timed out after {int(attempt_timeout)} seconds per-attempt budget. "
                    "Please try a more specific prompt or retry."
                ),
                "request_id": req_id,
            },
        )
    except ValueError as ve:
        cancel_event.set()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except HTTPException:
        cancel_event.set()
        raise
    except Exception as e:
        cancel_event.set()
        req_id = str(uuid.uuid4())
        logger.error(
            f"[Request ID {req_id}] Unhandled error during application generation: {e}",
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "message": "An internal server error occurred while processing your generation request.",
                "request_id": req_id,
            },
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
