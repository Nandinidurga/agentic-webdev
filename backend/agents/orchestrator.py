import base64
import html
import json
import re
from langchain_core.messages import SystemMessage, HumanMessage
from llm_factory import get_llm


ACCENT_PALETTES = {
    "blue": ("#3b82f6", "#6366f1", "#1d4ed8"),
    "emerald": ("#10b981", "#14b8a6", "#047857"),
    "violet": ("#8b5cf6", "#6366f1", "#6d28d9"),
    "amber": ("#f59e0b", "#f97316", "#b45309"),
    "rose": ("#f43f5e", "#ec4899", "#be123c"),
    "cyan": ("#06b6d4", "#3b82f6", "#0e7490"),
}


def _esc(val, max_len: int = 42) -> str:
    text = str(val if val is not None else "")
    if len(text) > max_len:
        text = text[: max_len - 1] + "…"
    return html.escape(text, quote=True)


def _pick_rows_for_view(view: dict, demo_spec: dict, api_spec: list) -> list:
    """Finds the best matching sample rows for a specific view from demo_spec or api_spec."""
    if isinstance(view.get("sampleRows"), list) and view["sampleRows"]:
        return view["sampleRows"][:5]

    view_key = re.sub(r"[^a-z]", "", str(view.get("id") or view.get("title") or "").lower())
    for ep in api_spec or []:
        ep_path = str(ep.get("path", "")).lower()
        sample = ep.get("sampleResponse")
        if view_key and view_key[:4] in ep_path:
            if isinstance(sample, list) and sample and isinstance(sample[0], dict):
                return sample[:5]
            if isinstance(sample, dict):
                for val in sample.values():
                    if isinstance(val, list) and val and isinstance(val[0], dict):
                        return val[:5]
                if "id" in sample:
                    return [sample]

    rows = demo_spec.get("sampleRows") or []
    if rows:
        return rows[:5]

    title = str(view.get("title") or "Record")
    return [
        {"id": "101", "name": f"{title} Item A", "category": "Primary", "status": "Active"},
        {"id": "102", "name": f"{title} Item B", "category": "Standard", "status": "Pending"},
        {"id": "103", "name": f"{title} Item C", "category": "Priority", "status": "Completed"},
        {"id": "104", "name": f"{title} Item D", "category": "Primary", "status": "Active"},
    ]


