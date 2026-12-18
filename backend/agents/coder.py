import json
import re
from langchain_core.messages import SystemMessage, HumanMessage
from llm_factory import get_llm


def _extract_text(response) -> str:
    raw_content = getattr(response, "content", "")
    if isinstance(raw_content, list):
        raw_content = "\n".join(
            [c if isinstance(c, str) else c.get("text", str(c)) for c in raw_content]
        )
    content = str(raw_content or "").strip()

    if (not content or ("<<<FILE:" not in content and "{" not in content)) and hasattr(
        response, "additional_kwargs"
    ):
        reasoning = response.additional_kwargs.get("reasoning_content", "")
        if "<<<FILE:" in reasoning or "{" in reasoning:
            print("Coder Agent: Extracted file structure from reasoning channel.", flush=True)
            content = reasoning
    return content


def _extract_files(content: str) -> dict:
    """
    Parses generated files using delimited <<<FILE:/path>>> blocks first (immune to JSON
    escaping errors and truncation), with JSON object extraction as fallback.
    """
    files = {}

    # 1. Primary: Delimited <<<FILE:/path>>> ... <<<END_FILE>>> blocks
    block_pattern = re.compile(
        r"<<<FILE:\s*([^\n>]+?)\s*>>>\s*\n([\s\S]*?)(?=<<<END_FILE>>>|<<<FILE:|$)"
    )
    matches = block_pattern.findall(content)
    for raw_path, raw_body in matches:
        norm_path = raw_path.strip()
        if not norm_path.startswith("/"):
            norm_path = f"/{norm_path}"
        body = raw_body.strip()
        # Strip accidental inner markdown fences if the LLM wrapped code in ```js ... ```
        body = re.sub(r"^```[a-zA-Z0-9_-]*\s*\n", "", body)
        body = re.sub(r"\n```\s*$", "", body)
        if body:
            files[norm_path] = body

    if files:
        return files

    # 2. Fallback: JSON object extraction
    cleaned = re.sub(r"^```(?:json)?\s*", "", content.strip())
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()

    start_idx = cleaned.find("{")
    end_idx = cleaned.rfind("}")
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        cleaned = cleaned[start_idx : end_idx + 1]

    try:
        parsed = json.loads(cleaned, strict=False)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError as e:
        print(f"JSON decode failed on fallback attempt: {e}", flush=True)

    sanitized = re.sub(r",\s*([\]}])", r"\1", cleaned)
    try:
        parsed = json.loads(sanitized, strict=False)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    pattern = r'"(/[^"]+)":\s*"((?:[^"\\]|\\.)*)"'
    for fpath, fbody in re.findall(pattern, cleaned):
        try:
            files[fpath] = json.loads(f'"{fbody}"', strict=False)
        except Exception:
            files[fpath] = (
                fbody.replace('\\"', '"')
                .replace("\\n", "\n")
                .replace("\\t", "\t")
                .replace("\\\\", "\\")
            )
    return files


def _split_context(context: str):
    if "=== FRONTEND REFERENCE DOCUMENTATION (RAG) ===" in context:
        parts = context.split("=== FRONTEND REFERENCE DOCUMENTATION (RAG) ===")
        return parts[0][:2000], parts[1][:2000]
    return context[:1800], context[:1800]


def _summarize_api_js(api_js_code: str) -> str:
    if not api_js_code:
        return "No /services/api.js generated; define clean async client functions."
    named_exports = re.findall(
        r"export\s+(?:async\s+)?function\s+([a-zA-Z0-9_$]+)\s*\(", api_js_code
    )
    const_exports = re.findall(
        r"export\s+(?:const|let)\s+([a-zA-Z0-9_$]+)\s*=", api_js_code
    )
    obj_methods = re.findall(
        r"^\s*([a-zA-Z0-9_$]+)\s*:\s*(?:async\s*)?\([^)]*\)\s*=>",
        api_js_code,
        re.MULTILINE,
    )
    has_default = "export default" in api_js_code
    all_named = sorted(set(named_exports + const_exports))
    all_methods = sorted(set(all_named + obj_methods))
    snippet = api_js_code[:4200]
    return (
        f"Named exports in /services/api.js: {', '.join(all_named) if all_named else 'None'}\n"
        f"Object methods / helpers: {', '.join(all_methods) if all_methods else 'api object'}\n"
        f"Has default export: {'YES (`import api from ./services/api.js`)' if has_default else 'NO (use named imports)'}\n"
        f"Reference `/services/api.js` implementation:\n```javascript\n{snippet}\n```"
    )


