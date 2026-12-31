import base64
import html
import json
import os
import re

from agents.sdlc_gate import evaluate_sdlc_compliance
from langchain_core.messages import HumanMessage, SystemMessage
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
    demo_spec: dict, api_spec: list, active_view_idx: int = 0, ui_theme: str = "dark"
) -> str:
    """
    Renders a crisp 1280x760 browser-framed UI mockup picture (as a base64 SVG data URI)
    for the specified view index in either dark or light mode.
    """
    is_light = str(ui_theme).lower() == "light"
    app_name = _esc(demo_spec.get("appName") or "Full-Stack Studio App", 28)
    tagline = _esc(demo_spec.get("tagline") or "Interactive Full-Stack Web Application", 64)
    accent_key = str(demo_spec.get("accent") or "blue").lower()
    c1, c2, c_dark = ACCENT_PALETTES.get(accent_key, ACCENT_PALETTES["blue"])

    # Theme tokens
    bg_a = "#f8fafc" if is_light else "#090d16"
    bg_b = "#f1f5f9" if is_light else "#0f172a"
    chrome_bg = "#e2e8f0" if is_light else "#111827"
    sidebar_bg = "#ffffff" if is_light else "#0d1322"
    header_bg = "#ffffff" if is_light else "#0b101d"
    card_bg = "#ffffff" if is_light else "#111827"
    input_bg = "#f8fafc" if is_light else "#0b1120"
    border_col = "#e2e8f0" if is_light else "#1e293b"
    text_primary = "#0f172a" if is_light else "#f8fafc"
    text_secondary = "#334155" if is_light else "#e2e8f0"
    text_muted = "#64748b" if is_light else "#94a3b8"
    trend_bg = "#d1fae5" if is_light else "#064e3b"
    trend_fg = "#047857" if is_light else "#34d399"
    pill_inactive = "#e2e8f0" if is_light else "#1e293b"
    edit_bg = "#e0f2fe" if is_light else "#1e293b"
    edit_fg = "#0369a1" if is_light else "#93c5fd"
    del_bg = "#fee2e2" if is_light else "#450a0a"
    del_fg = "#b91c1c" if is_light else "#fca5a5"
    method_fg = "#1d4ed8" if is_light else "#60a5fa"

    views = demo_spec.get("views") or [
        {"id": "overview", "title": "Overview Dashboard", "layout": "dashboard"},
        {"id": "records", "title": "Records", "layout": "table"},
        {"id": "analytics", "title": "Analytics & Reports", "layout": "analytics"},
    ]
    safe_idx = active_view_idx if 0 <= active_view_idx < len(views) else 0
    active_view = (
        views[safe_idx]
        if isinstance(views[safe_idx], dict)
        else {"title": str(views[safe_idx]), "layout": "table"}
    )
    active_title = _esc(active_view.get("title") or "Overview", 26)
    active_desc = _esc(active_view.get("description") or tagline, 68)
    raw_layout = str(active_view.get("layout") or ("dashboard" if safe_idx == 0 else "table")).lower()
    if "login" in str(active_view.get("id", "")).lower() or raw_layout in ("auth", "login"):
        layout = "auth"
    elif raw_layout in ("storefront", "catalog", "shop", "marketplace", "grid"):
        layout = "storefront"
    elif raw_layout in ("kanban", "board", "workflow"):
        layout = "kanban"
    elif raw_layout in ("feed", "chat", "social", "forum", "messages", "community"):
        layout = "feed"
    elif raw_layout in ("interactive", "quiz", "game", "player", "tool", "editor", "workspace", "calendar"):
        layout = "interactive"
    elif raw_layout == "analytics" or (
        raw_layout not in ("storefront", "kanban", "feed", "interactive", "dashboard")
        and ("analytic" in active_title.lower() or "report" in active_title.lower())
    ):
        layout = "analytics"
    elif raw_layout == "table":
        layout = "table"
    else:
        layout = "dashboard"

    kpis = (demo_spec.get("kpis") or [])[:4]
    while len(kpis) < 4:
        kpis.append({"label": f"Metric {len(kpis)+1}", "value": "—", "trend": "Live"})

    rows = _pick_rows_for_view(active_view, demo_spec, api_spec)
    cols = list(rows[0].keys())[:5] if rows and isinstance(rows[0], dict) else ["id", "name", "status"]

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
                f'<circle cx="44" cy="{y+18}" r="4" fill="{text_muted}"/>'
                f'<text x="58" y="{y+22}" fill="{text_muted}" font-size="13" font-weight="500">{title}</text>'
            )

    body_svg = []

    if layout == "auth":
        body_svg.append(
            f'<rect x="460" y="164" width="600" height="520" rx="20" fill="{card_bg}" stroke="{border_col}" stroke-width="1.5"/>'
            f'<rect x="720" y="196" width="80" height="10" rx="5" fill="url(#accentGrad)"/>'
            f'<text x="760" y="242" text-anchor="middle" fill="{text_primary}" font-size="22" font-weight="700">Welcome to {app_name}</text>'
            f'<text x="760" y="268" text-anchor="middle" fill="{text_muted}" font-size="12.5">Sign in or create an account to access the workspace</text>'
            f'<rect x="520" y="294" width="236" height="36" rx="10" fill="url(#accentGrad)"/>'
            f'<text x="638" y="317" text-anchor="middle" fill="#ffffff" font-size="12.5" font-weight="700">Sign In</text>'
            f'<rect x="764" y="294" width="236" height="36" rx="10" fill="{input_bg}" stroke="{border_col}"/>'
            f'<text x="882" y="317" text-anchor="middle" fill="{text_muted}" font-size="12.5" font-weight="600">Create Account</text>'
            f'<text x="520" y="362" fill="{text_secondary}" font-size="11.5" font-weight="600">Email Address</text>'
            f'<rect x="520" y="372" width="480" height="42" rx="10" fill="{input_bg}" stroke="{border_col}"/>'
            f'<text x="536" y="398" fill="{text_primary}" font-size="12.5" font-family="monospace">admin@demo.com</text>'
            f'<text x="520" y="444" fill="{text_secondary}" font-size="11.5" font-weight="600">Password</text>'
            f'<rect x="520" y="454" width="480" height="42" rx="10" fill="{input_bg}" stroke="{border_col}"/>'
            f'<text x="536" y="480" fill="{text_primary}" font-size="14" font-family="monospace">••••••••</text>'
            f'<rect x="520" y="520" width="480" height="44" rx="12" fill="url(#accentGrad)"/>'
            f'<text x="760" y="547" text-anchor="middle" fill="#ffffff" font-size="13.5" font-weight="700">Sign In to Workspace</text>'
            f'<rect x="520" y="580" width="480" height="40" rx="10" fill="{trend_bg}" opacity="0.85"/>'
            f'<text x="760" y="605" text-anchor="middle" fill="{trend_fg}" font-size="12" font-weight="600">One-Click Demo Login (admin@demo.com / Demo@123)</text>'
            f'<text x="760" y="652" text-anchor="middle" fill="{text_muted}" font-size="11">Backed by POST /api/auth/login &amp; /api/auth/register</text>'
        )

    elif layout == "storefront":
        body_svg.append(
            f'<rect x="264" y="138" width="984" height="54" rx="12" fill="{card_bg}" stroke="{border_col}"/>'
            f'<rect x="282" y="149" width="320" height="32" rx="8" fill="{input_bg}" stroke="{border_col}"/>'
            f'<text x="298" y="169" fill="{text_muted}" font-size="12">Search {active_title}...</text>'
            f'<rect x="1080" y="149" width="148" height="32" rx="8" fill="url(#accentGrad)"/>'
            f'<text x="1154" y="169" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="700">Active Cart (2)</text>'
        )
        card_items = (rows * 2)[:6]
        for ci, item in enumerate(card_items):
            col_i = ci % 3
            row_i = ci // 3
            cx = 264 + col_i * 334
            cy = 210 + row_i * 256
            item_vals = list(item.values()) if isinstance(item, dict) else [f"Item {ci+1}"]
            title_txt = _esc(item.get("name") or item.get("title") or (item_vals[1] if len(item_vals) > 1 else item_vals[0]), 22)
            sub_txt = _esc(item.get("category") or item.get("description") or item.get("status") or "Featured", 26)
            price_txt = _esc(item.get("price") or item.get("metric") or item.get("status") or "$29.00", 14)
            body_svg.append(
                f'<rect x="{cx}" y="{cy}" width="316" height="236" rx="14" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
                f'<rect x="{cx+16}" y="{cy+16}" width="284" height="104" rx="10" fill="{input_bg}" stroke="{border_col}"/>'
                f'<rect x="{cx+26}" y="{cy+26}" width="72" height="20" rx="10" fill="{trend_bg}"/>'
                f'<text x="{cx+62}" y="{cy+40}" text-anchor="middle" fill="{trend_fg}" font-size="10" font-weight="700">{price_txt}</text>'
                f'<text x="{cx+18}" y="{cy+146}" fill="{text_primary}" font-size="14" font-weight="700">{title_txt}</text>'
                f'<text x="{cx+18}" y="{cy+168}" fill="{text_muted}" font-size="11.5">{sub_txt}</text>'
                f'<rect x="{cx+16}" y="{cy+186}" width="284" height="34" rx="9" fill="url(#accentGrad)"/>'
                f'<text x="{cx+158}" y="{cy+207}" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="700">Select / Add</text>'
            )

    elif layout == "kanban":
        stage_names = ["Backlog / Queue", "In Progress", "Completed / Ready"]
        for si, stitle in enumerate(stage_names):
            sx = 264 + si * 334
            body_svg.append(
                f'<rect x="{sx}" y="138" width="316" height="588" rx="14" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
                f'<text x="{sx+18}" y="168" fill="{text_primary}" font-size="13.5" font-weight="700">{stitle}</text>'
                f'<rect x="{sx+260}" y="150" width="38" height="22" rx="11" fill="{pill_inactive}"/>'
                f'<text x="{sx+279}" y="165" text-anchor="middle" fill="{text_secondary}" font-size="11" font-weight="700">{2 + (si % 2)}</text>'
            )
            for ci in range(3):
                cy = 192 + ci * 168
                row = rows[(si + ci) % max(len(rows), 1)] if rows else {}
                cname = _esc(row.get("name") or row.get("title") or f"Workflow Card {si+1}.{ci+1}", 24)
                cmeta = _esc(row.get("category") or row.get("assignee") or row.get("status") or "Interactive Card", 26)
                body_svg.append(
                    f'<rect x="{sx+14}" y="{cy}" width="288" height="148" rx="12" fill="{input_bg}" stroke="{border_col}"/>'
                    f'<rect x="{sx+28}" y="{cy+16}" width="78" height="20" rx="8" fill="{trend_bg}"/>'
                    f'<text x="{sx+67}" y="{cy+30}" text-anchor="middle" fill="{trend_fg}" font-size="10" font-weight="700">{_esc(stitle.split()[0], 10)}</text>'
                    f'<text x="{sx+28}" y="{cy+62}" fill="{text_primary}" font-size="13" font-weight="600">{cname}</text>'
                    f'<text x="{sx+28}" y="{cy+84}" fill="{text_muted}" font-size="11">{cmeta}</text>'
                    f'<rect x="{sx+28}" y="{cy+106}" width="110" height="24" rx="6" fill="url(#accentGrad)"/>'
                    f'<text x="{sx+83}" y="{cy+122}" text-anchor="middle" fill="#ffffff" font-size="10.5" font-weight="600">Move / Inspect</text>'
                )

    elif layout == "feed":
        body_svg.append(
            f'<rect x="264" y="138" width="290" height="588" rx="14" fill="{card_bg}" stroke="{border_col}"/>'
            f'<text x="284" y="168" fill="{text_primary}" font-size="14" font-weight="700">Channels &amp; Threads</text>'
        )
        for ti, row in enumerate((rows * 2)[:5]):
            ty = 190 + ti * 84
            tname = _esc(row.get("name") or row.get("title") or f"Thread #{ti+1}", 20)
            tsub = _esc(row.get("status") or row.get("category") or "Live activity", 22)
            bg = "url(#accentGrad)" if ti == 0 else input_bg
            tc = "#ffffff" if ti == 0 else text_primary
            sc = "#e2e8f0" if ti == 0 else text_muted
            body_svg.append(
                f'<rect x="278" y="{ty}" width="262" height="70" rx="10" fill="{bg}" stroke="{border_col}"/>'
                f'<text x="294" y="{ty+28}" fill="{tc}" font-size="13" font-weight="600">{tname}</text>'
                f'<text x="294" y="{ty+50}" fill="{sc}" font-size="11">{tsub}</text>'
            )
        body_svg.append(
            f'<rect x="572" y="138" width="676" height="588" rx="14" fill="{card_bg}" stroke="{border_col}"/>'
            f'<text x="594" y="168" fill="{text_primary}" font-size="14" font-weight="700">{active_title} Stream</text>'
            f'<line x1="572" y1="186" x2="1248" y2="186" stroke="{border_col}"/>'
        )
        for mi, row in enumerate((rows * 2)[:3]):
            my = 208 + mi * 136
            mname = _esc(row.get("name") or row.get("author") or f"Entry {mi+1}", 28)
            mbody = _esc(row.get("description") or row.get("summary") or row.get("status") or "Interactive update & user response", 52)
            body_svg.append(
                f'<rect x="594" y="{my}" width="632" height="114" rx="12" fill="{input_bg}" stroke="{border_col}"/>'
                f'<text x="614" y="{my+32}" fill="{text_primary}" font-size="13" font-weight="700">{mname}</text>'
                f'<text x="614" y="{my+60}" fill="{text_secondary}" font-size="12">{mbody}</text>'
                f'<rect x="614" y="{my+78}" width="84" height="22" rx="8" fill="{trend_bg}"/>'
                f'<text x="656" y="{my+93}" text-anchor="middle" fill="{trend_fg}" font-size="10.5" font-weight="600">React / Reply</text>'
            )
        body_svg.append(
            f'<rect x="594" y="644" width="516" height="56" rx="12" fill="{input_bg}" stroke="{border_col}"/>'
            f'<text x="614" y="676" fill="{text_muted}" font-size="12">Write a new message, comment, or post...</text>'
            f'<rect x="1124" y="644" width="102" height="56" rx="12" fill="url(#accentGrad)"/>'
            f'<text x="1175" y="676" text-anchor="middle" fill="#ffffff" font-size="12.5" font-weight="700">Publish</text>'
        )

    elif layout == "interactive":
        body_svg.append(
            f'<rect x="264" y="138" width="660" height="588" rx="16" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
            f'<text x="290" y="176" fill="{text_primary}" font-size="17" font-weight="700">{active_title} Workspace</text>'
            f'<text x="290" y="200" fill="{text_muted}" font-size="12">{active_desc}</text>'
            f'<rect x="290" y="224" width="608" height="390" rx="14" fill="{input_bg}" stroke="{border_col}"/>'
            f'<rect x="330" y="258" width="528" height="64" rx="12" fill="{card_bg}" stroke="{border_col}"/>'
            f'<text x="352" y="295" fill="{text_primary}" font-size="14" font-weight="600">Interactive Stage / Domain Canvas / Live Controls</text>'
            f'<rect x="330" y="346" width="252" height="106" rx="12" fill="{card_bg}" stroke="{border_col}"/>'
            f'<text x="352" y="390" fill="{text_secondary}" font-size="13" font-weight="600">Primary Action Panel</text>'
            f'<rect x="606" y="346" width="252" height="106" rx="12" fill="{card_bg}" stroke="{border_col}"/>'
            f'<text x="628" y="390" fill="{text_secondary}" font-size="13" font-weight="600">Live Output / Feedback</text>'
            f'<rect x="290" y="636" width="210" height="48" rx="12" fill="url(#accentGrad)"/>'
            f'<text x="395" y="665" text-anchor="middle" fill="#ffffff" font-size="13" font-weight="700">Run / Submit Action</text>'
            f'<rect x="518" y="636" width="160" height="48" rx="12" fill="{pill_inactive}"/>'
            f'<text x="598" y="665" text-anchor="middle" fill="{text_primary}" font-size="12.5" font-weight="600">Reset / Next</text>'
        )
        body_svg.append(
            f'<rect x="942" y="138" width="306" height="588" rx="16" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
            f'<text x="964" y="176" fill="{text_primary}" font-size="15" font-weight="700">Live State &amp; History</text>'
        )
        for ri, row in enumerate((rows * 2)[:4]):
            ry = 204 + ri * 122
            rtitle = _esc(row.get("name") or row.get("title") or f"State Item {ri+1}", 22)
            rval = _esc(row.get("status") or row.get("metric") or "Ready", 18)
            body_svg.append(
                f'<rect x="964" y="{ry}" width="262" height="104" rx="12" fill="{input_bg}" stroke="{border_col}"/>'
                f'<text x="982" y="{ry+36}" fill="{text_primary}" font-size="13" font-weight="600">{rtitle}</text>'
                f'<rect x="982" y="{ry+54}" width="110" height="24" rx="8" fill="{trend_bg}"/>'
                f'<text x="1037" y="{ry+70}" text-anchor="middle" fill="{trend_fg}" font-size="11" font-weight="600">{rval}</text>'
            )

    elif layout == "analytics":
        for idx, kpi in enumerate(kpis):
            x = 264 + idx * 246
            label = _esc(kpi.get("label", "KPI"), 22)
            value = _esc(kpi.get("value", "0"), 12)
            trend = _esc(kpi.get("trend", "+10%"), 18)
            body_svg.append(
                f'<rect x="{x}" y="138" width="230" height="100" rx="14" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
                f'<text x="{x+18}" y="164" fill="{text_muted}" font-size="12" font-weight="500">{label}</text>'
                f'<text x="{x+18}" y="198" fill="{text_primary}" font-size="24" font-weight="700">{value}</text>'
                f'<text x="{x+18}" y="222" fill="{trend_fg}" font-size="11" font-weight="600">{trend}</text>'
            )

        body_svg.append(
            f'<rect x="264" y="256" width="600" height="270" rx="14" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
            f'<text x="284" y="286" fill="{text_primary}" font-size="15" font-weight="600">{active_title} — Trend Overview</text>'
            f'<line x1="284" y1="484" x2="844" y2="484" stroke="{border_col}" stroke-width="1"/>'
        )
        for i, bh in enumerate([82, 118, 96, 152, 128, 168, 145, 178]):
            bx = 298 + i * 67
            by = 484 - bh
            body_svg.append(
                f'<rect x="{bx}" y="{by}" width="40" height="{bh}" rx="6" fill="url(#accentGrad)" opacity="0.92"/>'
                f'<text x="{bx+10}" y="504" fill="{text_muted}" font-size="11">W{i+1}</text>'
            )

        body_svg.append(
            f'<rect x="882" y="256" width="366" height="270" rx="14" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
            f'<text x="902" y="286" fill="{text_primary}" font-size="15" font-weight="600">Segment Breakdown</text>'
        )
        segments = [("Primary", 84), ("Recurring", 68), ("Priority", 52), ("Completed", 91)]
        for si, (seg_label, pct) in enumerate(segments):
            sy = 322 + si * 48
            bar_w = int(320 * pct / 100)
            body_svg.append(
                f'<text x="902" y="{sy}" fill="{text_secondary}" font-size="12" font-weight="500">{seg_label}</text>'
                f'<text x="1220" y="{sy}" text-anchor="end" fill="{trend_fg}" font-size="12" font-weight="700">{pct}%</text>'
                f'<rect x="902" y="{sy+10}" width="320" height="10" rx="5" fill="{border_col}"/>'
                f'<rect x="902" y="{sy+10}" width="{bar_w}" height="10" rx="5" fill="url(#accentGrad)"/>'
            )

        body_svg.append(
            f'<rect x="264" y="544" width="984" height="184" rx="14" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
            f'<text x="284" y="574" fill="{text_primary}" font-size="14" font-weight="600">REST API Aggregation &amp; Export Summary</text>'
        )
        for ei, ep in enumerate((api_spec or [])[:4]):
            ex = 284 + ei * 240
            body_svg.append(
                f'<rect x="{ex}" y="594" width="224" height="112" rx="10" fill="{input_bg}" stroke="{border_col}"/>'
                f'<text x="{ex+14}" y="622" fill="{method_fg}" font-size="11" font-weight="700" font-family="monospace">{_esc(ep.get("method","GET"),6)}</text>'
                f'<text x="{ex+14}" y="646" fill="{text_primary}" font-size="12" font-family="monospace">{_esc(ep.get("path","/api"),24)}</text>'
                f'<text x="{ex+14}" y="676" fill="{text_muted}" font-size="11">{_esc(ep.get("description","Endpoint"),28)}</text>'
            )

    elif layout == "table":
        body_svg.append(
            f'<rect x="264" y="138" width="984" height="58" rx="12" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
            f'<rect x="282" y="151" width="260" height="32" rx="8" fill="{input_bg}" stroke="{border_col}"/>'
            f'<text x="298" y="171" fill="{text_muted}" font-size="12">Filter {active_title}...</text>'
        )
        pills = ["All Records", "Active", "Pending", "Completed"]
        for pi, pill in enumerate(pills):
            px = 562 + pi * 102
            bg = "url(#accentGrad)" if pi == 0 else pill_inactive
            tc = "#ffffff" if pi == 0 else text_muted
            body_svg.append(
                f'<rect x="{px}" y="151" width="94" height="32" rx="8" fill="{bg}"/>'
                f'<text x="{px+47}" y="171" text-anchor="middle" fill="{tc}" font-size="11.5" font-weight="600">{pill}</text>'
            )
        body_svg.append(
            f'<rect x="1098" y="151" width="132" height="32" rx="8" fill="url(#accentGrad)"/>'
            f'<text x="1164" y="171" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="700">+ Add {_esc(active_title.split()[0], 10)}</text>'
        )

        body_svg.append(
            f'<rect x="264" y="214" width="984" height="514" rx="14" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
            f'<text x="284" y="246" fill="{text_primary}" font-size="15" font-weight="600">{active_title} Directory</text>'
            f'<text x="1224" y="246" text-anchor="end" fill="{text_muted}" font-size="11.5">CRUD + Modal Form Ready</text>'
        )

        col_step = int(800 / max(len(cols), 1))
        for ci, col in enumerate(cols):
            cx = 284 + ci * col_step
            body_svg.append(
                f'<text x="{cx}" y="282" fill="{text_muted}" font-size="11" font-weight="700">{_esc(col.upper(), 16)}</text>'
            )
        body_svg.append(f'<text x="1156" y="282" fill="{text_muted}" font-size="11" font-weight="700">ACTIONS</text>')

        display_rows = (rows * 2)[:5]
        for ri, row in enumerate(display_rows):
            ry = 336 + ri * 74
            body_svg.append(
                f'<line x1="264" y1="{ry-30}" x2="1248" y2="{ry-30}" stroke="{border_col}" stroke-width="1"/>'
            )
            for ci, col in enumerate(cols):
                cx = 284 + ci * col_step
                cell_val = _esc(row.get(col, "—") if isinstance(row, dict) else "—", 20)
                if ci == len(cols) - 1:
                    body_svg.append(
                        f'<rect x="{cx}" y="{ry-16}" width="92" height="24" rx="12" fill="{trend_bg}" opacity="0.85"/>'
                        f'<text x="{cx+46}" y="{ry}" text-anchor="middle" fill="{trend_fg}" font-size="11" font-weight="600">{cell_val}</text>'
                    )
                else:
                    body_svg.append(
                        f'<text x="{cx}" y="{ry}" fill="{text_secondary}" font-size="12.5" font-weight="500">{cell_val}</text>'
                    )
            body_svg.append(
                f'<rect x="1126" y="{ry-16}" width="48" height="24" rx="6" fill="{edit_bg}"/>'
                f'<text x="1150" y="{ry}" text-anchor="middle" fill="{edit_fg}" font-size="11">Edit</text>'
                f'<rect x="1182" y="{ry-16}" width="52" height="24" rx="6" fill="{del_bg}"/>'
                f'<text x="1208" y="{ry}" text-anchor="middle" fill="{del_fg}" font-size="11">Del</text>'
            )

    else:
        for idx, kpi in enumerate(kpis):
            x = 264 + idx * 246
            label = _esc(kpi.get("label", "KPI"), 22)
            value = _esc(kpi.get("value", "0"), 12)
            trend = _esc(kpi.get("trend", "+10%"), 18)
            body_svg.append(
                f'<rect x="{x}" y="138" width="230" height="106" rx="14" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
                f'<text x="{x+18}" y="166" fill="{text_muted}" font-size="12" font-weight="500">{label}</text>'
                f'<text x="{x+18}" y="202" fill="{text_primary}" font-size="24" font-weight="700">{value}</text>'
                f'<rect x="{x+18}" y="214" width="110" height="18" rx="9" fill="{trend_bg}" opacity="0.85"/>'
                f'<text x="{x+28}" y="227" fill="{trend_fg}" font-size="10.5" font-weight="600">{trend}</text>'
            )

        body_svg.append(
            f'<rect x="264" y="264" width="564" height="210" rx="14" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
            f'<text x="284" y="294" fill="{text_primary}" font-size="14" font-weight="600">Activity &amp; Performance Analytics</text>'
            f'<text x="740" y="294" fill="{text_muted}" font-size="11">Last 7 Periods</text>'
            f'<line x1="284" y1="434" x2="808" y2="434" stroke="{border_col}" stroke-width="1"/>'
        )
        for i, bh in enumerate([64, 96, 78, 124, 88, 112, 134]):
            bx = 294 + i * 74
            by = 434 - bh
            body_svg.append(
                f'<rect x="{bx}" y="{by}" width="44" height="{bh}" rx="7" fill="url(#accentGrad)" opacity="0.9"/>'
                f'<text x="{bx+14}" y="454" fill="{text_muted}" font-size="11">D{i+1}</text>'
            )

        body_svg.append(
            f'<rect x="846" y="264" width="402" height="210" rx="14" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
            f'<text x="866" y="294" fill="{text_primary}" font-size="14" font-weight="600">Backend REST API Preview</text>'
            f'<text x="1162" y="294" fill="{text_muted}" font-size="11">Port 5000</text>'
        )
        for idx, ep in enumerate((api_spec or [])[:4]):
            ey = 330 + idx * 32
            method = _esc(ep.get("method", "GET"), 6)
            path = _esc(ep.get("path", "/api"), 24)
            body_svg.append(
                f'<rect x="866" y="{ey}" width="48" height="20" rx="5" fill="{c_dark}" opacity="0.8"/>'
                f'<text x="874" y="{ey+14}" fill="#ffffff" font-size="10" font-weight="700" font-family="monospace">{method}</text>'
                f'<text x="924" y="{ey+14}" fill="{text_secondary}" font-size="11.5" font-family="monospace">{path}</text>'
            )

        body_svg.append(
            f'<rect x="264" y="492" width="984" height="236" rx="14" fill="{card_bg}" stroke="{border_col}" stroke-width="1.2"/>'
            f'<text x="284" y="514" fill="{text_primary}" font-size="13.5" font-weight="600">Live Domain Data Preview</text>'
        )
        col_step = int(940 / max(len(cols), 1))
        for ci, col in enumerate(cols):
            cx = 284 + ci * col_step
            body_svg.append(
                f'<text x="{cx}" y="536" fill="{text_muted}" font-size="11" font-weight="700">{_esc(col.upper(), 16)}</text>'
            )
        for ri, row in enumerate(rows[:3]):
            ry = 576 + ri * 46
            body_svg.append(
                f'<line x1="264" y1="{ry-22}" x2="1232" y2="{ry-22}" stroke="{border_col}" stroke-width="1"/>'
            )
            for ci, col in enumerate(cols):
                cx = 284 + ci * col_step
                cell_val = _esc(row.get(col, "—") if isinstance(row, dict) else "—", 22)
                fill = trend_fg if ci == len(cols) - 1 else text_secondary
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
      <stop offset="0%" stop-color="{bg_a}"/>
      <stop offset="100%" stop-color="{bg_b}"/>
    </linearGradient>
  </defs>

  <rect width="1280" height="760" rx="16" fill="url(#bgGrad)"/>
  <rect x="0" y="0" width="1280" height="44" rx="16" fill="{chrome_bg}"/>
  <rect x="0" y="28" width="1280" height="16" fill="{chrome_bg}"/>
  <line x1="0" y1="44" x2="1280" y2="44" stroke="{border_col}" stroke-width="1"/>
  <circle cx="24" cy="22" r="6" fill="#ef4444"/>
  <circle cx="44" cy="22" r="6" fill="#f59e0b"/>
  <circle cx="64" cy="22" r="6" fill="#10b981"/>
  <rect x="380" y="10" width="520" height="24" rx="8" fill="{input_bg}" stroke="{border_col}"/>
  <text x="640" y="26" text-anchor="middle" fill="{text_muted}" font-size="11.5" font-family="monospace">https://preview.agentic-ide.local/{_esc(app_name.lower().replace(' ', '-'), 20)}/{_esc(str(active_view.get('id', 'view')), 16)}</text>
  <rect x="1136" y="11" width="122" height="22" rx="11" fill="{c_dark}" opacity="0.85"/>
  <text x="1197" y="26" text-anchor="middle" fill="#ffffff" font-size="10.5" font-weight="700">UI DEMO PICTURE</text>

  <rect x="0" y="44" width="240" height="716" fill="{sidebar_bg}"/>
  <line x1="240" y1="44" x2="240" y2="760" stroke="{border_col}" stroke-width="1"/>
  <rect x="24" y="68" width="36" height="36" rx="10" fill="url(#accentGrad)"/>
  <text x="42" y="92" text-anchor="middle" fill="#ffffff" font-size="16" font-weight="800">{_esc(app_name[:1], 1)}</text>
  <text x="70" y="84" fill="{text_primary}" font-size="14" font-weight="700">{app_name}</text>
  <text x="70" y="101" fill="{text_muted}" font-size="11">Full-Stack Suite</text>

  {''.join(nav_svg)}

  <rect x="24" y="672" width="192" height="62" rx="12" fill="{card_bg}" stroke="{border_col}"/>
  <circle cx="42" cy="694" r="4" fill="#10b981"/>
  <text x="54" y="698" fill="{trend_fg}" font-size="11" font-weight="600">Express + React Ready</text>
  <text x="36" y="718" fill="{text_muted}" font-size="10.5">{len(api_spec or [])} REST APIs Planned</text>

  <rect x="240" y="44" width="1040" height="74" fill="{header_bg}"/>
  <line x1="240" y1="118" x2="1280" y2="118" stroke="{border_col}" stroke-width="1"/>
  <text x="264" y="78" fill="{text_primary}" font-size="19" font-weight="700">{active_title}</text>
  <text x="264" y="99" fill="{text_muted}" font-size="12">{active_desc}</text>
  <rect x="910" y="63" width="200" height="36" rx="10" fill="{input_bg}" stroke="{border_col}"/>
  <text x="928" y="85" fill="{text_muted}" font-size="12">Search records...</text>
  <rect x="1124" y="63" width="124" height="36" rx="10" fill="url(#accentGrad)"/>
  <text x="1186" y="85" text-anchor="middle" fill="#ffffff" font-size="12.5" font-weight="700">+ New Record</text>

  {''.join(body_svg)}
