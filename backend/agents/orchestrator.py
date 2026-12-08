import json
import re
from langchain_core.messages import SystemMessage, HumanMessage
from llm_factory import get_llm


def _build_fallback_demo_spec(prompt: str, api_spec: list) -> dict:
    """Derives a clean interactive UI demo spec from prompt & api_spec if LLM omits json:demo_spec."""
    resource_names = []
    for ep in api_spec or []:
        path = ep.get("path", "")
        parts = [p for p in path.split("/") if p and p != "api" and not p.startswith(":")]
        if parts and parts[0] not in ("health", "analytics", "summary"):
            name = parts[0].capitalize()
            if name not in resource_names:
                resource_names.append(name)

    if not resource_names:
        resource_names = ["Records", "Workflows"]

    views = [
        {
            "id": "overview",
            "title": "Overview Dashboard",
            "description": "Executive KPI metrics, live activity feed, and visual breakdown charts.",
            "layout": "dashboard",
        }
    ]
    for r in resource_names[:3]:
        views.append(
            {
                "id": r.lower(),
                "title": r,
                "description": f"Searchable, filterable {r.lower()} management table with create/edit modal.",
                "layout": "table",
            }
        )
    views.append(
        {
            "id": "analytics",
            "title": "Analytics & Reports",
            "description": "Live aggregated stats, distribution metrics, and API insights.",
            "layout": "analytics",
        }
    )

    sample_rows = []
    for ep in (api_spec or [])[:5]:
        sample = ep.get("sampleResponse")
        if isinstance(sample, list) and sample and isinstance(sample[0], dict):
            sample_rows = sample[:3]
            break
        elif isinstance(sample, dict) and "id" in sample:
            sample_rows.append(sample)

    if not sample_rows:
        sample_rows = [
            {"id": "101", "name": f"Sample {resource_names[0]} A", "status": "Active", "category": "Primary"},
            {"id": "102", "name": f"Sample {resource_names[0]} B", "status": "Pending", "category": "Standard"},
            {"id": "103", "name": f"Sample {resource_names[0]} C", "status": "Completed", "category": "Priority"},
        ]

    title_words = [w for w in re.sub(r"[^a-zA-Z0-9\s]", " ", prompt).split() if w.lower() not in ("build", "a", "an", "the", "with", "and", "for")]
    app_name = " ".join(title_words[:4]).title() or "Full-Stack Studio App"

    return {
        "appName": app_name,
        "tagline": prompt[:120],
        "accent": "blue",
        "kpis": [
            {"label": f"Total {resource_names[0]}", "value": "128", "trend": "+14% this month"},
            {"label": "Active Workflows", "value": "24", "trend": "Live sync"},
            {"label": "API Endpoints", "value": str(len(api_spec or [])), "trend": "REST + Mock"},
            {"label": "System Health", "value": "99.9%", "trend": "Operational"},
        ],
        "views": views,
        "sampleRows": sample_rows,
    }