def _format_existing_context(existing_files: dict, prefix_filter=None) -> str:
    if not existing_files:
        return ""
    selected = []
    total_chars = 0
    for path, content in sorted(existing_files.items()):
        if prefix_filter and not prefix_filter(path):
            continue
        snippet = str(content)[:2500]
        if total_chars + len(snippet) > 9000:
            break
        selected.append(f"--- {path} ---\n{snippet}")
        total_chars += len(snippet)
    return "\n\n".join(selected)


def _extract_plan_section(plan: str, section_hint: str, limit: int = 6000) -> str:
    if not plan:
        return ""
    match = re.search(
        rf"(?im)^#+\s*.*{section_hint}.*$",
        plan,
    )
    if match:
        start = max(0, match.start() - 100)
        return plan[start : start + limit]
    return plan[:limit]


def _format_attachments_text(attachments: list) -> str:
    if not attachments:
        return ""
    blocks = []
    total = 0
    for att in attachments:
        name = att.get("name", "attachment")
        if att.get("is_base64"):
            blocks.append(f"--- Attached Image/Binary: {name} ({att.get('mime_type', '')}) ---")
            continue
        body = str(att.get("content", ""))[:2500]
        if total + len(body) > 6000:
            break
        blocks.append(f"--- Attached File: {name} ---\n{body}")
        total += len(body)
    return "\n\n".join(blocks)