def render_demo_mockup_svg(
    demo_spec: dict, api_spec: list, active_view_idx: int = 0
) -> str:
    """
    Renders a crisp 1280x760 browser-framed UI mockup picture (as a base64 SVG data URI)
    for the specified view index (dashboard, table, or analytics).
    """
    app_name = _esc(demo_spec.get("appName") or "Full-Stack Studio App", 28)
    tagline = _esc(demo_spec.get("tagline") or "Interactive Full-Stack Web Application", 64)
    accent_key = str(demo_spec.get("accent") or "blue").lower()
    c1, c2, c_dark = ACCENT_PALETTES.get(accent_key, ACCENT_PALETTES["blue"])

    views = demo_spec.get("views") or [
        {"id": "overview", "title": "Overview Dashboard", "layout": "dashboard"},
        {"id": "records", "title": "Records", "layout": "table"},
        {"id": "analytics", "title": "Analytics & Reports", "layout": "analytics"},
    ]
    safe_idx = active_view_idx if 0 <= active_view_idx < len(views) else 0
    active_view = views[safe_idx] if isinstance(views[safe_idx], dict) else {"title": str(views[safe_idx]), "layout": "table"}
    active_title = _esc(active_view.get("title") or "Overview", 26)
    active_desc = _esc(active_view.get("description") or tagline, 68)
    layout = str(active_view.get("layout") or ("dashboard" if safe_idx == 0 else "table")).lower()
    if "analytic" in active_title.lower() or "report" in active_title.lower():
        layout = "analytics"

    kpis = (demo_spec.get("kpis") or [])[:4]
    while len(kpis) < 4:
        kpis.append({"label": f"Metric {len(kpis)+1}", "value": "—", "trend": "Live"})

    rows = _pick_rows_for_view(active_view, demo_spec, api_spec)
    cols = list(rows[0].keys())[:5] if rows and isinstance(rows[0], dict) else ["id", "name", "status"]

    # Sidebar nav items SVG (exact coordinates align with clickable hotspots in DemoPreview.tsx)
    nav_svg = []
    for idx, v in enumerate(views[:6]):
        y = 165 + idx * 44
        title = _esc(v.get("title") if isinstance(v, dict) else str(v), 20)
        if idx == safe_idx:
            nav_svg.append(
                f'<rect x="24" y="{y}" width="192" height="36" rx="10" fill="url(#accentGrad)"/>'
                f'<circle cx="44" cy="{y+18}" r="4.5" fill="#ffffff"/>'
                f'<text x="58" y="{y+22}" fill="#ffffff" font-size="13" font-weight="600">{title}</text>'
            )
        else:
            nav_svg.append(
                f'<rect x="24" y="{y}" width="192" height="36" rx="10" fill="transparent"/>'
                f'<circle cx="44" cy="{y+18}" r="4" fill="#64748b"/>'
                f'<text x="58" y="{y+22}" fill="#94a3b8" font-size="13" font-weight="500">{title}</text>'
            )

    body_svg = []

    if layout == "analytics":
        # Analytics view: 4 KPI cards + Wide Chart + Category Breakdown Bars
        for idx, kpi in enumerate(kpis):
            x = 264 + idx * 246
            label = _esc(kpi.get("label", "KPI"), 22)
            value = _esc(kpi.get("value", "0"), 12)
            trend = _esc(kpi.get("trend", "+10%"), 18)
            body_svg.append(
                f'<rect x="{x}" y="138" width="230" height="100" rx="14" fill="#111827" stroke="#1e293b" stroke-width="1.2"/>'
                f'<text x="{x+18}" y="164" fill="#94a3b8" font-size="12" font-weight="500">{label}</text>'
                f'<text x="{x+18}" y="198" fill="#f8fafc" font-size="24" font-weight="700">{value}</text>'
                f'<text x="{x+18}" y="222" fill="#34d399" font-size="11" font-weight="600">{trend}</text>'
            )

        # Left chart panel
        body_svg.append(
            '<rect x="264" y="256" width="600" height="270" rx="14" fill="#111827" stroke="#1e293b" stroke-width="1.2"/>'
            f'<text x="284" y="286" fill="#f8fafc" font-size="15" font-weight="600">{active_title} — Trend Overview</text>'
            '<line x1="284" y1="484" x2="844" y2="484" stroke="#1e293b" stroke-width="1"/>'
        )
        for i, bh in enumerate([82, 118, 96, 152, 128, 168, 145, 178]):
            bx = 298 + i * 67
            by = 484 - bh
            body_svg.append(
                f'<rect x="{bx}" y="{by}" width="40" height="{bh}" rx="6" fill="url(#accentGrad)" opacity="0.92"/>'
                f'<text x="{bx+10}" y="504" fill="#64748b" font-size="11">W{i+1}</text>'
            )

        # Right category breakdown panel
        body_svg.append(
            '<rect x="882" y="256" width="366" height="270" rx="14" fill="#111827" stroke="#1e293b" stroke-width="1.2"/>'
            '<text x="902" y="286" fill="#f8fafc" font-size="15" font-weight="600">Segment Breakdown</text>'
        )
        segments = [("Primary", 84), ("Recurring", 68), ("Priority", 52), ("Completed", 91)]
        for si, (seg_label, pct) in enumerate(segments):
            sy = 322 + si * 48
            bar_w = int(320 * pct / 100)
            body_svg.append(
                f'<text x="902" y="{sy}" fill="#cbd5e1" font-size="12" font-weight="500">{seg_label}</text>'
                f'<text x="1220" y="{sy}" text-anchor="end" fill="#34d399" font-size="12" font-weight="700">{pct}%</text>'
                f'<rect x="902" y="{sy+10}" width="320" height="10" rx="5" fill="#1e293b"/>'
                f'<rect x="902" y="{sy+10}" width="{bar_w}" height="10" rx="5" fill="url(#accentGrad)"/>'
            )

        # Bottom summary strip
        body_svg.append(
            '<rect x="264" y="544" width="984" height="184" rx="14" fill="#111827" stroke="#1e293b" stroke-width="1.2"/>'
            '<text x="284" y="574" fill="#f8fafc" font-size="14" font-weight="600">REST API Aggregation &amp; Export Summary</text>'
        )
        for ei, ep in enumerate((api_spec or [])[:4]):
            ex = 284 + ei * 240
            body_svg.append(
                f'<rect x="{ex}" y="594" width="224" height="112" rx="10" fill="#0b1120" stroke="#1e293b"/>'
                f'<text x="{ex+14}" y="622" fill="#60a5fa" font-size="11" font-weight="700" font-family="monospace">{_esc(ep.get("method","GET"),6)}</text>'
                f'<text x="{ex+14}" y="646" fill="#f8fafc" font-size="12" font-family="monospace">{_esc(ep.get("path","/api"),24)}</text>'
                f'<text x="{ex+14}" y="676" fill="#64748b" font-size="11">{_esc(ep.get("description","Endpoint"),28)}</text>'
            )

    elif layout == "table" and safe_idx != 0:
        # Dedicated Entity Management View: Filter bar + Action buttons + Rich 5-row Table
        body_svg.append(
            '<rect x="264" y="138" width="984" height="58" rx="12" fill="#111827" stroke="#1e293b" stroke-width="1.2"/>'
            '<rect x="282" y="151" width="260" height="32" rx="8" fill="#0b1120" stroke="#1e293b"/>'
            f'<text x="298" y="171" fill="#64748b" font-size="12">Filter {active_title}...</text>'
        )
        pills = ["All Records", "Active", "Pending", "Completed"]
        for pi, pill in enumerate(pills):
            px = 562 + pi * 102
            bg = "url(#accentGrad)" if pi == 0 else "#1e293b"
            tc = "#ffffff" if pi == 0 else "#94a3b8"
            body_svg.append(
                f'<rect x="{px}" y="151" width="94" height="32" rx="8" fill="{bg}"/>'
                f'<text x="{px+47}" y="171" text-anchor="middle" fill="{tc}" font-size="11.5" font-weight="600">{pill}</text>'
            )
        body_svg.append(
            f'<rect x="1098" y="151" width="132" height="32" rx="8" fill="url(#accentGrad)"/>'
            f'<text x="1164" y="171" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="700">+ Add {_esc(active_title.split()[0], 10)}</text>'
        )

        # Main Entity Data Table Container
        body_svg.append(
            '<rect x="264" y="214" width="984" height="514" rx="14" fill="#111827" stroke="#1e293b" stroke-width="1.2"/>'
            f'<text x="284" y="246" fill="#f8fafc" font-size="15" font-weight="600">{active_title} Directory</text>'
            '<text x="1224" y="246" text-anchor="end" fill="#64748b" font-size="11.5">CRUD + Modal Form Ready</text>'
        )

        col_step = int(800 / max(len(cols), 1))
        for ci, col in enumerate(cols):
            cx = 284 + ci * col_step
            body_svg.append(
                f'<text x="{cx}" y="282" fill="#64748b" font-size="11" font-weight="700">{_esc(col.upper(), 16)}</text>'
            )
        body_svg.append('<text x="1156" y="282" fill="#64748b" font-size="11" font-weight="700">ACTIONS</text>')

        display_rows = (rows * 2)[:5]
        for ri, row in enumerate(display_rows):
            ry = 336 + ri * 74
            body_svg.append(
                f'<line x1="264" y1="{ry-30}" x2="1248" y2="{ry-30}" stroke="#1e293b" stroke-width="1"/>'
            )
            for ci, col in enumerate(cols):
                cx = 284 + ci * col_step
                cell_val = _esc(row.get(col, "—") if isinstance(row, dict) else "—", 20)
                if ci == len(cols) - 1:
                    body_svg.append(
                        f'<rect x="{cx}" y="{ry-16}" width="92" height="24" rx="12" fill="#064e3b" opacity="0.75"/>'
                        f'<text x="{cx+46}" y="{ry}" text-anchor="middle" fill="#34d399" font-size="11" font-weight="600">{cell_val}</text>'
                    )
                else:
                    body_svg.append(
                        f'<text x="{cx}" y="{ry}" fill="#e2e8f0" font-size="12.5" font-weight="500">{cell_val}</text>'
                    )
            body_svg.append(
                f'<rect x="1126" y="{ry-16}" width="48" height="24" rx="6" fill="#1e293b"/>'
                f'<text x="1150" y="{ry}" text-anchor="middle" fill="#93c5fd" font-size="11">Edit</text>'
                f'<rect x="1182" y="{ry-16}" width="52" height="24" rx="6" fill="#450a0a"/>'
                f'<text x="1208" y="{ry}" text-anchor="middle" fill="#fca5a5" font-size="11">Del</text>'
            )

    else:
        # Overview Dashboard View
        for idx, kpi in enumerate(kpis):
            x = 264 + idx * 246
            label = _esc(kpi.get("label", "KPI"), 22)
            value = _esc(kpi.get("value", "0"), 12)
            trend = _esc(kpi.get("trend", "+10%"), 18)
            body_svg.append(
                f'<rect x="{x}" y="138" width="230" height="106" rx="14" fill="#111827" stroke="#1e293b" stroke-width="1.2"/>'
                f'<text x="{x+18}" y="166" fill="#94a3b8" font-size="12" font-weight="500">{label}</text>'
                f'<text x="{x+18}" y="202" fill="#f8fafc" font-size="24" font-weight="700">{value}</text>'
                f'<rect x="{x+18}" y="214" width="110" height="18" rx="9" fill="#064e3b" opacity="0.7"/>'
                f'<text x="{x+28}" y="227" fill="#34d399" font-size="10.5" font-weight="600">{trend}</text>'
            )

        body_svg.append(
            '<rect x="264" y="264" width="564" height="210" rx="14" fill="#111827" stroke="#1e293b" stroke-width="1.2"/>'
            '<text x="284" y="294" fill="#f8fafc" font-size="14" font-weight="600">Activity &amp; Performance Analytics</text>'
            '<text x="740" y="294" fill="#64748b" font-size="11">Last 7 Periods</text>'
            '<line x1="284" y1="434" x2="808" y2="434" stroke="#1e293b" stroke-width="1"/>'
        )
        for i, bh in enumerate([64, 96, 78, 124, 88, 112, 134]):
            bx = 294 + i * 74
            by = 434 - bh
            body_svg.append(
                f'<rect x="{bx}" y="{by}" width="44" height="{bh}" rx="7" fill="url(#accentGrad)" opacity="0.9"/>'
                f'<text x="{bx+14}" y="454" fill="#64748b" font-size="11">D{i+1}</text>'
            )

        body_svg.append(
            '<rect x="846" y="264" width="402" height="210" rx="14" fill="#111827" stroke="#1e293b" stroke-width="1.2"/>'
            '<text x="866" y="294" fill="#f8fafc" font-size="14" font-weight="600">Backend REST API Preview</text>'
            '<text x="1162" y="294" fill="#64748b" font-size="11">Port 5000</text>'
        )
        for idx, ep in enumerate((api_spec or [])[:4]):
            ey = 330 + idx * 32
            method = _esc(ep.get("method", "GET"), 6)
            path = _esc(ep.get("path", "/api"), 24)
            body_svg.append(
                f'<rect x="866" y="{ey}" width="48" height="20" rx="5" fill="{c_dark}" opacity="0.55"/>'
                f'<text x="874" y="{ey+14}" fill="#e2e8f0" font-size="10" font-weight="700" font-family="monospace">{method}</text>'
                f'<text x="924" y="{ey+14}" fill="#cbd5e1" font-size="11.5" font-family="monospace">{path}</text>'
            )

        body_svg.append(
            '<rect x="264" y="492" width="984" height="236" rx="14" fill="#111827" stroke="#1e293b" stroke-width="1.2"/>'
            '<text x="284" y="514" fill="#f8fafc" font-size="13.5" font-weight="600">Live Domain Data Preview</text>'
        )
        col_step = int(940 / max(len(cols), 1))
        for ci, col in enumerate(cols):
            cx = 284 + ci * col_step
            body_svg.append(
                f'<text x="{cx}" y="536" fill="#64748b" font-size="11" font-weight="700">{_esc(col.upper(), 16)}</text>'
            )
        for ri, row in enumerate(rows[:3]):
            ry = 576 + ri * 46
            body_svg.append(
                f'<line x1="264" y1="{ry-22}" x2="1232" y2="{ry-22}" stroke="#1e293b" stroke-width="1"/>'
            )
            for ci, col in enumerate(cols):
                cx = 284 + ci * col_step
                cell_val = _esc(row.get(col, "—") if isinstance(row, dict) else "—", 22)
                fill = "#34d399" if ci == len(cols) - 1 else "#e2e8f0"
                body_svg.append(
                    f'<text x="{cx}" y="{ry}" fill="{fill}" font-size="12.5" font-weight="500">{cell_val}</text>'
                )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="760" viewBox="0 0 1280 760" font-family="Inter, Segoe UI, system-ui, sans-serif">
  <defs>
    <linearGradient id="accentGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#090d16"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
  </defs>

  <rect width="1280" height="760" rx="16" fill="url(#bgGrad)"/>
  <rect x="0" y="0" width="1280" height="44" rx="16" fill="#111827"/>
  <rect x="0" y="28" width="1280" height="16" fill="#111827"/>
  <line x1="0" y1="44" x2="1280" y2="44" stroke="#1e293b" stroke-width="1"/>
  <circle cx="24" cy="22" r="6" fill="#ef4444"/>
  <circle cx="44" cy="22" r="6" fill="#f59e0b"/>
  <circle cx="64" cy="22" r="6" fill="#10b981"/>
  <rect x="380" y="10" width="520" height="24" rx="8" fill="#0b1120" stroke="#1e293b"/>
  <text x="640" y="26" text-anchor="middle" fill="#94a3b8" font-size="11.5" font-family="monospace">https://preview.agentic-ide.local/{_esc(app_name.lower().replace(' ', '-'), 20)}/{_esc(str(active_view.get('id', 'view')), 16)}</text>
  <rect x="1136" y="11" width="122" height="22" rx="11" fill="{c_dark}" opacity="0.7"/>
  <text x="1197" y="26" text-anchor="middle" fill="#ffffff" font-size="10.5" font-weight="700">UI DEMO PICTURE</text>

  <rect x="0" y="44" width="240" height="716" fill="#0d1322"/>
  <line x1="240" y1="44" x2="240" y2="760" stroke="#1e293b" stroke-width="1"/>
  <rect x="24" y="68" width="36" height="36" rx="10" fill="url(#accentGrad)"/>
  <text x="42" y="92" text-anchor="middle" fill="#ffffff" font-size="16" font-weight="800">{_esc(app_name[:1], 1)}</text>
  <text x="70" y="84" fill="#f8fafc" font-size="14" font-weight="700">{app_name}</text>
  <text x="70" y="101" fill="#64748b" font-size="11">Full-Stack Suite</text>

  {''.join(nav_svg)}

  <rect x="24" y="672" width="192" height="62" rx="12" fill="#111827" stroke="#1e293b"/>
  <circle cx="42" cy="694" r="4" fill="#10b981"/>
  <text x="54" y="698" fill="#34d399" font-size="11" font-weight="600">Express + React Ready</text>
  <text x="36" y="718" fill="#64748b" font-size="10.5">{len(api_spec or [])} REST APIs Planned</text>

  <rect x="240" y="44" width="1040" height="74" fill="#0b101d"/>
  <line x1="240" y1="118" x2="1280" y2="118" stroke="#1e293b" stroke-width="1"/>
  <text x="264" y="78" fill="#f8fafc" font-size="19" font-weight="700">{active_title}</text>
  <text x="264" y="99" fill="#94a3b8" font-size="12">{active_desc}</text>
  <rect x="910" y="63" width="200" height="36" rx="10" fill="#111827" stroke="#1e293b"/>
  <text x="928" y="85" fill="#64748b" font-size="12">Search records...</text>
  <rect x="1124" y="63" width="124" height="36" rx="10" fill="url(#accentGrad)"/>
  <text x="1186" y="85" text-anchor="middle" fill="#ffffff" font-size="12.5" font-weight="700">+ New Record</text>

  {''.join(body_svg)}
