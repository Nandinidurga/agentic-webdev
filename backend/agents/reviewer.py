import json
import os
import re
import subprocess
import sys

# Ensure backend root is in Python path for local module imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from validators import StructuredError, validate_all


def heal_frontend_code(code: str) -> str:
    """
    Safely injects defensive runtime guards into React code for Sandpack preview:
    - Converts uninitialized useState() / useState(undefined) to useState([])
    - Guards array iteration methods (.map, .filter, .reduce, .forEach, .some, .every)
      without corrupting chained `.data.map(` or `.slice()`
    - Guards .toFixed() against null/undefined values
    """
    if not code or not isinstance(code, str):
        return code

    code = re.sub(r"useState\s*\(\s*\)", "useState([])", code)
    code = re.sub(r"useState\s*\(\s*undefined\s*\)", "useState([])", code)

    array_pattern = (
        r"(?<![\)\w\?\]\.])\b([a-zA-Z_$][a-zA-Z0-9_$]*(?:\.[a-zA-Z_$][a-zA-Z0-9_$]*)*)"
        r"\.(map|filter|reduce|forEach|some|every)\("
    )

    def array_repl(match):
        var_chain = match.group(1)
        method = match.group(2)
        base = var_chain.split(".")[0]
        if base in ("Array", "React", "Promise", "Object", "JSON", "Math", "console"):
            return match.group(0)
        return f"({var_chain} || []).{method}("

    code = re.sub(array_pattern, array_repl, code)

    fixed_pattern = r"(?<!Number\()(?<![\.\)\]\w])\b([a-zA-Z_$][a-zA-Z0-9_$\.]*)\.toFixed\("

    def fixed_repl(match):
        expr = match.group(1)
        if expr.startswith("Number("):
            return match.group(0)
        return f"(Number({expr}) || 0).toFixed("

    code = re.sub(fixed_pattern, fixed_repl, code)
    return code


def _heal_unknown_lucide_icons(code: str, bad_icons: list[str]) -> str:
    """Rewrites unknown lucide-react named imports to a safe fallback alias (`CircleDot as Foo`)."""
    if not code or not bad_icons:
        return code
    bad_set = set(bad_icons)

    def _replace_import(match):
        brace_body = match.group(1)
        parts = [p.strip() for p in brace_body.split(",") if p.strip()]
        rebuilt = []
        for part in parts:
            if " as " in part:
                src_name, local_name = [x.strip() for x in part.split(" as ", 1)]
                if src_name in bad_set:
                    rebuilt.append(f"CircleDot as {local_name}")
                else:
                    rebuilt.append(part)
            elif part in bad_set:
                rebuilt.append(f"CircleDot as {part}")
            else:
                rebuilt.append(part)
        return f"import {{ {', '.join(rebuilt)} }} from {match.group(2)}"

    return re.sub(
        r"""import\s*\{([^}]+)\}\s*from\s*(['"]lucide-react['"])""",
        _replace_import,
        code,
        flags=re.MULTILINE,
    )