def coder_node(state):
    print("--- CODER AGENT (MODULAR TWO-PASS FULL-STACK) ---", flush=True)
    user_prompt = state.get("prompt", "")
    ui_theme = "light" if state.get("ui_theme", "dark") == "light" else "dark"
    attachments_text = _format_attachments_text(state.get("attachments") or [])
    full_plan = state.get("plan", "")
    backend_plan = _extract_plan_section(full_plan, r"BACKEND ARCHITECTURE", 6000)
    frontend_plan = _extract_plan_section(full_plan, r"FRONTEND UI|FRONTEND ARCHITECTURE", 6000)
    context = state.get("context", "")
    errors = state.get("errors", "")
    api_spec = state.get("api_spec", [])
    existing_files = state.get("existing_files") or {}
    current_files = state.get("files") or {}
    iteration = state.get("iteration", 0) + 1

    is_retry = bool(errors and current_files)
    reference_files = current_files if is_retry else existing_files
    backend_context, frontend_context = _split_context(context)
    api_spec_str = json.dumps(api_spec, indent=2) if api_spec else "Implement full REST endpoints from plan."

    llm = get_llm(temperature=0.2, max_tokens=8192)

    # =========================================================================
    # PASS 1: BACKEND SERVER + DUAL-MODE CLIENT SERVICE
    # =========================================================================
    need_backend_pass = (not is_retry) or ("Backend" in errors) or ("/server" in errors) or ("api.js" in errors)
    pass1_files = {}

    if not need_backend_pass and current_files:
        for p, c in current_files.items():
            if "server" in p.lower() or "api.js" in p.lower() or p.lower() == "/readme.md":
                pass1_files[p] = c
        print("Coder Pass 1: Reusing validated Backend & API Client files from previous pass.", flush=True)
    else:
        backend_existing = _format_existing_context(
            reference_files,
            lambda p: "server" in p.lower() or "api.js" in p.lower(),
        )

        backend_sys_prompt = f"""You are a Principal Node.js Backend & API Client Engineer.
Output each file wrapped strictly inside `<<<FILE:/path>>>` and `<<<END_FILE>>>` delimiters (raw unescaped code inside, NO JSON wrapper).

Backend Technical Reference:
{backend_context}

REQUIRED FILES TO OUTPUT:
1. `<<<FILE:/server.js>>>`
   - Express.js server (`express`, `cors`) with `app.use(cors())` and `app.use(express.json())`.
   - Rich multi-entity in-memory stores with 5-8 realistic domain records per entity (NOT generic "items" or "tasks" unless requested).
   - Implement ALL endpoints in the API specification (CRUD per entity, filtering, workflow actions, `GET /api/analytics`, and `GET /api/health`).
   - Clear validation, 400/404/201/200 status codes, and `const PORT = process.env.PORT || 5000; app.listen(PORT, ...)`.
2. `<<<FILE:/server/package.json>>>`
   - Valid JSON with `"dependencies": {{ "express": "^4.19.2", "cors": "^2.8.5" }}` and `"scripts": {{ "start": "node server.js" }}`.
3. `<<<FILE:/services/api.js>>>`
   - Central ES module API client exported BOTH as named functions AND default/named `api` object (`export const api = {{ ... }}; export default api;`).
   - Maintain a rich stateful in-memory mock store matching the exact seed records from `/server.js` for ALL entities!
   - CRITICAL DUAL-MODE LOGIC: Every method tries `fetch('http://localhost:5000' + endpoint, ...)` inside try/catch. If the local Express server is offline (like inside Sandpack), mutate/read the stateful local mock store and return realistic JSON—NEVER return `undefined`!
   - Compute live analytics dynamically in mock mode for `/api/analytics`.
4. `<<<FILE:/README.md>>>`
   - Clear quickstart guide for running `/server` (`npm install && npm start`) and `/client` (`npm install && npm start`).

FORMAT RULES:
- Output ONLY `<<<FILE:/path>>> ... <<<END_FILE>>>` blocks. Do NOT wrap in JSON."""

        backend_user_msg = (
            f"User Request: {user_prompt}\n\n"
            f"Architectural Plan (Backend):\n{backend_plan}\n\n"
            f"API Specification:\n{api_spec_str}\n\n"
            + (f"User Uploaded Reference Files:\n{attachments_text}\n\n" if attachments_text else "")
            + f"Previous Reviewer Errors (fix if any):\n{errors or 'None'}\n"
            + (f"\nExisting Backend/API Files to preserve or refine:\n{backend_existing}" if backend_existing else "")
        )

        print("Coder Pass 1: Generating Backend & Dual-Mode API Client...", flush=True)
        backend_resp = llm.invoke(
            [SystemMessage(content=backend_sys_prompt), HumanMessage(content=backend_user_msg)]
        )
        pass1_files = _extract_files(_extract_text(backend_resp))

    # =========================================================================
    # PASS 2: MODULAR MULTI-COMPONENT REACT + TAILWIND FRONTEND
    # =========================================================================
    api_js_code = pass1_files.get("/services/api.js") or pass1_files.get("services/api.js") or ""
    api_summary = _summarize_api_js(api_js_code)
    frontend_existing = _format_existing_context(
        reference_files,
        lambda p: "server" not in p.lower() and "api.js" not in p.lower(),
    )

    theme_guidance = (
        "Use a crisp, high-contrast LIGHT MODE Tailwind CSS palette (`bg-slate-50`, `bg-white`, `border-slate-200`, `text-slate-900`, subtle shadows, vibrant accent buttons)."
        if ui_theme == "light"
        else "Use a sleek DARK MODE Tailwind CSS palette (`bg-slate-950`, `bg-slate-900/80`, `border-slate-800`, `text-slate-100`, glowing accent buttons)."
    )

    frontend_sys_prompt = f"""You are a Principal React UI/UX & Frontend Systems Engineer.
Generate a rich, modular, multi-view React + Tailwind CSS application (designed for Sandpack React with Tailwind CDN enabled).
Output each file wrapped strictly inside `<<<FILE:/path>>>` and `<<<END_FILE>>>` delimiters (raw unescaped code inside, NO JSON wrapper).

Frontend Technical Reference:
{frontend_context}

API Client Contract (MUST match these exact imports and method names from `./services/api.js`):
{api_summary}

REQUIRED MODULAR FILE STRUCTURE (Output `/App.js` FIRST):
1. `<<<FILE:/App.js>>>`
   - Main application shell with persistent Sidebar + Top Header + Multi-View content switching using React `useState('overview')` (3-4 distinct views: Overview Dashboard, Primary Entity Management, Secondary Workflow/Catalog View, Analytics/Settings).
   - IMPORTANT: Do NOT use `react-router-dom`, `BrowserRouter`, or `Routes` — use simple React `useState` view state so navigation works reliably inside Sandpack iframe!
   - Loads initial data from `./services/api.js`, manages loading/toast states, and coordinates updates across views.
   - Use relative imports with `.js` extensions (e.g., `import Sidebar from './components/Sidebar.js';`).
2. `<<<FILE:/components/Sidebar.js>>>`
   - Sleek navigation rail with app branding, view buttons with `lucide-react` icons, live record count badges, and responsive collapse/mobile support.
3. `<<<FILE:/components/Header.js>>>`
   - Active page title, real-time search input, primary "+ New ..." action button, and connection status pill.
4. `<<<FILE:/components/OverviewView.js>>>`
   - Executive dashboard with 4 KPI summary cards, custom SVG/CSS bar or progress charts computed from live data, and a recent activity table/feed.
5. `<<<FILE:/components/ManagementView.js>>>`
   - Rich domain workspace (filter tabs, status pills, sortable table or interactive cards, inline status toggles, edit & delete triggers, empty state).
6. `<<<FILE:/components/DetailModal.js>>>`
   - Clean modal/drawer for creating, viewing, and editing records with domain-specific fields and validation.
7. `<<<FILE:/styles.css>>>`
   - Custom scrollbars, smooth transitions, and clean base styling (NO `@tailwind` directives and NO `overflow: hidden` on `body` — Tailwind CDN is loaded via HTML).
8. `<<<FILE:/package.json>>>`
   - Valid JSON: `{{ "dependencies": {{ "lucide-react": "latest" }} }}` (do NOT include `react`, `react-dom`, or `react-router-dom`).

CRITICAL DESIGN & SAFETY RULES:
- {theme_guidance}
- Use rich Tailwind CSS classes (`rounded-2xl`, `grid`, `gap-5`, semantic status pills, etc.) for a polished modern SaaS UI tailored to the user's domain (NOT a generic to-do list).
- Initialize array states with `useState([])` and guard array operations (`(items || []).map(...)`) and numeric formatting (`(Number(val) || 0).toFixed(2)`).
- Match every default vs named import across `./components/*.js` and `./services/api.js` (`export default ComponentName` when importing `import ComponentName from ...`), and use standard `lucide-react` icon names only.
- Output ONLY `<<<FILE:/path>>> ... <<<END_FILE>>>` blocks. Do NOT wrap in JSON."""

    frontend_user_msg = (
        f"User Request: {user_prompt}\n"
        f"Target UI Theme: {ui_theme.upper()} MODE\n\n"
        f"Architectural & UI Plan (Frontend):\n{frontend_plan}\n\n"
        f"API Specification:\n{api_spec_str}\n\n"
        + (f"User Uploaded Reference Files:\n{attachments_text}\n\n" if attachments_text else "")
        + f"Previous Reviewer Errors (fix if any):\n{errors or 'None'}\n"
        + (f"\nExisting Frontend Files to preserve or refine:\n{frontend_existing}" if frontend_existing else "")
    )

    print("Coder Pass 2: Generating Modular React + Tailwind Frontend...", flush=True)
    frontend_resp = llm.invoke(
        [SystemMessage(content=frontend_sys_prompt), HumanMessage(content=frontend_user_msg)]
    )
    pass2_files = _extract_files(_extract_text(frontend_resp))

    files = {}
    for source_dict in (pass1_files, pass2_files):
        for path, code_content in source_dict.items():
            norm_path = path if path.startswith("/") else f"/{path}"
            files[norm_path] = code_content

    backend_files = {}
    frontend_files = {}
    for norm_path, code_content in files.items():
        lower = norm_path.lower()
        if lower.startswith("/server") or "server.js" in lower:
            backend_files[norm_path] = code_content
        elif lower == "/readme.md":
            backend_files[norm_path] = code_content
            frontend_files[norm_path] = code_content
        else:
            frontend_files[norm_path] = code_content

    code_status = (
        f"Successfully generated {len(files)} modular full-stack files "
        f"({len(backend_files)} backend, {len(frontend_files)} frontend) on iteration {iteration}."
        if files
        else "Failed to parse generated files."
    )

    print(
        f"Coder Agent (iter {iteration}): {len(backend_files)} backend files, {len(frontend_files)} frontend files.",
        flush=True,
    )

    return {
        "code": code_status,
        "files": files,
        "backend_files": backend_files,
        "frontend_files": frontend_files,
        "iteration": iteration,
    }