def orchestrator_node(state):
    print("--- ORCHESTRATOR AGENT ---", flush=True)

    # Passthrough if user already approved a preview blueprint
    if state.get("plan") and state.get("api_spec"):
        print("Orchestrator: Using user-approved architectural plan & API spec.", flush=True)
        return {
            "plan": state["plan"],
            "api_spec": state["api_spec"],
            "demo_spec": state.get("demo_spec") or {},
            "iteration": state.get("iteration", 0),
        }

    prompt = state.get("prompt", "")
    existing_files = state.get("existing_files") or {}

    llm = get_llm(temperature=0.2, max_tokens=8192)

    existing_summary = ""
    if existing_files:
        file_list = ", ".join(sorted(existing_files.keys()))
        existing_summary = (
            f"\n\nEXISTING APPLICATION FILES (Iterative Enhancement Mode):\n"
            f"Files currently in workspace: {file_list}\n"
            f"Design an incremental upgrade plan that preserves existing features while adding or modifying what the user requested."
        )

    system_prompt = """You are the Principal Solutions Architect & Lead UI/UX Planner for a Full-Stack AI Web Application Studio.
Your job is to design comprehensive, multi-module, production-grade web applications (NOT minimal single-list demos).

Design BOTH layers in detail:

1. BACKEND ARCHITECTURE (Node.js + Express.js on port 5000):
   - Server entry point: `/server.js` using `express`, `cors`, and `express.json()`.
   - Multi-Entity In-Memory Data Store: Define 2 to 4 interconnected domain collections with 5-8 realistic seed records each (avoid generic "items" or "tasks" unless the prompt explicitly asks for tasks).
   - Full RESTful API (6-12 endpoints):
     * CRUD endpoints per domain entity (e.g., `/api/products`, `/api/orders`, `/api/customers` or `/api/patients`, `/api/appointments`, `/api/doctors`).
     * Query filtering/search params (`?search=`, `?status=`, `?category=`).
     * Workflow/action endpoints (e.g., `PATCH /api/orders/:id/status`, `POST /api/bookings`).
     * Aggregation endpoint `GET /api/analytics` returning KPI totals, breakdown metrics, and chart series.
     * Healthcheck `GET /api/health`.

2. FRONTEND UI & COMPONENT ARCHITECTURE (Modular React + Tailwind CSS):
   - Visual Design System: Define a cohesive Tailwind CSS theme (dark or light palette, accent color, card surfaces, semantic status pills, typography).
   - Multi-View App Shell (3-4 navigable views):
     * View 1: Executive Overview / Dashboard (4 KPI metric cards, visual bar/distribution chart, recent activity table).
     * View 2: Primary Domain Workspace (searchable, filterable, sortable grid/table or catalog with status badges and quick actions).
     * View 3: Secondary Entity / Workflow View (e.g., Orders, Appointments, Transactions, Team, or Schedule).
     * View 4: Analytics / Settings or Detail Drawer/Modal for creating & editing records.
   - Modular Component Files:
     * `/App.js`, `/components/Sidebar.js`, `/components/Header.js`, `/components/OverviewView.js`, `/components/ManagementView.js`, `/components/DetailModal.js`, `/services/api.js`.

3. STRUCTURED CONTRACTS (REQUIRED AT THE END):
   First, provide the `json:api_spec` block:
   ```json:api_spec
   [
     {
       "method": "GET",
       "path": "/api/health",
       "description": "Backend healthcheck",
       "sampleResponse": {"status": "ok"}
     }
   ]
   ```

   Second, provide a `json:demo_spec` block summarizing the interactive UI prototype shown to the user before full generation:
   ```json:demo_spec
   {
     "appName": "Short Domain App Name",
     "tagline": "One-sentence summary of the app",
     "accent": "blue",
     "kpis": [
       {"label": "Metric 1", "value": "42", "trend": "+12%"}
     ],
     "views": [
       {"id": "overview", "title": "Overview", "description": "KPI dashboard & charts", "layout": "dashboard"}
     ],
     "sampleRows": [
       {"id": "1", "name": "Realistic Sample 1", "status": "Active", "metric": "$120"}
     ]
   }
   ```

Output a clear, structured Markdown specification followed by the ```json:api_spec and ```json:demo_spec blocks."""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"User Application Request: {prompt}{existing_summary}"),
    ]

    response = llm.invoke(messages)
    content = response.content
    if isinstance(content, list):
        content = "\n".join([c if isinstance(c, str) else c.get("text", str(c)) for c in content])
    content = str(content)

    # Extract api_spec
    api_spec = []
    try:
        spec_match = re.search(r"```(?:json:api_spec|json)\s*(\[[\s\S]*?\])\s*```", content)
        if spec_match:
            api_spec = json.loads(spec_match.group(1))
        else:
            json_arrays = re.findall(r"(\[\s*\{[\s\S]*?\}\s*\])", content)
            for raw_arr in json_arrays:
                try:
                    parsed = json.loads(raw_arr)
                    if isinstance(parsed, list) and len(parsed) > 0 and (
                        "path" in parsed[0] or "method" in parsed[0]
                    ):
                        api_spec = parsed
                        break
                except Exception:
                    continue
    except Exception as e:
        print(f"Orchestrator warning (api_spec): {e}", flush=True)

    if not api_spec:
        found_routes = re.findall(
            r"\b(GET|POST|PUT|DELETE|PATCH)\b[^/\n]{0,16}(/api/[a-zA-Z0-9_:/\-]+)", content
        )
        if found_routes:
            seen = set()
            for method, path in found_routes:
                clean_path = path.rstrip("`|,.)")
                if clean_path.startswith("/api") and (method, clean_path) not in seen:
                    seen.add((method, clean_path))
                    api_spec.append(
                        {
                            "method": method,
                            "path": clean_path,
                            "description": f"{method} {clean_path} endpoint",
                        }
                    )

    if not api_spec:
        api_spec = [
            {
                "method": "GET",
                "path": "/api/health",
                "description": "Backend healthcheck",
                "sampleResponse": {"status": "ok"},
            },
            {
                "method": "GET",
                "path": "/api/analytics",
                "description": "Retrieve summary metrics",
                "sampleResponse": {"totalRecords": 0},
            },
            {
                "method": "GET",
                "path": "/api/records",
                "description": "Retrieve primary domain records",
                "sampleResponse": [],
            },
            {
                "method": "POST",
                "path": "/api/records",
                "description": "Create domain record",
                "sampleResponse": {"success": True},
            },
        ]

    # Extract demo_spec
    demo_spec = {}
    try:
        demo_match = re.search(r"```json:demo_spec\s*(\{[\s\S]*?\})\s*```", content)
        if demo_match:
            demo_spec = json.loads(demo_match.group(1))
    except Exception as e:
        print(f"Orchestrator warning (demo_spec): {e}", flush=True)

    if not demo_spec or not isinstance(demo_spec, dict) or not demo_spec.get("views"):
        demo_spec = _build_fallback_demo_spec(prompt, api_spec)

    print(
        f"Orchestrator identified {len(api_spec)} API endpoints and {len(demo_spec.get('views', []))} demo views.",
        flush=True,
    )

    return {
        "plan": content,
        "api_spec": api_spec,
        "demo_spec": demo_spec,
        "iteration": state.get("iteration", 0),
    }
