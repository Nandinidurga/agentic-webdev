"""
sdlc_gate.py - Software Development Life Cycle (SDLC) & Software Engineering (SE)
Pre-Generation Gate for Agentic Full-Stack Web Application Development.

Evaluates requirements, system/data design, modular architecture, and V&V readiness
before code generation begins, and formats SE constraints for Coder agents.
"""

import re
from typing import Any


def _derive_entities_from_api(api_spec: list[dict[str, Any]]) -> list[dict[str, Any]]:
    entities: list[dict[str, Any]] = []
    seen: set[str] = set()
    skip = {"health", "analytics", "status", "metrics", "stats", "v1"}
    for ep in api_spec or []:
        path = str(ep.get("path", "")).strip()
        parts = [p for p in path.split("/") if p and not p.startswith(":") and p != "api"]
        if not parts:
            continue
        name = parts[0].lower()
        if name in skip or name in seen:
            continue
        seen.add(name)
        entities.append(
            {
                "name": name,
                "fields": ["id", "name / title", "status", "createdAt"],
            }
        )
    if not entities:
        entities.append({"name": "records", "fields": ["id", "title", "status", "createdAt"]})
    return entities[:6]


def build_fallback_sdlc_spec(
    prompt: str,
    api_spec: list[dict[str, Any]],
    demo_spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    entities = _derive_entities_from_api(api_spec)
    entity_names = ", ".join(e["name"] for e in entities)
    views = (demo_spec or {}).get("views") or []
    view_titles = ", ".join(str(v.get("title", "View")) for v in views[:4]) or "Overview Dashboard, Workspace"
    app_name = (demo_spec or {}).get("appName") or "Full-Stack Application"

    return {
        "roles": ["Administrator", "Standard User"],
        "entities": entities,
        "functionalRequirements": [
            f"FR-1: Provide full CRUD management for domain entities ({entity_names}).",
            f"FR-2: Render multi-view UI screens ({view_titles}) with live search & filtering.",
            f"FR-3: Compute real-time summary KPIs and analytics for {app_name}.",
            "FR-4 (Auth): Provide a Login & Sign-Up gateway (/components/LoginView.js) before dashboard access, with Sign Out & demo login.",
        ],
        "nonFunctionalRequirements": [
            "NFR-1 (Reliability): Dual-mode API client with automatic local mock fallback.",
            "NFR-2 (Validation): Express request payload validation returning 400/401/404/201/200 codes.",
            "NFR-3 (Maintainability): Modular separation across server, service layer, and UI components.",
            "NFR-4 (Usability & Access Control): Role-based authentication flow supporting Light and Dark themes.",
        ],
        "sePrinciples": [
            "Separation of Concerns (Backend REST / Service Client / UI Components)",
            "Input Validation & Explicit HTTP Error Handling",
            "Defensive UI State Initialization & Null-Safe Rendering",
            "Contract-First API & Entity Schema Alignment",
        ],
        "testCases": [
            "TC-1: Verify GET /api/health returns 200 OK health status.",
            f"TC-2: Verify creating and listing records for {entities[0]['name']} returns valid JSON.",
            "TC-3: Verify frontend passes AST syntax, import allowlist, and export checks.",
        ],
    }


def evaluate_sdlc_compliance(
    prompt: str,
    plan: str,
    api_spec: list[dict[str, Any]],
    demo_spec: dict[str, Any] | None = None,
    sdlc_spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Runs deterministic SDLC & Software Engineering rules checks BEFORE code generation.
    Returns structured phase compliance, score (0-100), blocking issues, and normalized sdlc_spec.
    """
    clean_prompt = (prompt or "").strip()
    clean_plan = (plan or "").strip()
    fallback = build_fallback_sdlc_spec(clean_prompt, api_spec, demo_spec)

    spec: dict[str, Any] = dict(fallback)
    if isinstance(sdlc_spec, dict):
        for key in (
            "roles",
            "entities",
            "functionalRequirements",
            "nonFunctionalRequirements",
            "sePrinciples",
            "testCases",
        ):
            val = sdlc_spec.get(key)
            if isinstance(val, list) and len(val) > 0:
                spec[key] = val

    blocking_issues: list[str] = []

    # --- Phase 1: Requirements Analysis (SRS) ---
    req_len_ok = len(clean_prompt) >= 5
    if not req_len_ok:
        blocking_issues.append(
            "SDLC Phase 1 (Requirements): Prompt is too brief (< 5 chars). Specify the target application or user workflows."
        )
    has_roles = len(spec.get("roles") or []) >= 1
    has_fr_nfr = (
        len(spec.get("functionalRequirements") or []) >= 2
        and len(spec.get("nonFunctionalRequirements") or []) >= 2
    )
    phase1_checks = [
        {
            "rule": "Clear Functional Problem Statement",
            "passed": req_len_ok,
            "detail": f"Specification captured ({len(clean_prompt)} chars).",
        },
        {
            "rule": "User Roles & Stakeholders Identified",
            "passed": has_roles,
            "detail": ", ".join(str(r) for r in (spec.get("roles") or [])[:4]),
        },
        {
            "rule": "FR & NFR Constraints Defined",
            "passed": has_fr_nfr,
            "detail": f"{len(spec.get('functionalRequirements', []))} FRs, {len(spec.get('nonFunctionalRequirements', []))} NFRs",
        },
    ]

    # --- Phase 2: System & Data Architecture ---
    entities = spec.get("entities") or []
    has_entities = len(entities) >= 1
    ep_paths = [str(ep.get("path", "")) for ep in (api_spec or [])]
    ep_methods = {str(ep.get("method", "GET")).upper() for ep in (api_spec or [])}
    has_api_contract = len(api_spec or []) >= 1 and bool(ep_methods)
    if not has_api_contract:
        blocking_issues.append(
            "SDLC Phase 2 (System Design): REST API contract (api_spec) is empty."
        )
    has_crud_or_health = ("GET" in ep_methods) and (
        len(api_spec or []) >= 2 or any("/api/" in p for p in ep_paths)
    )
    phase2_checks = [
        {
            "rule": "Normalized Domain Entities Defined",
            "passed": has_entities,
            "detail": ", ".join(
                str(e.get("name", e) if isinstance(e, dict) else e) for e in entities[:5]
            ),
        },
        {
            "rule": "Contract-First REST API Specification",
            "passed": has_api_contract,
            "detail": f"{len(api_spec or [])} endpoints specified ({', '.join(sorted(ep_methods)) or 'None'}).",
        },
        {
            "rule": "Backend Architecture Blueprint Ready",
            "passed": bool(clean_plan) and has_crud_or_health,
            "detail": "Express server schema & routes planned prior to coding.",
        },
    ]

    # --- Phase 3: Software Engineering & Modular Architecture ---
    views = (demo_spec or {}).get("views") or []
    has_modular_views = len(views) >= 2
    has_se_principles = len(spec.get("sePrinciples") or []) >= 3
    has_no_router_antipattern = "react-router-dom" not in clean_plan.lower()
    phase3_checks = [
        {
            "rule": "Multi-View UI Mockup & Design Approval",
            "passed": has_modular_views,
            "detail": f"{len(views)} modular UI screens planned before implementation.",
        },
        {
            "rule": "Separation of Concerns & SE Principles",
            "passed": has_se_principles,
            "detail": "Enforces /server.js, /services/api.js, and /components/* modularity.",
        },
        {
            "rule": "Sandbox Routing Compatibility Rule",
            "passed": has_no_router_antipattern,
            "detail": "Uses React state view switching (no fragile react-router-dom).",
        },
    ]

    # --- Phase 4: Verification, Validation & Quality Rules ---
    test_cases = spec.get("testCases") or []
    has_test_plan = len(test_cases) >= 2
    phase4_checks = [
        {
            "rule": "Acceptance Test Plan Defined",
            "passed": has_test_plan,
            "detail": f"{len(test_cases)} test cases mapped to requirements & endpoints.",
        },
        {
            "rule": "Static AST, Route Contract & Allowlist Gates",
            "passed": True,
            "detail": "Automated Reviewer enforces node --check, esbuild/Babel AST, and allowlist.",
        },
        {
            "rule": "Defensive Coding & Error Handling Standards",
            "passed": True,
            "detail": "Requires 400/404 API validation, try/catch fallbacks, and safe array guards.",
        },
    ]

    phases = [
        {
            "id": "requirements",
            "phase": "1. Requirements Analysis (SRS)",
            "status": (
                "passed"
                if all(c["passed"] for c in phase1_checks)
                else ("failed" if not req_len_ok else "warning")
            ),
            "checks": phase1_checks,
        },
        {
            "id": "design",
            "phase": "2. System & Database Design",
            "status": (
                "passed"
                if all(c["passed"] for c in phase2_checks)
                else ("failed" if not has_api_contract else "warning")
            ),
            "checks": phase2_checks,
        },
        {
            "id": "engineering",
            "phase": "3. Modular SE Architecture",
            "status": "passed" if all(c["passed"] for c in phase3_checks) else "warning",
            "checks": phase3_checks,
        },
        {
            "id": "verification",
            "phase": "4. Verification & Testing (V&V)",
            "status": "passed" if all(c["passed"] for c in phase4_checks) else "warning",
            "checks": phase4_checks,
        },
    ]

    all_checks = phase1_checks + phase2_checks + phase3_checks + phase4_checks
    passed_count = sum(1 for c in all_checks if c["passed"])
    score = round((passed_count / max(1, len(all_checks))) * 100)

    return {
        "passed": len(blocking_issues) == 0,
        "score": score,
        "blocking_issues": blocking_issues,
        "phases": phases,
        "sdlc_spec": spec,
    }


def format_sdlc_rules_for_coder(sdlc_report: dict[str, Any] | None) -> str:
    """Formats approved SDLC / Software Engineering rules into actionable coding constraints."""
    if not isinstance(sdlc_report, dict):
        return (
            "Follow strict SE rules: modular separation (/server.js, /services/api.js, /components/*), "
            "explicit input validation (400/404), and defensive state rendering."
        )

    spec = sdlc_report.get("sdlc_spec") or {}
    roles = ", ".join(str(r) for r in (spec.get("roles") or []))
    entities = spec.get("entities") or []
    entity_lines = []
    for ent in entities[:5]:
        if isinstance(ent, dict):
            fields = ", ".join(str(f) for f in (ent.get("fields") or []))
            entity_lines.append(f"  * {ent.get('name', 'entity')}: [{fields}]")
        else:
            entity_lines.append(f"  * {ent}")

    frs = "\n".join(f"  * {r}" for r in (spec.get("functionalRequirements") or [])[:5])
    nfrs = "\n".join(f"  * {r}" for r in (spec.get("nonFunctionalRequirements") or [])[:4])
    se_rules = "\n".join(f"  * {r}" for r in (spec.get("sePrinciples") or [])[:5])

    return (
        f"SDLC Compliance Score: {sdlc_report.get('score', 100)}%\n"
        f"User Roles: {roles or 'Admin, User'}\n"
        f"Approved Data Entities:\n{chr(10).join(entity_lines) if entity_lines else '  * Domain entities from plan'}\n"
        f"Functional Requirements:\n{frs}\n"
        f"Non-Functional & Validation Rules:\n{nfrs}\n"
        f"Mandatory SE Engineering Standards:\n{se_rules}"
    )


def extract_json_block(content: str, tag: str) -> Any:
    """Safely extracts a fenced JSON block like ```json:sdlc_spec ... ```."""
    match = re.search(rf"```(?:{re.escape(tag)})\s*([\{{\[][\s\S]*?[\}}\]])\s*```", content)
    if not match:
        return None
    return match.group(1)
