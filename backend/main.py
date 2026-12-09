from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import os
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

if "HF_TOKEN" in os.environ and "HUGGINGFACEHUB_API_TOKEN" not in os.environ:
    os.environ["HUGGINGFACEHUB_API_TOKEN"] = os.environ["HF_TOKEN"]

app = FastAPI(title="Agentic Web Dev API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
    ],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|100\.\d+\.\d+\.\d+)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PromptRequest(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=8000)
    existing_files: Optional[Dict[str, str]] = None
    approved_plan: Optional[str] = None
    approved_api_spec: Optional[List[Dict[str, Any]]] = None
    approved_demo_spec: Optional[Dict[str, Any]] = None


@app.post("/preview")
def preview_app(request: PromptRequest):
    """Generates an architectural blueprint & interactive demo spec for user approval before full generation."""
    try:
        from agents.orchestrator import orchestrator_node

        state = {
            "prompt": request.prompt.strip(),
            "existing_files": request.existing_files or {},
            "iteration": 0,
        }
        result = orchestrator_node(state)

        return {
            "status": "preview",
            "message": "Demo picture ready for review — click Start Build to generate code",
            "plan": result.get("plan"),
            "api_spec": result.get("api_spec", []),
            "demo_spec": result.get("demo_spec", {}),
            "demo_image": result.get("demo_image", ""),
            "demo_images": result.get("demo_images", {}),
        }
    except Exception as e:
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/generate")
def generate_app(request: PromptRequest):
    try:
        from graph import create_graph

        graph = create_graph()
        initial_state: Dict[str, Any] = {
            "prompt": request.prompt.strip(),
            "existing_files": request.existing_files or {},
            "iteration": 0,
        }
        if request.approved_plan and request.approved_api_spec:
            initial_state["plan"] = request.approved_plan
            initial_state["api_spec"] = request.approved_api_spec
            if request.approved_demo_spec:
                initial_state["demo_spec"] = request.approved_demo_spec

        result = graph.invoke(initial_state)

        return {
            "status": "success",
            "message": "Workflow completed",
            "plan": result.get("plan"),
            "code": result.get("code"),
            "files": result.get("files", {}),
            "backend_files": result.get("backend_files", {}),
            "frontend_files": result.get("frontend_files", {}),
            "api_spec": result.get("api_spec", []),
            "demo_spec": result.get("demo_spec", {}),
            "execution_result": result.get("execution_result"),
            "backend_test_results": result.get("backend_test_results"),
            "errors": result.get("errors"),
            "iteration": result.get("iteration", 1),
        }
    except Exception as e:
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
