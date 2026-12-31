# An SDLC-Gated, Archetype-Adaptive Multi-Agent LLM Architecture with Dual-Domain RAG and Deterministic Verification for Full-Stack Web Application Synthesis

**Authors:** Nandini Durga Surisetty, K. Krupavathi, J. Lakshmi Sowmya, M. Sravya, N. Ganesh, B. Manideep  
**Guide:** Dr. T. Kameswara Rao  
**Affiliation:** Department of Computer Science & Engineering (Artificial Intelligence & Machine Learning), Vasireddy Venkatadri Institute of Technology (VVIT), Nambur, Guntur, Andhra Pradesh, India  

> [!NOTE]
> All architecture specifications, repository counts (`5,252` ChromaDB chunks across `236` source files), verification test suites, and benchmark tables in this paper are grounded directly in verified workspace files and live experimental runs recorded in [benchmark_results.json](file:///e:/agentic-webdev/scripts/benchmark_results.json) and [benchmark_summary.md](file:///e:/agentic-webdev/scripts/benchmark_summary.md). An artifact copy is also maintained in the session artifact directory.

---

## Abstract

Large Language Models (LLMs) show strong potential for automated software synthesis, yet naive prompt-to-application generators suffer from single-template bias (forcing diverse prompts into rigid CRUD dashboards), unimplemented placeholder UI stubs, mismatched frontend-backend REST contracts, hallucinated third-party packages, and runtime sandbox crashes. To solve these challenges across arbitrary open-ended prompts, we present **Agentic IDE**, an autonomous full-stack web application engineering framework built on a four-stage **LangGraph** state machine (`Orchestrator → Knowledge → Coder → Reviewer`) governed by a mandatory **Software Development Life Cycle (SDLC) Pre-Generation Gate**. Before generating source code, the Orchestrator classifies prompts into domain-authentic application archetypes (`storefront`, `kanban`, `feed`, `interactive`, `dashboard`), produces a formal Requirements & Design contract (`sdlc_spec`, `api_spec`), and renders interactive multi-screen SVG UI mockups (`demo_spec`) requiring user and rule sign-off. A dual-domain ChromaDB Retrieval-Augmented Generation (RAG) store (`5,252` chunks across `236` Express and React documents using `384`-d ONNX `all-MiniLM-L6-v2` embeddings) feeds a parallel, delimited-block Coder backed by resilient multi-provider routing (`openai/gpt-oss-120b` via Groq with automatic failover to `gemini-2.5-flash`). Deterministic static and AST verification—combining `node --check`, `esbuild` JSX transformation, Babel AST export/import resolution, Express route-contract matching with dynamic query-template awareness, `lucide-react` export introspection with `CircleDot` aliasing, and anti-stub detection—drives targeted file-level self-healing up to three attempts. Across an expanded `24`-run controlled ablation spanning eight cross-archetype prompts (portals, storefront, kanban board, team chat, and interactive quiz), `full_agentic_system` achieved **`87.5%` (`7/8`) final validation pass rate** (`0` timeouts, `100.0%` planned route coverage, `100.0%` login gateway inclusion, `0.0%` placeholder stubs, `50.74s` mean latency), outperforming both `baseline_single_pass` (`75.0%`) and `pipeline_no_rag` (`62.5%` overall, `83.3%` non-timeout) while demonstrating live token-limit failover recovery.

**Keywords:** Multi-Agent Systems, Large Language Models, LangGraph, Retrieval-Augmented Generation (RAG), Software Development Life Cycle (SDLC), Archetype-Adaptive UI Synthesis, Automated Static Analysis.

---

## I. Introduction

End-to-end full-stack synthesis from arbitrary natural-language prompts requires simultaneous consistency across backend HTTP APIs, stateful in-memory stores, authentication workflows, client data services, and interactive UI components. Conventional single-pass prompt-to-code systems fail along six recurring dimensions:

1. **Template Rigidity (Prompt Overfitting):** Many LLM studio templates lock outputs into a single fixed layout (KPI cards + CRUD table), misrendering e-commerce storefronts, kanban boards, chat feeds, or interactive games/quizzes as generic admin portals.
2. **Syntactic & JSON Escape Failures:** Embedding multi-file source code inside monolithic JSON payloads causes frequent syntax corruption and token-limit truncation.
3. **Client-Server Contract Drift:** Generated client fetch wrappers frequently diverge from Express server routes, especially when URLs append dynamic query strings or template parameters.
4. **Placeholder UI Stubs:** Under token pressure, LLMs omit secondary views in favor of static stub text (e.g., *"This area would contain CRUD tables"*).
5. **Lack of Pre-Coding SE Governance:** Jumping directly from an unvetted prompt to code skips Software Engineering discipline—leaving user roles, functional/non-functional rules, API contracts, and visual screen structure unreviewed.
6. **Runtime Sandbox Fragility:** Uninitialized React state (`useState()`), unguarded `.map()` calls, missing exports, and hallucinated `lucide-react` icons break browser sandboxes at load time.

Our **Agentic IDE** addresses every layer cleanly:

- **Archetype-Adaptive SDLC & Demo Pre-Generation Gate:** `orchestrator.py` and `sdlc_gate.py` evaluate a deterministic 4-phase Software Engineering gate (`Requirements/SRS`, `System & Data Design`, `Modular Architecture`, `V&V Readiness`) and render clickable `1280×760` Light/Dark SVG screen mockups tailored to each prompt's archetype (`storefront`, `kanban`, `feed`, `interactive`, `dashboard`, `table`, `analytics`, `auth`).
- **Dual-Domain ChromaDB RAG Store:** Local `384`-d ONNX `all-MiniLM-L6-v2` index storing `5,252` chunks across `236` Express (`domain="backend"`, `43` chunks) and React (`domain="frontend"`, `5,209` chunks) reference files.
- **Parallel Delimited Coder with Targeted Retry & Auth Parity:** Concurrent Backend (`/server.js`) and Frontend (`/App.js`, `/services/api.js`, `/components/LoginView.js`, and bespoke domain `/components/*.js`) emission using `=== FILE: /path ===` delimiters, Groq→Gemini automatic failover, and per-file error recovery.
- **Deterministic Static & Babel AST Reviewer:** Zero-LLM automated verification combining `node --check`, `esbuild`, Babel AST export/import cross-checking with exact offending-file localization, Express router/chain/query-template route contract validation, `lucide-react` introspection, and anti-stub UI enforcement.
- **Expanded Cross-Archetype Ablation Evaluation:** `24` controlled runs across eight diverse applications covering enterprise portals as well as non-admin interactive archetypes.

---

## II. Related Work & Gap Analysis

General code-completion LLMs target localized function synthesis rather than coordinated multi-file client-server engineering. Multi-agent frameworks such as MetaGPT and ChatDev introduce role separation across software lifecycle stages, but frequently rely on probabilistic LLM-as-judge code reviews that consume extra tokens and risk false approvals. Conversely, browser execution environments such as CodeSandbox Sandpack reject Node-only packages and surface blank screens on mismatched relative exports or undefined state arrays. Agentic IDE pairs role-separated multi-agent generation with **deterministic static/AST program verification** inside a bounded self-healing loop, gated upfront by **SDLC + multi-screen visual approval** and **polymorphic domain layouts**.

---

## III. System Architecture

The system comprises a **Next.js 16 + Sandpack React** studio frontend ([page.tsx](file:///e:/agentic-webdev/frontend/src/app/page.tsx), [DemoPreview.tsx](file:///e:/agentic-webdev/frontend/src/components/DemoPreview.tsx)) wired over HTTP/JSON to a **FastAPI + LangGraph** engine ([main.py](file:///e:/agentic-webdev/backend/main.py), [graph.py](file:///e:/agentic-webdev/backend/graph.py)).

```mermaid
flowchart TD
    U["Arbitrary Prompt + Multi-File Uploads (.pdf, .sql, .json, images) + Theme"] --> P["POST /preview"]
    P --> O["Orchestrator Agent (llm_factory Router + Archetype Classifier)"]
    O --> SDLC["SDLC Pre-Generation Gate (sdlc_gate.py)"]
    O --> SVG["Archetype-Adaptive SVG Demo Pictures (orchestrator.py)"]
    SDLC --> UI["Interactive DemoPreview Gate (Screens + 4-Phase SE Checklist)"]
    SVG --> UI
    UI -->|"User Approves SDLC Sign-off & Start Build"| G["POST /generate (Enforces sdlc_approved)"]
    G --> LG["LangGraph StateGraph (graph.py)"]
    LG --> K["Knowledge Agent: Dual-Domain ChromaDB RAG (5,252 chunks, 384-d)"]
    K --> C["Parallel Coder Agent: Express Backend + Polymorphic React Frontend"]
    C --> R["Deterministic Reviewer (validators.py + validate_frontend.js)"]
    R -->|"Errors Found & attempt < MAX_ATTEMPTS"| C
    R -->|"errors == [] or max attempts"| OUT["Sandpack Preview + Tailwind v4 Compile + REST Tester + ZIP Export"]
```

### A. Archetype-Adaptive Orchestrator & Pre-Build SDLC Gate
Inside [orchestrator.py](file:///e:/agentic-webdev/backend/agents/orchestrator.py), prompts of arbitrary length (`>= 5` chars) and multimodal attachments (`.pdf` extracted via `pypdf.PdfReader`, code/schemas, or UI images via multimodal Gemini) are classified by `_infer_archetype()` into `storefront`, `kanban`, `feed`, `interactive`, or `dashboard`. `render_all_demo_images()` renders distinct `1280×760` Light/Dark SVG mockups matching the archetype views alongside a mandatory `auth` view. Concurrently, `evaluate_sdlc_compliance()` in [sdlc_gate.py](file:///e:/agentic-webdev/backend/agents/sdlc_gate.py) validates all four SDLC phases; `POST /generate` enforces `sdlc_approved` and `blocking_issues == []` with HTTP `400` rejection on unapproved builds.

### B. Dual-Domain ChromaDB RAG Corpus
Managed by [rag_ingest.py](file:///e:/agentic-webdev/backend/rag_ingest.py), [ingest_backend_docs.py](file:///e:/agentic-webdev/backend/ingest_backend_docs.py), and [knowledge.py](file:///e:/agentic-webdev/backend/agents/knowledge.py), `backend/chroma_db/chroma.sqlite3` (`35.66 MB`, collection `'langchain'`) indexes `236` unique source files:
- **`domain="backend"`:** `9` curated Express.js, CORS, auth, validation, and REST guides (`43` chunks).
- **`domain="frontend"`:** `227` React.dev documentation and Tailwind/UI pattern files (`5,209` chunks).
- **Offline ONNX Embeddings:** Uses `384`-d `all-MiniLM-L6-v2` via ChromaDB's built-in ONNX `DefaultEmbeddingFunction` (`_ChromaONNXEmbeddings`) locally and `HuggingFaceEmbeddings` in CI, applying `RAG_K=3`, `RAG_SCORE_THRESHOLD=0.35`, and `MAX_CONTEXT_TOKENS=2500` budget packing.

### C. Parallel Delimited Coder, Auth Parity & Resilient Failover
In [coder.py](file:///e:/agentic-webdev/backend/agents/coder.py), `coder_node` invokes `generate_backend` and `generate_frontend` in parallel (`ThreadPoolExecutor(max_workers=2)`, `GENERATION_TIMEOUT=180s`), parsing `=== FILE: /path ===` blocks via [file_parser.py](file:///e:/agentic-webdev/backend/file_parser.py).
- **Multi-Provider Failover ([llm_factory.py](file:///e:/agentic-webdev/backend/llm_factory.py)):** Routes to Groq (`openai/gpt-oss-120b`, `max_tokens=16384`) and fails over seamlessly to `gemini-2.5-flash` on `429` token/rate limits or `413` payload limits.
- **Polymorphic UI + Auth Contract:** Prompts condition custom `/components/*.js` views on the approved `demo_spec` archetype (cart/catalog grids for storefronts, move columns for kanban, channel/message streams for chat/feeds, live interactive stages for quizzes/games, or KPI/CRUD modules for portals) while requiring `/components/LoginView.js`, `/api/auth/login`, `/api/auth/register`, and `/api/auth/me` with dual-mode `/services/api.js` fallback (`admin@demo.com` / `Demo@123`).
- **Component-Level Targeted Retry:** `extract_files_from_errors()` preserves custom `/components/*.js` paths reported by Reviewer AST checks so retries patch only failing files.

### D. Deterministic Static & Babel AST Reviewer
[reviewer.py](file:///e:/agentic-webdev/backend/agents/reviewer.py), [validators.py](file:///e:/agentic-webdev/backend/validators.py), and [validate_frontend.js](file:///e:/agentic-webdev/backend/agents/validate_frontend.js) run five deterministic gates:
1. **`syntax`:** `node --check` (`/server.js`), `esbuild` JSX/TS parsing (`check_syntax.js`), and Babel AST export/import verification attributed directly to the offending component path.
2. **`route-contract`:** Parses `app.METHOD()`, `app.route()` chaining, and `app.use()` mounts (`extract_server_routes`), normalizing `:param` segments and query-builder interpolations (`${query}`, `${qs}`, `${params}`) so dynamic filtering URLs match base server routes cleanly.
3. **`import-allowlist`:** Restricts imports to approved browser/Node packages, introspects installed `lucide-react` exports, and aliases unknown icon names to `CircleDot`.
4. **`package-json`:** Strict `json.loads` validation.
5. **Anti-Stub Check:** Rejects unimplemented UI placeholder strings.

---

## IV. Experimental Setup

We evaluated the updated pipeline using [run_ablation_benchmark.py](file:///e:/agentic-webdev/scripts/run_ablation_benchmark.py) across **eight diverse prompts spanning five application archetypes** (`P1_Hospital` [dashboard], `P2_Ecommerce` [storefront], `P3_CRM` [dashboard], `P4_LMS` [dashboard], `P5_Hotel` [dashboard], `P6_Kanban` [kanban], `P7_Chat` [feed], `P8_Quiz` [interactive]) under **three controlled configurations** sharing identical Orchestrator outputs per prompt (`24` total runs):
1. **`baseline_single_pass`:** Attempt 1 Coder output only (no RAG, no Demo Blueprint/SDLC rules, no Reviewer loop).
2. **`pipeline_no_rag`:** SDLC rules, Demo Blueprint, parallel Coder, and Reviewer self-healing (`MAX_ATTEMPTS=3`), with RAG disabled.
3. **`full_agentic_system`:** Complete pipeline adding Dual-Domain ChromaDB RAG (`5,252` chunks).

---

## V. Empirical Results & Discussion

### Table I: Controlled 3-Configuration Ablation Across 8 Cross-Archetype Domains (`24` Total Runs)

| Configuration | Runs (Completed) | First-Pass Pass Rate | Final Pass Rate (All / Completed) | Avg Final Errors | Avg Route Coverage | Avg Files (All / Completed) | Login Inclusion | Stub Rate | Avg Latency (All / Completed) | Avg Attempts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `baseline_single_pass` | 8 (8) | `75.0%` (`6/8`) | `75.0%` (`6/8`) | `0.50` | `100.0%` | `11.6` / `11.6` | `100.0%` | `0.0%` | **`42.52s`** / `42.52s` | `1.00` |
| `pipeline_no_rag` | 8 (6) | `50.0%` (`4/8`) | `62.5%` (`5/8`) / `83.3%` (`5/6`) | `0.12` | `75.0%` | `9.2` / `12.3` | `75.0%` | `0.0%` | `86.85s` / `55.61s` | `1.38` |
| `full_agentic_system` | **8 (8)** | `62.5%` (`5/8`) | **`87.5%` (`7/8`)** | **`0.12`** | **`100.0%`** | **`11.8` / `11.8`** | **`100.0%`** | `0.0%` | `50.74s` / `50.74s` | `1.62` |

### Table II: Per-Prompt Breakdown Across Archetypes ([benchmark_results.json](file:///e:/agentic-webdev/scripts/benchmark_results.json))

| Prompt | Archetype | `baseline_single_pass` | `pipeline_no_rag` | `full_agentic_system` |
|---|---|---|---|---|
| `P1_Hospital` | `dashboard` | **PASS** (`0` errs, `44.00s`) | **TIMEOUT** (`180s` budget, `180.59s`) | **PASS** (`att=1`, `0` errs, `6` RAG chunks, `36.56s`) |
| `P2_Ecommerce` | `storefront` | **FAIL** (`3` route-contract errs, `38.02s`) | **PASS** (`att=1`, `12` files, `62.33s`) | **FAIL** (`att=3`, `1` route-contract err, `109.05s`) |
| `P3_CRM` | `dashboard` | **PASS** (`0` errs, `73.32s`) | **PASS** (`att=1`, `10` files, `35.18s`) | **PASS** (`att=1`, `13` files, `37.86s`) |
| `P4_LMS` | `dashboard` | **PASS** (`0` errs, `35.71s`) | **PASS** (`att=1`, `15` files, `57.48s`) | **PASS** (`1→0` healed at `att=3`, `56.69s`) |
| `P5_Hotel` | `dashboard` | **PASS** (`0` errs, `32.74s`) | **PASS** (`att=1`, `11` files, `35.81s`) | **PASS** (`att=1`, `11` files, `35.72s`) |
| `P6_Kanban` | `kanban` | **PASS** (`0` errs, `30.22s`) | **FAIL** (`att=3`, `1` Babel AST syntax err, `76.36s`) | **PASS** (`att=1`, `12` files, `39.94s`) |
| `P7_Chat` | `feed` | **PASS** (`0` errs, `31.72s`) | **TIMEOUT** (`180s` budget, `180.52s`) | **PASS** (`att=1`, `9` APIs, `11` files, `33.57s`) |
| `P8_Quiz` | `interactive` | **FAIL** (`1` Babel AST syntax err, `54.40s`) | **PASS** (`1→0` healed at `att=2`, `66.50s`) | **PASS** (`2→0` healed at `att=2`, Groq→Gemini failover, `56.54s`) |

### Key Empirical Findings

1. **Full Agentic RAG + Reviewer Loop Achieves Top Overall Reliability & Generality:**
   `full_agentic_system` passed **`7/8` (`87.5%`)** diverse applications (`100.0%` completion with zero timeouts, `100.0%` route coverage, `100.0%` login inclusion, `0.0%` placeholder stubs), cleanly synthesizing all three non-dashboard archetypes (`P6_Kanban` in `39.94s`, `P7_Chat` with `9` API endpoints in `33.57s`, and `P8_Quiz` healed `2→0` errors in `56.54s`).
2. **Eliminating Query-Template False Positives Resolves `P1_Hospital`:**
   After updating `validate_route_contract()` in [validators.py](file:///e:/agentic-webdev/backend/validators.py) to strip dynamic query-string suffixes (`${query}`), `full_agentic_system` passed `P1_Hospital` on Attempt 1 with `0` errors (`36.56s`), confirming the static/RAG co-evolution fix.
3. **RAG Grounding Stabilizes Latency & Completeness vs. `pipeline_no_rag`:**
   `pipeline_no_rag` experienced two `180s` generation timeouts (`P1_Hospital`, `P7_Chat`) and one unresolved Babel AST syntax error (`P6_Kanban`), dropping its overall pass rate to `62.5%` (`83.3%` on completed runs) with `86.85s` mean latency. Providing `6.0` relevant Express/React RAG chunks per prompt lowered `full_agentic_system` mean latency by **`41.6%`** (`50.74s` vs. `86.85s`) with zero timeouts.
4. **Live Multi-Provider Failover Under Daily Quota Exhaustion:**
   During `P8_Quiz` (`full_agentic_system` Attempt 2), Groq reached its daily `200,000`-token-per-day (`TPD`) cap (`HTTP 429`). `ResilientLLM` immediately failed over to `gemini-2.5-flash` and repaired all `2` reported errors cleanly to pass validation in `56.54s`.

---

## VI. Threats to Validity & Limitations

- **Single-Seed Stochasticity & Provider Throughput:** Each prompt-configuration cell ran once under free-tier API quotas; repeated multi-seed trials are required to establish narrow confidence intervals.
- **Static AST Checks vs. Runtime UI Automation:** Passing `esbuild`, Babel AST export/import verification, route contracts, and anti-stub detection eliminates load/contract crashes, but does not substitute for headless browser Playwright click-through testing inside live Sandpack iframes.
- **In-Memory Backend Persistence:** Generated Express servers manage realistic seeded arrays in memory with dual-mode `/services/api.js` fallback rather than provisioning persistent PostgreSQL/SQLite schemas.

---

## VII. Conclusion & Future Work

We presented an SDLC-gated, archetype-adaptive multi-agent LLM framework for open-ended full-stack web application synthesis. Across eight diverse prompts spanning five UI archetypes (`24` runs), combining dual-domain ChromaDB RAG (`5,252` chunks), delimited parallel synthesis, multi-provider LLM failover, and deterministic Reviewer self-healing reached **`87.5%` (`7/8`) final pass rate** (`50.74s` average latency, `0` timeouts, `100.0%` route coverage, `100.0%` login inclusion, `0.0%` stub rate), outperforming both single-pass baseline (`75.0%`) and non-RAG pipeline (`62.5%`). Future work includes headless Playwright verification inside Sandpack previews and automated SQL/ORM migration generation.

---

## References

1. H. Chase, *LangChain & LangGraph: Stateful Multi-Actor LLM Applications*, 2024.  
2. S. Hong et al., "MetaGPT: Meta Programming for Multi-Agent Collaborative Framework," *ICLR*, 2024.  
3. C. Qian et al., "ChatDev: Communicative Agents for Software Development," *ACL*, 2024.  
4. P. Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks," *NeurIPS*, 2020.  
5. Chroma Team, *ChromaDB Vector Database & ONNX MiniLM Embeddings*, 2024.  
6. Vercel Next.js & CodeSandbox Sandpack Documentation, 2025.  
