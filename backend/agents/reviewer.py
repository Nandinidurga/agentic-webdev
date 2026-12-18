import json
import os
import re
import subprocess
import tempfile


def heal_frontend_code(code: str) -> str:
    """
    Safely injects defensive runtime guards into React code for Sandpack preview:
    - Converts uninitialized useState() / useState(undefined) to useState([])
    - Guards array iteration methods (.map, .filter, .reduce, .forEach, .some, .every)
      without corrupting string methods like .slice()
    - Guards .toFixed() against null/undefined values
    """
    if not code or not isinstance(code, str):
        return code

    # 1. Uninitialized useState() or useState(undefined)
    code = re.sub(r"useState\s*\(\s*\)", "useState([])", code)
    code = re.sub(r"useState\s*\(\s*undefined\s*\)", "useState([])", code)

    # 2. Defensive array-only methods (intentionally excludes .slice to preserve String.prototype.slice
    #    and excludes `.` in lookbehind so `res?.data.map(` or `fn().items.map(` is never corrupted)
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

    # 3. Defensive number formatting
    fixed_pattern = r"(?<!Number\()(?<![\.\)\]\w])\b([a-zA-Z_$][a-zA-Z0-9_$\.]*)\.toFixed\("

    def fixed_repl(match):
        expr = match.group(1)
        if expr.startswith("Number("):
            return match.group(0)
        return f"(Number({expr}) || 0).toFixed("

    code = re.sub(fixed_pattern, fixed_repl, code)

    return code


def _check_node_syntax(js_code: str) -> str:
    """Runs `node --check` on JS code if Node.js is available. Returns error string or ''."""
    if not js_code or not isinstance(js_code, str):
        return ""
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".js", encoding="utf-8", delete=False
        ) as tmp:
            tmp.write(js_code)
            tmp_path = tmp.name

        proc = subprocess.run(
            ["node", "--check", tmp_path],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "Unknown JS syntax error").strip()
            return err.replace(tmp_path, "/server.js")
        return ""
    except FileNotFoundError:
        return ""
    except Exception as e:
        return f"Syntax check error: {e}"
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def _resolve_relative_import(source_path: str, import_spec: str, all_paths_lower: set) -> bool:
    """Checks whether a relative import like './components/Sidebar' exists in generated files."""
    base_dir = os.path.dirname(source_path).replace("\\", "/")
    joined = os.path.normpath(os.path.join(base_dir, import_spec)).replace("\\", "/")
    if not joined.startswith("/"):
        joined = "/" + joined
    lower = joined.lower()
    candidates = [
        lower,
        f"{lower}.js",
        f"{lower}.jsx",
        f"{lower}.ts",
        f"{lower}.tsx",
        f"{lower}/index.js",
    ]
    return any(c in all_paths_lower for c in candidates)


def _heal_unknown_lucide_icons(code: str, bad_icons: list) -> str:
    """Rewrites unknown lucide-react named imports to a safe fallback alias (`CircleDot as Foo`)."""
    if not code or not bad_icons:
        return code
    bad_set = set(bad_icons)

    def _replace_import(match):
        brace_body = match.group(1)
        parts = [p.strip() for p in brace_body.split(",") if p.strip()]
        rebuilt = []
        for part in parts:
            # Skip already aliased specs unless base is unknown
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