</svg>'''

    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def render_all_demo_images(demo_spec: dict, api_spec: list, ui_theme: str = "dark") -> dict:
    """Renders one distinct SVG demo picture per UI view in demo_spec."""
    views = demo_spec.get("views") or [{"id": "overview", "title": "Overview"}]
    images = {}
    for idx, view in enumerate(views[:6]):
        view_id = str(view.get("id") or f"view_{idx}") if isinstance(view, dict) else f"view_{idx}"
        images[view_id] = render_demo_mockup_svg(
            demo_spec, api_spec, active_view_idx=idx, ui_theme=ui_theme
        )
    return images


def _infer_archetype(prompt: str) -> str:
    low = (prompt or "").lower()
    if any(k in low for k in ("shop", "store", "ecommerce", "e-commerce", "marketplace", "cart", "checkout", "restaurant", "menu", "food delivery")):
        return "storefront"
    if any(k in low for k in ("kanban", "sprint", "board", "trello", "pipeline", "roadmap")):
        return "kanban"
    if any(k in low for k in ("chat", "message", "forum", "social", "community", "feed", "blog", "comments", "twitter", "reddit")):
        return "feed"
    if any(k in low for k in ("quiz", "trivia", "exam", "flashcard", "game", "tic tac", "chess", "player", "music", "podcast", "calculator", "converter", "timer", "markdown", "editor", "workout", "recipe", "calendar", "weather")):
        return "interactive"
    return "dashboard"


def _build_fallback_demo_spec(prompt: str, api_spec: list) -> dict:
    """Derives an archetype-appropriate UI demo spec from prompt & api_spec if LLM omits json:demo_spec."""
    archetype = _infer_archetype(prompt)
    resource_names = []
    for ep in api_spec or []:
        path = ep.get("path", "")
        parts = [p for p in path.split("/") if p and p != "api" and not p.startswith(":")]
        if parts and parts[0] not in ("health", "analytics", "summary", "auth"):
            name = parts[0].capitalize()
            if name not in resource_names:
                resource_names.append(name)

    if not resource_names:
        resource_names = ["Records", "Activity"]

    primary_layout = archetype if archetype in ("storefront", "kanban", "feed", "interactive") else "dashboard"
    primary_title = {
        "storefront": f"{resource_names[0]} Catalog",
        "kanban": f"{resource_names[0]} Board",
        "feed": f"{resource_names[0]} Stream",
        "interactive": f"{resource_names[0]} Studio",
    }.get(primary_layout, "Overview Dashboard")

    views = [
        {
            "id": "workspace" if primary_layout != "dashboard" else "overview",
            "title": primary_title,
            "description": f"Interactive {archetype} experience tailored to the user prompt.",
            "layout": primary_layout,
        }
    ]
    for r in resource_names[:2]:
        views.append(
            {
                "id": r.lower(),
                "title": r,
                "description": f"Live {r.lower()} exploration, filtering, and management.",
                "layout": "storefront" if primary_layout == "storefront" else ("kanban" if primary_layout == "kanban" else "table"),
            }
        )
    views.append(
        {
            "id": "analytics",
            "title": "Insights & Activity",
            "description": "Live domain metrics and API activity overview.",
            "layout": "analytics",
        }
    )
    views.append(
        {
            "id": "login",
            "title": "Login & Auth",
            "description": "Sign-in & registration gateway with demo credentials and Sign Out.",
            "layout": "auth",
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
        "archetype": archetype,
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


def _build_human_content(prompt: str, attachments: list, existing_summary: str) -> tuple:
    """Builds multimodal content list when images exist, otherwise clean text string."""
    text_blocks = [f"User Application Request: {prompt}{existing_summary}"]
    image_blocks = []

    total_chars = 0
    for att in attachments or []:
        name = att.get("name", "attachment")
        mime = str(att.get("mime_type", "text/plain")).lower()
        is_b64 = bool(att.get("is_base64"))
        content = str(att.get("content", ""))

        if is_b64 and mime.startswith("image/"):
            data_url = content if content.startswith("data:") else f"data:{mime};base64,{content}"
            image_blocks.append({"type": "image_url", "image_url": {"url": data_url}})
            text_blocks.append(f"[Attached UI Reference Image: {name}]")
        else:
            snippet = content[:3500]
            if total_chars + len(snippet) <= 10000:
                text_blocks.append(f"--- Attached File: {name} ---\n{snippet}")
                total_chars += len(snippet)

    combined_text = "\n\n".join(text_blocks)
    if image_blocks:
        return [{"type": "text", "text": combined_text}, *image_blocks], True
    return combined_text, False


def orchestrator_node(state):
    print("--- ORCHESTRATOR AGENT ---", flush=True)
    cancel_event = state.get("cancel_event")
    if cancel_event and cancel_event.is_set():
        raise TimeoutError("Orchestrator execution aborted: shared cancel flag active.")
    ui_theme = "light" if state.get("ui_theme", "dark") == "light" else "dark"

    # Passthrough if user already approved a preview blueprint & SDLC specification
    if state.get("plan") and state.get("api_spec"):
        print("Orchestrator: Using user-approved architectural plan, API spec & SDLC report.", flush=True)
        sdlc_report = state.get("sdlc_report") or evaluate_sdlc_compliance(
            prompt=state.get("prompt", ""),
            plan=state["plan"],
            api_spec=state["api_spec"],
            demo_spec=state.get("demo_spec") or {},
        )
        return {
            "plan": state["plan"],
            "api_spec": state["api_spec"],
            "demo_spec": state.get("demo_spec") or {},
            "demo_image": state.get("demo_image") or "",
            "demo_images": state.get("demo_images") or {},
            "sdlc_report": sdlc_report,
            "sdlc_approved": state.get("sdlc_approved", True),
            "iteration": state.get("iteration", 0),
        }

    prompt = state.get("prompt", "")
    existing_files = state.get("existing_files") or {}
    attachments = state.get("attachments") or []

    existing_summary = ""
    if existing_files:
        file_list = ", ".join(sorted(existing_files.keys()))
        existing_summary = (
            f"\n\nEXISTING APPLICATION FILES (Iterative Enhancement Mode):\n"
            f"Files currently in workspace: {file_list}\n"
            f"Design an incremental upgrade plan that preserves existing features while adding or modifying what the user requested."
        )

    theme_line = (
        "Target Visual Theme: LIGHT MODE (clean white cards, slate-50 background, slate-900 typography, soft borders)."
        if ui_theme == "light"
        else "Target Visual Theme: DARK MODE (deep slate-950 background, slate-900 cards, crisp light typography)."
    )

    system_prompt = f"""You are the Lead Architect & Orchestrator for a Full-Stack AI Web Application Studio.
Your job is to design a genuinely tailored, domain-authentic full-stack application for **WHATEVER prompt the user submits** — never force non-admin prompts into a generic admin dashboard template!
{theme_line}
If the user attached reference files (schemas, JSON, specs, CSVs, code, or UI screenshots), incorporate their exact entities, fields, and layout cues into the plan.

First, classify the prompt into the best fitting **Application Archetype**:
- `storefront`: E-commerce, restaurant ordering, booking catalog, ticket/seat reservation, digital shop (card grid + cart/reservation drawer + checkout).
- `kanban`: Project/sprint planner, task board, hiring/sales pipeline, workflow tracker (draggable/clickable multi-column boards + card editor).
- `feed`: Social community, chat/messaging, forum, blog/comments, microblogging, support inbox (channel/thread selector + interactive feed/messages + composer).
- `interactive`: Quiz/exam runner, flashcard trainer, music/podcast player, coding tool, markdown/notes workspace, budget/mortgage/fitness calculator, calendar/scheduler, or browser game with leaderboard (rich interactive primary stage + real-time scoring/controls + persisted session/results API).
- `dashboard` / `crud`: Multi-entity operational portal, healthcare/school/ERP/inventory/CRM management (KPIs + charts + searchable/filterable entity management).

Design BOTH layers in detail, matching the chosen archetype:

1. BACKEND ARCHITECTURE (Node.js + Express.js on port 5000):
   - Server entry point: `/server.js` using `express`, `cors`, and `express.json()`.
   - Authentication & Users Store: Seeded `users` collection (`admin@demo.com` / `Demo@123`) plus `POST /api/auth/login`, `POST /api/auth/register`, and `GET /api/auth/me` endpoints returning `{{"token": "...", "user": {{...}}}}`.
   - Domain-Specific In-Memory Data Store: Define 2 to 4 interconnected domain collections tailored strictly to the user's prompt (with 5-8 realistic seed records each — NEVER default to generic "items" or "tasks" unless the prompt is a task manager).
   - Full RESTful API (7-14 endpoints including auth routes):
     * Authentication routes: `POST /api/auth/login`, `POST /api/auth/register`, `GET /api/auth/me`.
     * Domain endpoints matching the prompt's exact workflows (e.g. CRUD, `/submit`, `/checkout`, `/move`, `/messages`, `/votes`, `/scores`, query filters `?search=&status=&category=`, `GET /api/analytics` when metrics fit, and `GET /api/health`).

2. FRONTEND UI & COMPONENT ARCHITECTURE (Modular React + Tailwind CSS):
   - Visual Design System: Define a cohesive Tailwind CSS theme matching {ui_theme.upper()} MODE and an accent color from: blue, emerald, violet, amber, rose, cyan.
   - Authentication Gateway (`/components/LoginView.js`): Every generated application starts on a polished Login / Register page (with email, password, Sign In / Sign Up mode toggle, visible one-click Demo Login button for instant testing, and Sign Out button inside the authenticated app shell).
   - Prompt-Authentic Multi-View App Shell (3-5 navigable views): Choose views and custom modular components under `/components/*.js` that natively fit the prompt (for example, `StorefrontGrid.js` + `CartDrawer.js` for shopping; `BoardView.js` for kanban; `QuizStage.js` for quizzes; `ChatRoom.js` for messaging; `PlayerStage.js` for music/media; or `OverviewView.js` + `ManagementView.js` for portals), plus `/App.js` and `/services/api.js`.

3. STRUCTURED CONTRACTS (REQUIRED AT THE END):
   First, provide a `json:sdlc_spec` block enforcing Software Engineering (SDLC) before implementation:
   ```json:sdlc_spec
   {{
     "roles": ["Primary User", "Administrator"],
     "entities": [{{"name": "domain_entity", "fields": ["id", "title", "status", "createdAt"]}}],
     "functionalRequirements": ["FR-1: ...", "FR-2: ..."],
     "nonFunctionalRequirements": ["NFR-1: Payload validation & 400/404 handling", "NFR-2: Dual-mode mock resilience"],
     "sePrinciples": ["Separation of Concerns", "Contract-First REST APIs", "Defensive State Rendering"],
     "testCases": ["TC-1: GET /api/health returns 200", "TC-2: Core domain action & validation work end-to-end"]
   }}
   ```

   Second, provide the `json:api_spec` block:
   ```json:api_spec
   [
     {{
       "method": "GET",
       "path": "/api/health",
       "description": "Backend healthcheck",
       "sampleResponse": {{"status": "ok"}}
     }}
   ]
   ```

   Third, provide a `json:demo_spec` block summarizing the UI demo pictures shown to the user before full generation (choose each view's `layout` from: `dashboard`, `table`, `storefront`, `kanban`, `feed`, `interactive`, `analytics`, `auth`):
   ```json:demo_spec
   {{
     "appName": "Short Domain App Name",
     "archetype": "storefront | kanban | feed | interactive | dashboard | crud",
     "tagline": "One-sentence summary of the app",
     "accent": "emerald",
     "kpis": [
       {{"label": "Metric 1", "value": "42", "trend": "+12%"}}
     ],
     "views": [
       {{"id": "workspace", "title": "Primary View", "description": "Authentic view for this prompt", "layout": "interactive"}}
     ],
     "sampleRows": [
       {{"id": "1", "name": "Realistic Sample 1", "status": "Active", "metric": "$120"}}
     ]
   }}
   ```

Output a clear, structured Markdown specification following SDLC phases (Requirements, System Design, Modular UI Architecture, V&V) followed by ```json:sdlc_spec, ```json:api_spec, and ```json:demo_spec blocks."""

    human_content, has_images = _build_human_content(prompt, attachments, existing_summary)
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=human_content),
    ]

    # Use Gemini multimodal directly if user uploaded reference images; otherwise resilient Groq->Gemini router
    if has_images:
        from langchain_google_genai import ChatGoogleGenerativeAI

        gemini_model = os.getenv("LLM_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
        print(f"Orchestrator: Using multimodal Gemini ({gemini_model}) for attached image(s).", flush=True)
        mm_llm = ChatGoogleGenerativeAI(model=gemini_model, temperature=0.2, max_output_tokens=8192)
        response = mm_llm.invoke(messages)
    else:
        llm = get_llm(temperature=0.2, max_tokens=8192)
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
                    if (
                        isinstance(parsed, list)
                        and len(parsed) > 0
                        and ("path" in parsed[0] or "method" in parsed[0])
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
    elif not any(
        isinstance(v, dict) and (v.get("id") == "login" or v.get("layout") == "auth")
        for v in demo_spec.get("views", [])
    ):
        demo_spec["views"] = list(demo_spec["views"][:5]) + [
            {
                "id": "login",
                "title": "Login & Auth",
                "description": "Sign-in & registration gateway with demo credentials and Sign Out.",
                "layout": "auth",
            }
        ]

    demo_images = render_all_demo_images(demo_spec, api_spec, ui_theme=ui_theme)
    first_view_id = next(iter(demo_images.keys()), "overview")
    demo_image = demo_images.get(first_view_id, "")

    # Extract sdlc_spec & run deterministic SDLC / Software Engineering pre-generation gate
    sdlc_spec = None
    try:
        sdlc_match = re.search(r"```(?:json:sdlc_spec)\s*(\{[\s\S]*?\})\s*```", content)
        if sdlc_match:
            sdlc_spec = json.loads(sdlc_match.group(1))
    except Exception as e:
        print(f"Orchestrator warning (sdlc_spec): {e}", flush=True)

    sdlc_report = evaluate_sdlc_compliance(
        prompt=prompt,
        plan=content,
        api_spec=api_spec,
        demo_spec=demo_spec,
        sdlc_spec=sdlc_spec,
    )

    print(
        f"Orchestrator ({ui_theme} mode) identified {len(api_spec)} API endpoints, "
        f"rendered {len(demo_images)} UI demo pictures, and scored SDLC gate at {sdlc_report['score']}%.",
        flush=True,
    )

    return {
        "plan": content,
        "api_spec": api_spec,
        "demo_spec": demo_spec,
        "demo_image": demo_image,
        "demo_images": demo_images,
        "sdlc_report": sdlc_report,
        "sdlc_approved": state.get("sdlc_approved", sdlc_report["passed"]),
        "iteration": state.get("iteration", 0),
    }