</svg>'''

    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def render_all_demo_images(demo_spec: dict, api_spec: list) -> dict:
    """Renders one distinct SVG demo picture per UI view in demo_spec."""
    views = demo_spec.get("views") or [{"id": "overview", "title": "Overview"}]
    images = {}
    for idx, view in enumerate(views[:6]):
        view_id = str(view.get("id") or f"view_{idx}") if isinstance(view, dict) else f"view_{idx}"
        images[view_id] = render_demo_mockup_svg(demo_spec, api_spec, active_view_idx=idx)
    return images


def _build_fallback_demo_spec(prompt: str, api_spec: list) -> dict:
    """Derives a clean UI demo spec from prompt & api_spec if LLM omits json:demo_spec."""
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

    title_words = [
        w
        for w in re.sub(r"[^a-zA-Z0-9\s]", " ", prompt).split()
        if w.lower() not in ("build", "a", "an", "the", "with", "and", "for")
    ]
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
            "demo_image": state.get("demo_image") or "",
            "demo_images": state.get("demo_images") or {},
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
   - Visual Design System: Define a cohesive Tailwind CSS theme (dark or light palette, accent color from: blue, emerald, violet, amber, rose, cyan; card surfaces, semantic status pills, typography).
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

   Second, provide a `json:demo_spec` block summarizing the visual UI demo pictures shown to the user before full generation:
   ```json:demo_spec
   {
     "appName": "Short Domain App Name",
     "tagline": "One-sentence summary of the app",
     "accent": "emerald",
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

    demo_images = render_all_demo_images(demo_spec, api_spec)
    first_view_id = next(iter(demo_images.keys()), "overview")
    demo_image = demo_images.get(first_view_id, "")

    print(
        f"Orchestrator identified {len(api_spec)} API endpoints and rendered {len(demo_images)} clickable UI demo pictures.",
        flush=True,
    )

    return {
        "plan": content,
        "api_spec": api_spec,
        "demo_spec": demo_spec,
        "demo_image": demo_image,
        "demo_images": demo_images,
        "iteration": state.get("iteration", 0),
    }