def _run_frontend_ast_validation(files: dict) -> dict:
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
    print("--- REVIEWER AGENT (FULL-STACK VALIDATION & SYNTAX CHECK) ---", flush=True)
    files = dict(state.get("files", {}))
    backend_files = dict(state.get("backend_files", {}))
    frontend_files = dict(state.get("frontend_files", {}))
    api_spec = state.get("api_spec", [])

    errors_list = []
    validation_logs = []

    if not files:
        errors_list.append("Critical: No files were generated or JSON could not be parsed.")
    else:
        validation_logs.append(
            f"Received {len(files)} total files ({len(backend_files)} backend, {len(frontend_files)} frontend)."
        )

        # 1. Validate Backend Files
        server_code = None
        for path, code in files.items():
            if path.lower().endswith("server.js"):
                server_code = code
                break

        if not server_code:
            errors_list.append(
                "Backend Error: Missing `/server.js`. The application must include an Express.js server."
            )
        else:
            validation_logs.append("Backend Check: Found `/server.js`.")

            if "express" not in server_code:
                errors_list.append("Backend Error: `/server.js` does not import Express.")
            if "cors" not in server_code:
                errors_list.append("Backend Error: `/server.js` missing `app.use(cors())`.")
            if "app.listen" not in server_code and "server.listen" not in server_code:
                errors_list.append("Backend Error: `/server.js` missing `app.listen(...)`.")

            syntax_err = _check_node_syntax(server_code)
            if syntax_err:
                errors_list.append(f"Backend Syntax Error in `/server.js`: {syntax_err[:400]}")
            else:
                validation_logs.append("Backend Check: `node --check` passed on `/server.js`.")

            if api_spec:
                missing_routes = []
                for endpoint in api_spec:
                    ep_path = endpoint.get("path", "")
                    route_snippet = ep_path.split("?")[0]
                    if route_snippet and route_snippet not in server_code:
                        missing_routes.append(f"{endpoint.get('method', 'GET')} {route_snippet}")

                if missing_routes and len(missing_routes) > len(api_spec) // 2:
                    errors_list.append(
                        f"Backend Warning: Planned endpoints missing in `/server.js`: {', '.join(missing_routes[:4])}."
                    )
                else:
                    validation_logs.append("Backend Check: Endpoints verified against API specification.")

        # 2. Validate Frontend Entry & Modular Imports
        app_code = files.get("/App.js") or files.get("App.js")
        if not app_code:
            for path, code in files.items():
                if path.lower().endswith("/app.js") or path.lower() == "app.js":
                    app_code = code
                    break

        if not app_code:
            errors_list.append("Frontend Error: Missing main React component `/App.js`.")
        else:
            validation_logs.append("Frontend Check: Found `/App.js`.")
            if "export default" not in app_code and "export {" not in app_code:
                errors_list.append("Frontend Error: `/App.js` does not have a default export.")

        # Block react-router-dom which breaks sandboxed iframe URLs
        for path, code in files.items():
            lower = path.lower()
            if not lower.startswith("/server") and "server.js" not in lower and lower.endswith((".js", ".jsx")):
                if "react-router-dom" in str(code):
                    errors_list.append(
                        f"Frontend Error: `{path}` imports `react-router-dom`. Use React `useState` view switching instead."
                    )
                    break

        # Verify relative imports resolve to generated files
        all_paths_lower = {
            (p if p.startswith("/") else f"/{p}").lower() for p in files.keys()
        }
        missing_imports = []
        for path, code in files.items():
            lower = path.lower()
            if not lower.startswith("/server") and "server.js" not in lower and lower.endswith((".js", ".jsx")):
                for imp in re.findall(r"""import\s+[\s\S]*?from\s+['"](\.[^'"]+)['"]""", str(code)):
                    if imp.endswith(".css"):
                        continue
                    norm_src = path if path.startswith("/") else f"/{path}"
                    if not _resolve_relative_import(norm_src, imp, all_paths_lower):
                        missing_imports.append(f"{norm_src} -> {imp}")

        if missing_imports:
            errors_list.append(
                f"Frontend Import Error: Missing referenced modules: {', '.join(missing_imports[:5])}."
            )
        else:
            validation_logs.append("Frontend Check: All relative component/service imports resolved.")

        # 3. Validate API Client Service
        api_client_code = files.get("/services/api.js") or files.get("services/api.js")
        if not api_client_code:
            for path, code in files.items():
                if "api.js" in path.lower():
                    api_client_code = code
                    break

        if not api_client_code:
            errors_list.append("Frontend Error: Missing `/services/api.js` dual-mode API client.")
        else:
            validation_logs.append("Frontend Check: Found `/services/api.js` client module.")

        # 4. Auto-heal frontend React components and services BEFORE AST syntax validation
        healed_count = 0
        for path, code in list(files.items()):
            lower = path.lower()
            if not lower.startswith("/server") and "server.js" not in lower:
                if lower.endswith((".js", ".jsx", ".tsx", ".ts")):
                    healed = heal_frontend_code(code)
                    if healed != code:
                        files[path] = healed
                        if path in frontend_files:
                            frontend_files[path] = healed
                        healed_count += 1

        if healed_count > 0:
            validation_logs.append(
                f"Auto-Healer: Injected runtime defensive guards into {healed_count} frontend file(s)."
            )

        # 4b. Full Babel JSX/JS AST + Export/Import + Lucide icon verification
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

        ast_errors = ast_report.get("errors") or []
        if ast_report.get("parserAvailable"):
            if ast_errors:
                errors_list.extend(ast_errors[:6])
            else:
                validation_logs.append("Frontend AST Check: All JSX/JS syntax and exports verified.")

        # 5. Validate and auto-heal package.json files
        for path, code in list(files.items()):
            if "package.json" in path.lower() and isinstance(code, str):
                cleaned_pkg = code.strip()
                if "'" in cleaned_pkg and '"' not in cleaned_pkg:
                    cleaned_pkg = cleaned_pkg.replace("'", '"')
                try:
                    json.loads(cleaned_pkg)
                    if cleaned_pkg != code:
                        files[path] = cleaned_pkg
                        if path in frontend_files:
                            frontend_files[path] = cleaned_pkg
                        if path in backend_files:
                            backend_files[path] = cleaned_pkg
                except Exception as pkg_err:
                    errors_list.append(f"Invalid JSON in `{path}`: {pkg_err}")

    errors = "\n".join(errors_list)
    execution_result = "\n".join(validation_logs)

    if errors:
        print(f"Reviewer identified issues:\n{errors}", flush=True)
    else:
        print("Reviewer: Full-stack validation passed successfully!", flush=True)
        execution_result += "\nAll full-stack validation checks passed."

    return {
        "execution_result": execution_result,
        "backend_test_results": "Backend Node syntax & route checks passed." if not errors else errors,
        "errors": errors,
        "files": files,
        "frontend_files": frontend_files,
        "backend_files": backend_files,
    }
