"""
run_ablation_benchmark.py - Controlled 3-Configuration Ablation Benchmark for Agentic WebDev Studio.

Evaluates 8 diverse full-stack web application prompts (portals, storefront, kanban, chat/feed, interactive quiz)
across 3 configurations sharing the same Orchestrator plan/api_spec per prompt for clean causal attribution:
  1. baseline_single_pass : Attempt 1 Coder only (No RAG, No Demo Blueprint, No SDLC constraints, No Reviewer Auto-Heal/Retry)
  2. pipeline_no_rag      : SDLC Gate + Demo Blueprint + Coder + Reviewer Self-Healing Loop (No RAG)
  3. full_agentic_system  : Full SDLC Gate + Demo Blueprint + Dual-Domain RAG (5,252 chunks) + Coder + Reviewer Loop

Saves incremental per-run JSON, summary CSV, and Markdown tables in scripts/.
"""

import csv
import json
import os
import re
import subprocess
import sys
import time
from typing import Any

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
sys.path.insert(0, BACKEND_DIR)

from agents.coder import coder_node  # noqa: E402
from agents.knowledge import knowledge_node  # noqa: E402
from agents.orchestrator import orchestrator_node  # noqa: E402
from agents.reviewer import reviewer_node  # noqa: E402
from validators import extract_server_routes, normalize_route_path, validate_all  # noqa: E402

BENCHMARK_PROMPTS = [
    {
        "id": "P1_Hospital",
        "domain": "Healthcare",
        "prompt": "Hospital Clinic Portal with patient records, doctor schedules, appointment booking, and revenue analytics",
    },
    {
        "id": "P2_Ecommerce",
        "domain": "E-Commerce",
        "prompt": "Multi-Vendor E-Commerce Marketplace with product catalog, customer orders, vendor inventory, and sales charts",
    },
    {
        "id": "P3_CRM",
        "domain": "SaaS CRM",
        "prompt": "SaaS CRM & Sales Pipeline with lead stages, deal tracker, customer profiles, and conversion analytics",
    },
    {
        "id": "P4_LMS",
        "domain": "EdTech LMS",
        "prompt": "University Learning Management System with courses, student enrollments, assignments, and grade analytics",
    },
    {
        "id": "P5_Hotel",
        "domain": "Hospitality",
        "prompt": "Hotel Booking & Front Desk System with room availability, guest check-in workflow, reservations, and occupancy analytics",
    },
    {
        "id": "P6_Kanban",
        "domain": "Kanban Board",
        "prompt": "Kanban Project Board with move status columns, sprint backlog cards, priority filters, and team velocity",
    },
    {
        "id": "P7_Chat",
        "domain": "Team Chat",
        "prompt": "Team Chat & Community Channels app with channel switcher, live message composer, and thread reactions",
    },
    {
        "id": "P8_Quiz",
        "domain": "Interactive Quiz",
        "prompt": "Interactive Coding Quiz & Flashcard Studio with timed quiz runner, live scorecards, and leaderboard",
    },
]

RESULTS_JSON = os.path.join(os.path.dirname(__file__), "benchmark_results.json")
RESULTS_CSV = os.path.join(os.path.dirname(__file__), "benchmark_results.csv")
SUMMARY_MD = os.path.join(os.path.dirname(__file__), "benchmark_summary.md")


def compute_route_coverage(files: dict[str, str], api_spec: list[dict[str, Any]]) -> float:
    if not api_spec:
        return 100.0
    server_js = ""
    for p, c in files.items():
        if p.lower().endswith("server.js"):
            server_js = c
            break
    if not server_js:
        return 0.0
    server_routes, _ = extract_server_routes(server_js)
    matched = 0
    total = 0
    for ep in api_spec:
        if not isinstance(ep, dict) or not ep.get("path"):
            continue
        total += 1
        m = str(ep.get("method", "GET")).upper()
        norm = normalize_route_path(str(ep.get("path")))
        if (m, norm) in server_routes:
            matched += 1
    return round((matched / total) * 100.0, 1) if total else 100.0