def _run_frontend_ast_validation(files: dict[str, str]) -> dict:
    """Runs validate_frontend.js via Node to parse JSX/JS AST, verify exports/imports, and check icons."""
    validator_path = os.path.join(os.path.dirname(__file__), "validate_frontend.js")
    if not os.path.exists(validator_path):
        return {"errors": [], "unknownLucideIcons": {}, "parserAvailable": False}
    try:
        proc = subprocess.run(
            ["node", validator_path],
            input=json.dumps({"files": files}),
            capture_output=True,
            text=True,
            timeout=10,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return json.loads(proc.stdout.strip())
    except Exception as e:
        print(f"Frontend AST validation skipped: {e}", flush=True)
    return {"errors": [], "unknownLucideIcons": {}, "parserAvailable": False}


def reviewer_node(state):
    print("--- REVIEWER AGENT (FULL-STACK VALIDATION) ---")
    cancel_event = state.get("cancel_event")
    if cancel_event and cancel_event.is_set():
        raise TimeoutError("Reviewer execution aborted: shared cancel flag active.")

    files = dict(state.get("files", {}))
    backend_files = dict(state.get("backend_files", {}))
    frontend_files = dict(state.get("frontend_files", {}))
    api_spec = state.get("api_spec", [])
    current_attempt = state.get("attempt", 0)

    structured_errors: list[StructuredError] = []
    validation_logs: list[str] = []

    if not files:
        structured_errors.append(
            {
                "file": "general",
                "line": 1,
                "rule": "syntax",
                "message": "Critical: No files were generated or JSON could not be parsed.",
            }
        )
    else:
        validation_logs.append(
            f"Received {len(files)} total files ({len(backend_files)} backend, {len(frontend_files)} frontend)."
        )

        # 1. Structural requirements: Backend Server
        server_code = None
        for path, code in files.items():
            if path.lower().endswith("server.js"):
                server_code = code
                break

        if not server_code:
            structured_errors.append(
                {
                    "file": "/server.js",
                    "line": 1,
                    "rule": "route-contract",
                    "message": "Backend Error: Missing `/server.js`. The application must include an Express.js server.",
                }
            )
        else:
            validation_logs.append("Backend Check: Found /server.js.")
            if "cors" not in server_code.lower():
                structured_errors.append(
                    {
                        "file": "/server.js",
                        "line": 1,
                        "rule": "route-contract",
                        "message": "Backend Warning: CORS middleware is recommended to avoid browser network errors.",
                    }
                )

        # 2. Structural requirements: Frontend Entrypoint
        app_code = None
        for path, code in files.items():
            if (
                path.lower().endswith("/app.js")
                or path.lower() == "app.js"
                or path.lower().endswith("/app.tsx")
                or path.lower().endswith("/app.jsx")
            ):
                app_code = code
                break

        if not app_code:
            structured_errors.append(
                {
                    "file": "/App.js",
                    "line": 1,
                    "rule": "syntax",
                    "message": "Frontend Error: Missing primary React component (/App.js).",
                }
            )
        else:
            validation_logs.append("Frontend Check: Found React entry component.")

        # 3. Auto-heal unknown lucide-react icons & optionally apply safe regex healer
        ast_report = _run_frontend_ast_validation(files)
        unknown_icons = ast_report.get("unknownLucideIcons") or {}
        if unknown_icons:
            icon_healed = 0
            for ipath, bad_list in unknown_icons.items():
                orig_code = files.get(ipath)
                if isinstance(orig_code, str) and bad_list:
                    fixed_code = _heal_unknown_lucide_icons(orig_code, bad_list)
                    if fixed_code != orig_code:
                        files[ipath] = fixed_code
                        if ipath in frontend_files:
                            frontend_files[ipath] = fixed_code
                        icon_healed += 1
            if icon_healed > 0:
                validation_logs.append(
                    f"Auto-Healer: Aliased unknown lucide-react icons safely in {icon_healed} file(s)."
                )
                ast_report = _run_frontend_ast_validation(files)

        if os.getenv("HEAL_REGEX", "0") == "1":
            for path, code in list(files.items()):
                lower = path.lower()
                if not lower.startswith("/server") and "server.js" not in lower:
                    if lower.endswith((".js", ".jsx", ".tsx", ".ts")):
                        healed = heal_frontend_code(code)
                        if healed != code:
                            files[path] = healed
                            if path in frontend_files:
                                frontend_files[path] = healed

        # 4. Run full AST & static validators suite
        static_errors = validate_all(files, api_spec)
        structured_errors.extend(static_errors)

        # 5. Surface any export mismatch / missing relative module errors from Babel AST check
        if ast_report.get("parserAvailable"):
            for ast_err in ast_report.get("errors") or []:
                if "Export Mismatch" in ast_err or "imports missing module" in ast_err:
                    file_match = re.search(r"`(/[^`\s]+)`", ast_err)
                    err_file = file_match.group(1) if file_match else "/App.js"
                    structured_errors.append(
                        {
                            "file": err_file,
                            "line": 1,
                            "rule": "syntax",
                            "message": ast_err,
                        }
                    )

        # 6. Anti-stub completeness gate: reject placeholder text in generated UI files
        stub_patterns = (
            r"this area would contain",
            r"would contain crud",
            r"crud tables?\s+(?:go|would go|for .*)\s*here",
            r"content goes here",
            r"coming soon",
            r"to be implemented",
            r"under construction",
            r"placeholder for\s+[a-z]+",
        )
        stub_regex = re.compile("|".join(stub_patterns), re.IGNORECASE)
        for path, code in files.items():
            lower = path.lower()
            if (
                isinstance(code, str)
                and not lower.startswith("/server")
                and "server.js" not in lower
                and lower.endswith((".js", ".jsx", ".ts", ".tsx"))
            ):
                match = stub_regex.search(code)
                if match:
                    line_no = code[: match.start()].count("\n") + 1
                    structured_errors.append(
                        {
                            "file": path,
                            "line": line_no,
                            "rule": "syntax",
                            "message": (
                                f"Stub/placeholder text detected in `{path}` ('{match.group(0)}'). "
                                "Replace placeholders with complete interactive UI (tables, filters, forms, or charts)."
                            ),
                        }
                    )

    execution_result = "\n".join(validation_logs)

    if structured_errors:
        err_summary = "\n".join(
            [
                f"[{e['file']}:{e['line']}] ({e['rule']}) {e['message']}"
                for e in structured_errors
            ]
        )
        print(
            f"Reviewer identified {len(structured_errors)} issues (attempt {current_attempt}):\n{err_summary}"
        )
    else:
        print("Reviewer: Full-stack validation passed successfully!", flush=True)
        execution_result += "\nAll full-stack validation checks passed."

    return {
        "execution_result": execution_result,
        "backend_test_results": (
            "Backend static validation complete."
            if not structured_errors
            else "\n".join(
                [f"[{e['file']}:{e['line']}] {e['message']}" for e in structured_errors]
            )
        ),
        "errors": structured_errors,
        "files": files,
        "frontend_files": frontend_files,
        "backend_files": backend_files,
        "attempt": current_attempt,
        "cancel_event": cancel_event,
    }
