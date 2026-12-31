"""Unit and API gate tests for the pre-generation SDLC / Software Engineering rules gate."""

import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.sdlc_gate import evaluate_sdlc_compliance, format_sdlc_rules_for_coder
from main import app


def test_sdlc_gate_passes_complete_spec():
    report = evaluate_sdlc_compliance(
        prompt="Build a Hospital Clinic Portal with patient records and appointment booking",
        plan="Full-stack Express and modular React application",
        api_spec=[
            {"method": "GET", "path": "/api/health", "description": "Healthcheck"},
            {"method": "GET", "path": "/api/patients", "description": "List patients"},
            {"method": "POST", "path": "/api/appointments", "description": "Book appointment"},
        ],
        demo_spec={
            "appName": "ClinicPulse",
            "views": [
                {"id": "overview", "title": "Overview"},
                {"id": "patients", "title": "Patients"},
            ],
        },
    )
    assert report["passed"] is True
    assert report["score"] >= 80
    assert len(report["phases"]) == 4
    formatted = format_sdlc_rules_for_coder(report)
    assert "patients" in formatted.lower()
    assert "nfr" in formatted.lower()


def test_sdlc_gate_blocks_brief_prompt_or_missing_api():
    report = evaluate_sdlc_compliance(
        prompt="app",
        plan="",
        api_spec=[],
        demo_spec={"views": []},
    )
    assert report["passed"] is False
    assert len(report["blocking_issues"]) >= 2


def test_generate_endpoint_blocks_when_sdlc_unapproved():
    client = TestClient(app)
    resp = client.post(
        "/generate",
        json={
            "prompt": "Build an Inventory Portal with suppliers and stock orders",
            "sdlc_approved": False,
        },
    )
    assert resp.status_code == 400
    assert "SDLC Pre-Generation Gate" in str(resp.json().get("detail", ""))


def test_reviewer_rejects_stub_placeholder_ui():
    from agents.reviewer import reviewer_node

    res = reviewer_node(
        {
            "attempt": 1,
            "api_spec": [{"method": "GET", "path": "/api/doctors", "description": "List doctors"}],
            "files": {
                "/server.js": "const express = require('express'); const cors = require('cors'); const app = express(); app.use(cors()); app.get('/api/doctors', (req, res) => res.json([])); app.listen(5000);",
                "/services/api.js": "export const getDoctors = async () => [];",
                "/App.js": "import React from 'react'; export default function App() { return <div><h2>Doctors Management</h2><p>This area would contain CRUD tables for doctors.</p></div>; }",
                "/package.json": '{"dependencies":{"react":"18.3.1","react-dom":"18.3.1","lucide-react":"0.453.0"}}',
            },
        }
    )
    assert any("Stub/placeholder" in e["message"] for e in res["errors"])


def test_sdlc_gate_accepts_short_arbitrary_prompts_and_archetypes():
    from agents.orchestrator import _build_fallback_demo_spec, render_all_demo_images

    for short_prompt, expected_arch in [
        ("Quiz app", "interactive"),
        ("Kanban board", "kanban"),
        ("Book store", "storefront"),
        ("Team chat", "feed"),
    ]:
        api_spec = [
            {"method": "GET", "path": "/api/health", "description": "Healthcheck"},
            {"method": "GET", "path": "/api/entries", "description": "List domain entries"},
        ]
        demo_spec = _build_fallback_demo_spec(short_prompt, api_spec)
        assert demo_spec["archetype"] == expected_arch
        images = render_all_demo_images(demo_spec, api_spec)
        assert len(images) >= 2
        report = evaluate_sdlc_compliance(
            prompt=short_prompt,
            plan="Full-stack Express and modular React application tailored to prompt",
            api_spec=api_spec,
            demo_spec=demo_spec,
        )
        assert report["passed"] is True
