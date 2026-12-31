"""
coder.py - Parallel full-stack code generator with delimited block parsing.

Architecture:
- Delimited block emission (=== FILE: /path === ... === END FILE ===).
- Concurrent parallel LLM execution for Backend and Frontend pipelines.
- Passes previous files into coder on retry and requests ONLY files named in errors.
- Supports Light/Dark UI themes, uploaded reference files, and iterative existing_files upgrades.
- Token-budgeted context packing prioritizing highest-scoring RAG chunks.
"""

import concurrent.futures
import json
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from agents.sdlc_gate import format_sdlc_rules_for_coder
from file_parser import parse_delimited_files
from langchain_core.messages import HumanMessage, SystemMessage
from llm_factory import get_llm

REQUIRED_BACKEND_FILES = ["/server.js", "/server/package.json"]
REQUIRED_FRONTEND_FILES = ["/App.js", "/services/api.js", "/package.json", "/styles.css"]


def estimate_tokens(text: str) -> int:
    """Fast conservative heuristic: ~4 characters per token."""
    return max(1, len(text) // 4)


def build_budgeted_context(state: dict, max_tokens: int) -> str:
    """
    Budgets technical context by tokens and prioritizes the highest-scoring chunks.
    Replaces blind character truncation with score-ranked packing.
    """
    rag_chunks = state.get("rag_chunks", [])
    if rag_chunks and isinstance(rag_chunks, list):
        sorted_chunks = sorted(rag_chunks, key=lambda c: c.get("score", 0.0), reverse=True)
        packed_snippets = []
        allocated_tokens = 0

        for chunk in sorted_chunks:
            domain = str(chunk.get("domain", "doc")).upper()
            source = str(chunk.get("source", "reference"))
            score = chunk.get("score", 0.0)
            content = str(chunk.get("content", "")).strip()

            snippet = f"[{domain} - {source} (relevance: {score})]:\n{content}"
            chunk_tokens = estimate_tokens(snippet)

            if allocated_tokens + chunk_tokens <= max_tokens:
                packed_snippets.append(snippet)
                allocated_tokens += chunk_tokens
            else:
                remaining_tokens = max_tokens - allocated_tokens
                if remaining_tokens > 40:
                    truncated_content = content[: remaining_tokens * 4]
                    packed_snippets.append(
                        f"[{domain} - {source} (relevance: {score})]:\n{truncated_content}..."
                    )
                    allocated_tokens += remaining_tokens
                break

        if packed_snippets:
            return "\n\n---\n\n".join(packed_snippets)

    raw_context = state.get("context", "")
    if not raw_context:
        return "Rely on standard Node.js/Express and React production patterns."

    max_chars = max_tokens * 4
    if len(raw_context) <= max_chars:
        return raw_context
    return raw_context[:max_chars] + "\n...[Context budgeted to token ceiling]"


def extract_content(response) -> str:
    """Extracts raw text from LangChain message or reasoning channel."""
    raw = response.content
    if isinstance(raw, list):
        raw = "\n".join([c if isinstance(c, str) else c.get("text", str(c)) for c in raw])
    text = str(raw).strip()
    if (not text or "=== FILE:" not in text) and hasattr(response, "additional_kwargs"):
        reasoning = response.additional_kwargs.get("reasoning_content", "")
        if "=== FILE:" in reasoning:
            return reasoning.strip()
    return text


def is_backend_error(err: Any) -> bool:
    """
    Categorizes errors:
    Route contract and server errors -> backend.
    All remaining errors -> frontend.
    """
    if isinstance(err, dict):
        file = str(err.get("file", "")).lower()
        rule = str(err.get("rule", "")).lower()
        msg = str(err.get("message", "")).lower()

        if not file.startswith("/server") and any(
            file == fe.lower() or (file.endswith(fe.lower()) and not file.startswith("/server"))
            for fe in REQUIRED_FRONTEND_FILES
            if fe != "/package.json" or file in ["/package.json", "package.json"]
        ):
            return False
        if rule == "route-contract":
            return True
        if "/server" in file or file.endswith("server.js") or "server" in file:
            return True
        if "server" in msg or "route" in msg or "endpoint" in msg:
            return True
        return False

    err_str = str(err).lower()
    return "route" in err_str or "server" in err_str or "backend" in err_str


def extract_files_from_errors(
    errors: list[Any], default_files: list[str], known_files: list[str] | None = None
) -> list[str]:
    """Extracts specific file paths explicitly named in structured errors, including custom /components/* files."""
    allowed_set = set(default_files) | set(known_files or [])
    is_frontend_side = "/App.js" in default_files
    named_files: set[str] = set()
    for err in errors:
        if isinstance(err, dict):
            f = str(err.get("file", "")).strip()
            if f and f != "general":
                norm = f if f.startswith("/") else f"/{f}"
                if norm in allowed_set or (
                    is_frontend_side and not norm.lower().startswith("/server") and "server.js" not in norm.lower()
                ):
                    named_files.add(norm)
            elif err.get("rule") == "route-contract" and "/server.js" in default_files:
                named_files.add("/server.js")
    if not named_files:
        return list(default_files)
    return sorted(list(named_files))


def format_structured_errors(errors: list[Any]) -> str:
    """Formats structured error objects for LLM prompt injection."""
    if not errors:
        return "None"
    lines = []
    for err in errors:
        if isinstance(err, dict):
            lines.append(
                f"- [{err.get('file', 'general')}:{err.get('line', 1)}] ({err.get('rule', 'error')}) {err.get('message', '')}"
            )
        else:
            lines.append(f"- {err}")
    return "\n".join(lines)


def _format_attachments_text(attachments: list[dict[str, Any]]) -> str:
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


_ACCENT_TAILWIND_MAP = {
    "blue": "gradient `from-blue-500 to-indigo-500`, solid `bg-blue-600`, badge `text-blue-600 bg-blue-500/15`",
    "emerald": "gradient `from-emerald-500 to-teal-500`, solid `bg-emerald-600`, badge `text-emerald-500 bg-emerald-500/15`",
    "violet": "gradient `from-violet-500 to-indigo-500`, solid `bg-violet-600`, badge `text-violet-500 bg-violet-500/15`",
    "amber": "gradient `from-amber-500 to-orange-500`, solid `bg-amber-600`, badge `text-amber-500 bg-amber-500/15`",
    "rose": "gradient `from-rose-500 to-pink-500`, solid `bg-rose-600`, badge `text-rose-500 bg-rose-500/15`",
    "cyan": "gradient `from-cyan-500 to-blue-500`, solid `bg-cyan-600`, badge `text-cyan-500 bg-cyan-500/15`",
}


def _format_demo_blueprint(
    demo_spec: dict[str, Any] | None, api_spec: list[dict[str, Any]], ui_theme: str
) -> str:
    """Formats the approved Demo Picture archetype & visual contract so the React UI matches both the demo and prompt."""
    if not isinstance(demo_spec, dict) or not demo_spec:
        return ""

    app_name = demo_spec.get("appName") or "Full-Stack Studio App"
    archetype = str(demo_spec.get("archetype") or "dashboard").lower()
    tagline = demo_spec.get("tagline") or ""
    accent = str(demo_spec.get("accent") or "blue").lower()
    accent_classes = _ACCENT_TAILWIND_MAP.get(accent, _ACCENT_TAILWIND_MAP["blue"])
    kpis = demo_spec.get("kpis") or []
    views = [
        v for v in (demo_spec.get("views") or [])
        if isinstance(v, dict) and v.get("id") != "login" and v.get("layout") != "auth"
    ]

    theme_tokens = (
        "LIGHT MODE tokens matching Demo Picture: page canvas `bg-slate-50`, navigation & header `bg-white border-slate-200`, cards `bg-white border border-slate-200 rounded-2xl`, inputs `bg-slate-50 border-slate-200`, text `text-slate-900` / `text-slate-500`."
        if ui_theme == "light"
        else "DARK MODE tokens matching Demo Picture: page canvas `bg-[#090d16]`, navigation `bg-[#0d1322] border-slate-800`, header `bg-[#0b101d] border-slate-800`, cards `bg-slate-900/90 border border-slate-800 rounded-2xl`, inputs `bg-[#0b1120] border-slate-800`, text `text-slate-50` / `text-slate-400`."
    )

    view_lines = "\n".join(
        f"  * id='{v.get('id')}' | Title='{v.get('title')}' | layout='{v.get('layout', 'interactive')}' | {v.get('description', '')}"
        for v in views[:6]
    )
    kpi_lines = ", ".join(f"{k.get('label')} ({k.get('trend', '')})" for k in kpis[:4])

    layout_guides: list[str] = []
    seen_layouts = {str(v.get("layout", "")).lower() for v in views}
    if "storefront" in seen_layouts:
        layout_guides.append("- `storefront` views: Responsive product/catalog card grid with search, category filter pills, price/stock badges, add-to-cart/select actions, and interactive cart/order drawer.")
    if "kanban" in seen_layouts:
        layout_guides.append("- `kanban` views: Multi-column workflow board with move/stage controls, add-card modal, priority tags, and search/filter.")
    if "feed" in seen_layouts:
        layout_guides.append("- `feed` views: Channel/thread list + chronological message/post stream + working publish/reply/reaction composer.")
    if "interactive" in seen_layouts:
        layout_guides.append("- `interactive` views: Rich interactive primary workspace stage authentic to the prompt (e.g. quiz runner, player controls, editor, calculator, booking grid, or game board) paired with live state/history.")
    if "dashboard" in seen_layouts:
        layout_guides.append(f"- `dashboard` views: 4-column KPI summary ({kpi_lines or 'domain KPIs'}), visual chart/progress widgets, and recent domain activity.")
    if "table" in seen_layouts:
        layout_guides.append("- `table` views: Search + filter pills + `+ Add` button + full-width directory table with Edit/Delete actions and modal form.")
    if "analytics" in seen_layouts:
        layout_guides.append("- `analytics` views: Live domain summary metrics, trend chart, and segment breakdown bars.")

    return (
        f"ADAPTIVE DEMO PICTURE VISUAL BLUEPRINT (ARCHETYPE: `{archetype}` — MATCH THIS DOMAIN & DESIGN):\n"
        f"- App Branding: `{app_name}` (`{tagline}`), navigation monogram (`{app_name[:1].upper()}`), accent ({accent}): {accent_classes}.\n"
        f"- {theme_tokens}\n"
        f"- Footer Status Badge: green dot + `Express + React Ready` + `{len(api_spec or [])} REST APIs`.\n"
        f"- Header Bar: Active view title + subtitle on left; contextual search/primary CTA + user badge & Sign Out on right.\n"
        f"- Exact Navigation Views (match lowercase IDs identically in nav & App.js):\n{view_lines}\n"
        + ("\n".join(layout_guides) + "\n" if layout_guides else "")
        + "- Login View (`/components/LoginView.js`): Centered `rounded-2xl` auth card with `Sign In` / `Create Account` toggle tabs, Email/Password inputs, gradient CTA button, and One-Click Demo Login (`admin@demo.com` / `Demo@123`)."
    )


def generate_backend(
    plan: str,
    context: str,
    api_spec_str: str,
    formatted_errors: str,
    llm,
    requested_files: list[str] | None = None,
    previous_files: dict[str, str] | None = None,
    cancel_event: Any | None = None,
    attachments_text: str = "",
    sdlc_guidance: str = "",
) -> str:
    """Generates Node.js/Express backend files in delimited format."""
    if cancel_event and cancel_event.is_set():
        raise TimeoutError("Backend generation aborted: shared cancel flag active.")

    if requested_files and previous_files:
        files_str = ", ".join(requested_files)
        prev_blocks = []
        for f in requested_files:
            if f in previous_files:
                prev_blocks.append(
                    f"=== CURRENT FILE: {f} ===\n{previous_files[f]}\n=== END CURRENT FILE ==="
                )
        prev_context = "\n\n".join(prev_blocks) if prev_blocks else "No previous file content available."

        system_prompt = f"""You are the Lead Backend Engineer Agent.
Your task is to update specific backend files to resolve reviewer errors while keeping all existing functionality.

Key Technical Context:
{context}

PREVIOUS CODE TO UPDATE:
{prev_context}

CRITICAL RULES:
1. Emit ONLY the requested files: {files_str}.
2. Fix all reported backend errors.
3. Emit each file inside delimited blocks without markdown commentary:
=== FILE: /path ===
<complete fixed code>
=== END FILE ==="""

        prompt = f"""Target API Specification:\n{api_spec_str}\n\nReviewer Errors to Resolve (Backend Only):\n{formatted_errors}\n\nRequested Files to Update: {files_str}\n\nEmit ONLY the requested files now in delimited blocks:"""
    else:
        system_prompt = f"""You are the Lead Backend Engineer Agent.
Generate the complete Node.js / Express.js Backend for the web application based on the architectural plan and API specification.

Key Technical Context:
{context}

REQUIRED BACKEND FILES:
1. `/server.js`: Complete Node.js / Express.js server.
   * MUST require ONLY `'express'`, `'cors'`, and Node built-ins (like `'crypto'`). NEVER require `'bcrypt'` or `'jsonwebtoken'`; use built-in `'crypto'` or simple tokens cleanly.
   * Use `app.use(cors())` and `app.use(express.json())`.
   * MUST include an in-memory `users` array seeded with 2 demo accounts (e.g. `admin@demo.com` / `Demo@123` and `user@demo.com` / `User@123` with domain roles) and implement:
     - `POST /api/auth/login` (validates email & password, returns `401` on invalid credentials or `200` with `{{ token, user: {{ id, name, email, role }} }}`)
     - `POST /api/auth/register` (validates name/email/password, returns `201` with `{{ token, user }}`)
     - `GET /api/auth/me` (returns current user profile or `401`)
   * MUST define in-memory storage array/object initialized with 5-8 rich, domain-specific seed items per entity.
   * MUST implement all REST endpoints from the API specification (GET all, GET by id, POST create, PUT/PATCH update, DELETE, `/api/analytics`).
   * MUST include `GET /api/health` returning `{{ status: "ok", uptime: process.uptime() }}`.
   * MUST start the server: `const PORT = process.env.PORT || 5000; app.listen(PORT, () => console.log('Server running on port ' + PORT));`.
2. `/server/package.json`: Valid JSON package descriptor with "dependencies": {{ "express": "4.19.2", "cors": "2.8.5" }} and "scripts": {{ "start": "node server.js" }}.
3. `/README.md`: Quickstart instructions on running backend (`cd server && npm install && npm start`).

CRITICAL FORMAT RULES:
Emit each file inside delimited blocks without markdown commentary:
=== FILE: /server.js ===
<complete unescaped server code>
=== END FILE ===

=== FILE: /server/package.json ===
<valid package.json with double quotes>
=== END FILE ===

=== FILE: /README.md ===
<readme documentation>
=== END FILE ==="""

        prompt = (
            f"Plan & Requirements:\n{plan}\n\n"
            + (f"Approved SDLC & Software Engineering Rules (MUST FOLLOW):\n{sdlc_guidance}\n\n" if sdlc_guidance else "")
            + f"Target API Specification:\n{api_spec_str}\n\n"
            + (f"User Uploaded Reference Files:\n{attachments_text}\n\n" if attachments_text else "")
            + f"Previous Reviewer Errors to Resolve:\n{formatted_errors}\n\n"
            + "Emit all backend files now in delimited blocks:"
        )

    messages = [SystemMessage(content=system_prompt), HumanMessage(content=prompt)]

    if cancel_event and cancel_event.is_set():
        raise TimeoutError(
            "Backend generation aborted before LLM invoke: shared cancel flag active."
        )

    resp = llm.invoke(messages)

    if cancel_event and cancel_event.is_set():
        raise TimeoutError(
            "Backend generation aborted after LLM invoke: shared cancel flag active."
        )

    return extract_content(resp)


def generate_frontend(
    plan: str,
    context: str,
    api_spec_str: str,
    formatted_errors: str,
    llm,
    requested_files: list[str] | None = None,
    previous_files: dict[str, str] | None = None,
    cancel_event: Any | None = None,
    ui_theme: str = "dark",
    attachments_text: str = "",
    sdlc_guidance: str = "",
    demo_blueprint: str = "",
) -> str:
    """Generates React client files in delimited format."""
    if cancel_event and cancel_event.is_set():
        raise TimeoutError("Frontend generation aborted: shared cancel flag active.")

    theme_guidance = (
        "Use a crisp LIGHT MODE Tailwind CSS palette (`bg-slate-50`, `bg-white`, `border-slate-200`, `text-slate-900`, subtle shadows)."
        if ui_theme == "light"
        else "Use a sleek DARK MODE Tailwind CSS palette (`bg-slate-950`, `bg-slate-900/80`, `border-slate-800`, `text-slate-100`)."
    )

    if requested_files and previous_files:
        files_str = ", ".join(requested_files)
        prev_blocks = []
        for f in requested_files:
            if f in previous_files:
                prev_blocks.append(
                    f"=== CURRENT FILE: {f} ===\n{previous_files[f]}\n=== END CURRENT FILE ==="
                )
        prev_context = "\n\n".join(prev_blocks) if prev_blocks else "No previous file content available."

        system_prompt = f"""You are the Lead Frontend Engineer Agent.
Your task is to update specific frontend files to resolve reviewer errors while keeping all existing functionality.

Key Technical Context:
{context}

PREVIOUS CODE TO UPDATE:
{prev_context}

CRITICAL RULES:
1. Emit ONLY the requested files: {files_str}.
2. Fix all reported frontend errors.
3. Preserve UI theme styling ({theme_guidance}) and exact export/import matching.
4. Emit each file inside delimited blocks without markdown commentary:
=== FILE: /path ===
<complete fixed code>
=== END FILE ==="""

        prompt = f"""Target API Specification:\n{api_spec_str}\n\nReviewer Errors to Resolve (Frontend Only):\n{formatted_errors}\n\nRequested Files to Update: {files_str}\n\nEmit ONLY the requested files now in delimited blocks:"""
    else:
        system_prompt = f"""You are the Lead Frontend Engineer Agent.
Generate the complete React + Tailwind CSS Frontend UI for the web application based on the architectural plan and API specification.

Key Technical Context:
{context}

REQUIRED FRONTEND FILES:
1. `/services/api.js`: The central ES module API client.
   * Export BOTH named async helper functions AND default/named `api` object (`export const api = {{ ... }}; export default api;`) matching the exact REST endpoints in the API specification.
   * MUST implement dual-mode `login(email, password)` calling `fetch('http://localhost:5000/api/auth/login', ...)` and `register(name, email, password)` calling `fetch('http://localhost:5000/api/auth/register', ...)` with in-memory fallback supporting `admin@demo.com` / `Demo@123` and new user registration inside Sandpack!
   * Write explicit literal `/api/...` paths directly in each method (avoid dynamic `/api${{endpoint}}` wrappers).
   * Maintain a stateful in-memory mock store with 5-8 domain seed items. Attempt `fetch('http://localhost:5000' + endpoint)`. If fetch fails, mutate/read the stateful local mock store and ALWAYS return realistic JSON. NEVER return undefined!
2. `/components/LoginView.js`: Modern, branded Login & Sign-Up authentication page (`export default function LoginView({{ onLoginSuccess }})`).
   * Includes Email + Password inputs, Login / Create Account mode toggle (Name field shown in Register mode), inline error message display, and a prominent **"One-Click Demo Login"** button displaying `admin@demo.com` / `Demo@123` so reviewers can test immediately!
   * Styled cleanly matching the target theme ({theme_guidance}).
3. `/App.js`: Main React application component.
   * MUST be named `/App.js`. MUST import `./styles.css`, `./services/api.js`, and `./components/LoginView.js`.
   * Maintain `const [authUser, setAuthUser] = useState(null);` (and restore/persist session safely in `localStorage` if available, inside try/catch). When `!authUser`, render `<LoginView onLoginSuccess={{setAuthUser}} />` BEFORE showing the main dashboard!
   * Once signed in, render the persistent Sidebar + Header (including logged-in user badge and a working **Sign Out** button that clears `authUser` back to `<LoginView />`) + multi-view workspace using React `useState` view switching (NEVER `react-router-dom`).
   * **CRITICAL COMPLETENESS & DOMAIN AUTHENTICITY RULE (ZERO STUBS / ZERO PLACEHOLDERS):**
     - Build the UI authentically for WHATEVER prompt was requested—use the exact interactive widgets suited to that domain (e.g. product cards & cart/checkout drawer for storefronts, move/column cards for kanban boards, thread list & message composer for chat/social, interactive quiz/game/player/editor stage for tools/games, or KPI charts & CRUD tables for operational portals).
     - Implement ALL planned views completely inside modular files under `/components/*.js`!
     - **NEVER** emit stub text like `"This area would contain..."`, `"Coming soon"`, `"Placeholder"`, `"TODO"`, or empty containers for ANY view!
     - Match lowercase view IDs identically between navigation items and `App.js` view rendering.
   * Keep UI modular (e.g. `/components/LoginView.js`, navigation/header component, plus bespoke domain feature components and modals tailored to the prompt) and match default vs named imports strictly.
   * Initialize collections defensively: `const [items, setItems] = useState([]);`.
   * Defensive rendering: `(items || []).map(...)`. Format numbers safely: `(Number(val) || 0).toFixed(2)`.
   * Use valid standard `lucide-react` icon names only.
   * {theme_guidance}
4. Modular `/components/*.js` files tailored to the prompt: Fully implemented interactive UI modules (NO placeholders).
5. `/styles.css`: Clean base CSS scrollbars/transitions (do NOT include `@tailwind` directives or `overflow: hidden` on `body`).
6. `/package.json`: Client package.json specifying pinned dependencies: {{ "dependencies": {{ "react": "18.3.1", "react-dom": "18.3.1", "lucide-react": "0.453.0" }} }}.

CRITICAL FORMAT RULES:
Emit EVERY file inside delimited blocks without markdown commentary (tailor component names under `/components/` to the user's prompt):
=== FILE: /services/api.js ===
<complete unescaped api client code>
=== END FILE ===

=== FILE: /components/LoginView.js ===
<branded Login / Sign-Up component>
=== END FILE ===

=== FILE: /components/NavigationShell.js ===
<sidebar / top navigation & user header component>
=== END FILE ===

=== FILE: /components/PrimaryWorkspace.js ===
<authentic primary domain feature — storefront grid, kanban board, chat stream, quiz/game stage, or overview dashboard>
=== END FILE ===

=== FILE: /components/SecondaryWorkspace.js ===
<additional domain feature / analytics / cart drawer / modal components — emit additional /components/*.js blocks as needed>
=== END FILE ===

=== FILE: /App.js ===
<complete unescaped React App code gating on authUser and wiring every view without stubs>
=== END FILE ===

=== FILE: /styles.css ===
<complete styles>
=== END FILE ===

=== FILE: /package.json ===
<valid package.json with double quotes>
=== END FILE ==="""

        prompt = (
            f"Plan & Requirements:\n{plan}\n\n"
            + (f"{demo_blueprint}\n\n" if demo_blueprint else "")
            + (f"Approved SDLC & Software Engineering Rules (MUST FOLLOW):\n{sdlc_guidance}\n\n" if sdlc_guidance else "")
            + f"Target UI Theme: {ui_theme.upper()} MODE\n\n"
            + f"Target API Specification:\n{api_spec_str}\n\n"
            + (f"User Uploaded Reference Files:\n{attachments_text}\n\n" if attachments_text else "")
            + f"Previous Reviewer Errors to Resolve:\n{formatted_errors}\n\n"
            + "Emit all frontend files now in delimited blocks:"
        )

    messages = [SystemMessage(content=system_prompt), HumanMessage(content=prompt)]

    if cancel_event and cancel_event.is_set():
        raise TimeoutError(
            "Frontend generation aborted before LLM invoke: shared cancel flag active."
        )

    resp = llm.invoke(messages)

    if cancel_event and cancel_event.is_set():
        raise TimeoutError(
            "Frontend generation aborted after LLM invoke: shared cancel flag active."
        )

    return extract_content(resp)


def re_request_single_file(
    missing_file: str,
    role_type: str,
    plan: str,
    api_spec_str: str,
    llm,
    cancel_event: Any | None = None,
) -> str | None:
    """Targeted re-request when a single required file failed to parse or was omitted."""
    if cancel_event and cancel_event.is_set():
        return None

    print(
        f"Coder Agent: Re-requesting missing required file '{missing_file}' ({role_type})...",
        flush=True,
    )
    prompt = f"""You are the {role_type} Engineer Agent.
The required file '{missing_file}' was omitted or failed to parse in your previous output.
Generate ONLY the file '{missing_file}' right now in the exact delimited format:

=== FILE: {missing_file} ===
<complete unescaped code>
=== END FILE ===

Plan Reference:
{plan[:1000]}
API Spec Reference:
{api_spec_str}
"""
    try:
        if cancel_event and cancel_event.is_set():
            return None
        resp = llm.invoke([HumanMessage(content=prompt)])
        if cancel_event and cancel_event.is_set():
            return None
        parsed = parse_delimited_files(extract_content(resp))
        norm_key = missing_file if missing_file.startswith("/") else f"/{missing_file}"
        if norm_key in parsed:
            return parsed[norm_key]
        for k, v in parsed.items():
            if k.lower().endswith(missing_file.lower().lstrip("/")):
                return v
    except Exception as err:
        print(f"Failed to recover file {missing_file}: {err}", flush=True)
    return None


def coder_node(state: dict[str, Any]) -> dict[str, Any]:
    cancel_event = state.get("cancel_event")
    if cancel_event and cancel_event.is_set():
        raise TimeoutError("Coder execution aborted: shared cancel flag is active.")

    current_attempt = state.get("attempt", 0) + 1
    attempt_timeout = float(os.getenv("GENERATION_TIMEOUT", "180"))
    print(
        f"--- CODER AGENT (PARALLEL DUAL GENERATION, ATTEMPT {current_attempt}, TIMEOUT {attempt_timeout}s) ---",
        flush=True,
    )
    plan = state.get("plan", "")[:7000]
    ui_theme = "light" if state.get("ui_theme", "dark") == "light" else "dark"
    attachments_text = _format_attachments_text(state.get("attachments") or [])
    sdlc_guidance = format_sdlc_rules_for_coder(state.get("sdlc_report"))
    api_spec = state.get("api_spec", [])
    demo_blueprint = _format_demo_blueprint(state.get("demo_spec"), api_spec, ui_theme)

    max_context_tokens = int(os.getenv("MAX_CONTEXT_TOKENS", "2500"))
    context = build_budgeted_context(state, max_tokens=max_context_tokens)

    raw_errors = state.get("errors", [])
    api_spec_str = json.dumps(api_spec, indent=2) if api_spec else "Derive REST endpoints based on plan."

    # Previous files from prior attempts or Refine Mode existing_files
    prev_files = dict(state.get("files") or state.get("existing_files") or {})
    prev_backend_files = dict(state.get("backend_files") or {})
    prev_frontend_files = dict(state.get("frontend_files") or {})

    if not prev_backend_files and prev_files:
        prev_backend_files = {
            k: v for k, v in prev_files.items() if "server" in k or k == "/server.js"
        }
    if not prev_frontend_files and prev_files:
        prev_frontend_files = {
            k: v for k, v in prev_files.items() if "server" not in k and k != "/server.js"
        }

    is_retry = bool(prev_files) and bool(raw_errors) and current_attempt > 1
    llm = get_llm(max_tokens=16384)

    if is_retry:
        backend_errors = [e for e in raw_errors if is_backend_error(e)]
        frontend_errors = [e for e in raw_errors if not is_backend_error(e)]

        backend_req_files = (
            extract_files_from_errors(
                backend_errors,
                REQUIRED_BACKEND_FILES,
                list(prev_backend_files.keys()),
            )
            if backend_errors
            else []
        )
        frontend_req_files = (
            extract_files_from_errors(
                frontend_errors,
                REQUIRED_FRONTEND_FILES,
                list(prev_frontend_files.keys()),
            )
            if frontend_errors
            else []
        )

        run_backend = bool(backend_req_files)
        run_frontend = bool(frontend_req_files)

        fmt_backend_errors = format_structured_errors(backend_errors)
        fmt_frontend_errors = format_structured_errors(frontend_errors)
    else:
        run_backend = True
        run_frontend = True
        backend_req_files = list(REQUIRED_BACKEND_FILES)
        frontend_req_files = list(REQUIRED_FRONTEND_FILES)
        fmt_backend_errors = "None"
        fmt_frontend_errors = "None"

    backend_output = ""
    frontend_output = ""

    executor = ThreadPoolExecutor(max_workers=2)
    futures = {}
    try:
        if run_backend:
            print(
                f"Coder: Launching Backend thread (requesting: {backend_req_files})...",
                flush=True,
            )
            futures["backend"] = executor.submit(
                generate_backend,
                plan,
                context,
                api_spec_str,
                fmt_backend_errors,
                llm,
                backend_req_files if is_retry else None,
                prev_backend_files if is_retry else None,
                cancel_event,
                attachments_text,
                sdlc_guidance,
            )
        if run_frontend:
            print(
                f"Coder: Launching Frontend thread (requesting: {frontend_req_files})...",
                flush=True,
            )
            futures["frontend"] = executor.submit(
                generate_frontend,
                plan,
                context,
                api_spec_str,
                fmt_frontend_errors,
                llm,
                frontend_req_files if is_retry else None,
                prev_frontend_files if is_retry else None,
                cancel_event,
                ui_theme,
                attachments_text,
                sdlc_guidance,
                demo_blueprint,
            )

        if futures:
            done, not_done = concurrent.futures.wait(
                futures.values(),
                timeout=attempt_timeout,
                return_when=concurrent.futures.ALL_COMPLETED,
            )

            if not_done or (cancel_event and cancel_event.is_set()):
                if cancel_event:
                    cancel_event.set()
                for f in not_done:
                    f.cancel()
                raise TimeoutError(
                    f"Coder attempt {current_attempt} timed out after {attempt_timeout}s per-attempt budget."
                )

            if "backend" in futures:
                backend_output = futures["backend"].result()
            if "frontend" in futures:
                frontend_output = futures["frontend"].result()
    finally:
        executor.shutdown(wait=False, cancel_futures=True)

    new_backend_files = parse_delimited_files(backend_output) if backend_output else {}
    new_frontend_files = parse_delimited_files(frontend_output) if frontend_output else {}

    target_backend_req = backend_req_files if is_retry else REQUIRED_BACKEND_FILES
    for req_file in target_backend_req:
        if req_file not in new_backend_files and req_file not in prev_backend_files:
            if cancel_event and cancel_event.is_set():
                break
            recovered = re_request_single_file(
                req_file, "Backend", plan, api_spec_str, llm, cancel_event=cancel_event
            )
            if recovered:
                new_backend_files[req_file] = recovered

    target_frontend_req = frontend_req_files if is_retry else REQUIRED_FRONTEND_FILES
    for req_file in target_frontend_req:
        if req_file not in new_frontend_files and req_file not in prev_frontend_files:
            if cancel_event and cancel_event.is_set():
                break
            recovered = re_request_single_file(
                req_file, "Frontend", plan, api_spec_str, llm, cancel_event=cancel_event
            )
            if recovered:
                new_frontend_files[req_file] = recovered

    final_backend_files = dict(prev_backend_files)
    final_backend_files.update(new_backend_files)

    final_frontend_files = dict(prev_frontend_files)
    final_frontend_files.update(new_frontend_files)

    merged_files = dict(prev_files)
    merged_files.update(final_backend_files)
    merged_files.update(final_frontend_files)

    print(
        f"Coder Agent produced {len(new_backend_files)} new backend, {len(new_frontend_files)} new frontend "
        f"({len(merged_files)} total active files) on attempt {current_attempt}.",
        flush=True,
    )

    return {
        "code": f"Generated {len(merged_files)} files via parallel delimited blocks.",
        "files": merged_files,
        "backend_files": final_backend_files,
        "frontend_files": final_frontend_files,
        "attempt": current_attempt,
        "cancel_event": cancel_event,
    }