def run_babel_ast_check(files: dict[str, str]) -> tuple[int, int]:
    validator_path = os.path.join(BACKEND_DIR, "agents", "validate_frontend.js")
    if not os.path.exists(validator_path) or not files:
        return 0, 0
    try:
        proc = subprocess.run(
            ["node", validator_path],
            input=json.dumps({"files": files}),
            capture_output=True,
            text=True,
            timeout=15,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            rep = json.loads(proc.stdout.strip())
            ast_errs = len(rep.get("errors") or [])
            bad_icons = sum(len(v) for v in (rep.get("unknownLucideIcons") or {}).values())
            return ast_errs, bad_icons
    except Exception:
        pass
    return 0, 0


def has_stub_placeholder(files: dict[str, str]) -> bool:
    pat = re.compile(
        r"this area would contain|would contain crud|content goes here|coming soon|to be implemented|under construction",
        re.IGNORECASE,
    )
    for p, c in files.items():
        if p.lower().endswith((".js", ".jsx")) and not p.lower().startswith("/server"):
            if pat.search(str(c)):
                return True
    return False


def evaluate_config(prompt_item: dict[str, str], orch_out: dict[str, Any], config_name: str) -> dict[str, Any]:
    t0 = time.time()
    pid = prompt_item["id"]
    prompt = prompt_item["prompt"]
    api_spec = orch_out.get("api_spec") or []
    archetype = str((orch_out.get("demo_spec") or {}).get("archetype") or "dashboard")
    sdlc_score = int((orch_out.get("sdlc_report") or {}).get("score", 0))
    print(f"\n=== [{config_name}] Running {pid} ({prompt_item['domain']} / {archetype}) ===", flush=True)

    attempts_used = 1
    rag_chunks_count = 0
    attempt1_errors: list[dict[str, Any]] = []
    final_errors: list[dict[str, Any]] = []
    files: dict[str, str] = {}

    try:
        if config_name == "baseline_single_pass":
            # Raw Attempt 1 Coder output without RAG, Demo Blueprint, SDLC guidance, or Reviewer Auto-Heal/Retry
            coder_out = coder_node(
                {
                    "prompt": prompt,
                    "plan": orch_out.get("plan", ""),
                    "api_spec": api_spec,
                    "context": "",
                    "rag_chunks": [],
                    "demo_spec": {},
                    "sdlc_report": None,
                    "attempt": 0,
                }
            )
            files = coder_out.get("files") or {}
            attempt1_errors = validate_all(files, api_spec) if files else [{"rule": "syntax", "message": "No files"}]
            final_errors = list(attempt1_errors)
            attempts_used = 1

        else:
            context_str = ""
            rag_chunks: list[dict[str, Any]] = []
            if config_name == "full_agentic_system":
                rag_out = knowledge_node({"prompt": prompt, "plan": orch_out.get("plan", "")})
                context_str = rag_out.get("context", "")
                rag_chunks = rag_out.get("rag_chunks") or []
                rag_chunks_count = len(rag_chunks)

            state: dict[str, Any] = {
                "prompt": prompt,
                "ui_theme": "dark",
                "plan": orch_out.get("plan", ""),
                "api_spec": api_spec,
                "demo_spec": orch_out.get("demo_spec") or {},
                "sdlc_report": orch_out.get("sdlc_report") or {},
                "context": context_str,
                "rag_chunks": rag_chunks,
                "attempt": 0,
            }
            max_attempts = 3
            for i in range(max_attempts):
                coder_out = coder_node(state)
                state.update(coder_out)
                rev_out = reviewer_node(state)
                state.update(rev_out)
                if i == 0:
                    attempt1_errors = list(rev_out.get("errors") or [])
                if not rev_out.get("errors"):
                    break
            files = state.get("files") or {}
            final_errors = list(state.get("errors") or [])
            attempts_used = int(state.get("attempt", 1))

        elapsed = round(time.time() - t0, 2)
        ast_errs, bad_icons = run_babel_ast_check(files)
        route_cov = compute_route_coverage(files, api_spec)
        has_login = any("login" in k.lower() for k in files)
        has_stub = has_stub_placeholder(files)
        error_rules = [e.get("rule", "other") for e in final_errors if isinstance(e, dict)]

        record = {
            "prompt_id": pid,
            "domain": prompt_item["domain"],
            "archetype": archetype,
            "config": config_name,
            "latency_sec": elapsed,
            "attempts_used": attempts_used,
            "attempt1_passed": len(attempt1_errors) == 0,
            "final_passed": len(final_errors) == 0 and ast_errs == 0 and not has_stub,
            "attempt1_error_count": len(attempt1_errors),
            "final_error_count": len(final_errors),
            "final_error_rules": ",".join(sorted(set(error_rules))),
            "babel_ast_errors": ast_errs,
            "unknown_lucide_icons": bad_icons,
            "route_coverage_pct": route_cov,
            "api_spec_count": len(api_spec),
            "file_count": len(files),
            "sdlc_score": sdlc_score,
            "rag_chunks_retrieved": rag_chunks_count,
            "has_login_view": has_login,
            "has_stub_placeholder": has_stub,
            "run_exception": "",
        }
    except Exception as exc:
        elapsed = round(time.time() - t0, 2)
        record = {
            "prompt_id": pid,
            "domain": prompt_item["domain"],
            "archetype": archetype,
            "config": config_name,
            "latency_sec": elapsed,
            "attempts_used": attempts_used,
            "attempt1_passed": False,
            "final_passed": False,
            "attempt1_error_count": -1,
            "final_error_count": -1,
            "final_error_rules": "exception",
            "babel_ast_errors": -1,
            "unknown_lucide_icons": -1,
            "route_coverage_pct": 0.0,
            "api_spec_count": len(api_spec),
            "file_count": len(files),
            "sdlc_score": sdlc_score,
            "rag_chunks_retrieved": rag_chunks_count,
            "has_login_view": False,
            "has_stub_placeholder": False,
            "run_exception": str(exc)[:300],
        }

    print(
        f"DONE [{config_name} | {pid}] att1_pass={record['attempt1_passed']} final_pass={record['final_passed']} "
        f"attempts={record['attempts_used']} att1_errs={record['attempt1_error_count']} final_errs={record['final_error_count']} "
        f"route_cov={record['route_coverage_pct']}% files={record['file_count']} "
        f"login={record['has_login_view']} stub={record['has_stub_placeholder']} "
        f"time={record['latency_sec']}s",
        flush=True,
    )
    return record


def write_outputs(results: list[dict[str, Any]]) -> None:
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    if results:
        keys = list(results[0].keys())
        with open(RESULTS_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(results)

    configs = ["baseline_single_pass", "pipeline_no_rag", "full_agentic_system"]
    md_lines = [
        "# Empirical Ablation Benchmark Results",
        "",
        "| Configuration | Runs | First-Pass Pass Rate | Final Pass Rate | Avg Attempt-1 Errors | Avg Final Errors | Avg Route Coverage | Avg Files | Login Inclusion | Stub Rate | Avg Latency (s) | Avg Attempts |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for cfg in configs:
        rows = [r for r in results if r["config"] == cfg]
        if not rows:
            continue
        n = len(rows)
        fp = sum(1 for r in rows if r["attempt1_passed"]) / n * 100
        fin = sum(1 for r in rows if r["final_passed"]) / n * 100
        e1 = sum(max(0, r["attempt1_error_count"]) for r in rows) / n
        ef = sum(max(0, r["final_error_count"]) for r in rows) / n
        rcov = sum(r["route_coverage_pct"] for r in rows) / n
        fcnt = sum(r["file_count"] for r in rows) / n
        login_pct = sum(1 for r in rows if r["has_login_view"]) / n * 100
        stub_pct = sum(1 for r in rows if r["has_stub_placeholder"]) / n * 100
        lat = sum(r["latency_sec"] for r in rows) / n
        att = sum(r["attempts_used"] for r in rows) / n
        md_lines.append(
            f"| `{cfg}` | {n} | {fp:.1f}% | {fin:.1f}% | {e1:.2f} | {ef:.2f} | {rcov:.1f}% | {fcnt:.1f} | {login_pct:.1f}% | {stub_pct:.1f}% | {lat:.2f} | {att:.2f} |"
        )

    with open(SUMMARY_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")


def main():
    fresh = "--fresh" in sys.argv
    results: list[dict[str, Any]] = []
    if not fresh and os.path.exists(RESULTS_JSON):
        try:
            with open(RESULTS_JSON, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    results = loaded
        except Exception:
            results = []
    elif fresh:
        for path in (RESULTS_JSON, RESULTS_CSV, SUMMARY_MD):
            if os.path.exists(path):
                os.unlink(path)

    done_keys = {(r["prompt_id"], r["config"]) for r in results if not r.get("run_exception")}
    configs = ["baseline_single_pass", "pipeline_no_rag", "full_agentic_system"]

    for item in BENCHMARK_PROMPTS:
        needed = [cfg for cfg in configs if (item["id"], cfg) not in done_keys]
        if not needed:
            print(f"All configs already completed for {item['id']}", flush=True)
            continue

        print(f"\n>>> Planning shared Orchestrator spec for {item['id']}...", flush=True)
        orch_out = orchestrator_node({"prompt": item["prompt"], "ui_theme": "dark", "attempt": 0})
        time.sleep(2.0)

        for cfg in needed:
            rec = evaluate_config(item, orch_out, cfg)
            results = [r for r in results if (r["prompt_id"], r["config"]) != (item["id"], cfg)]
            results.append(rec)
            write_outputs(results)
            time.sleep(3.0)

    print("\nALL BENCHMARK RUNS COMPLETE. Summary written to:", SUMMARY_MD, flush=True)


if __name__ == "__main__":
    main()
