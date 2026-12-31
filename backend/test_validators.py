"""
test_validators.py - Comprehensive pytest suite for AST & static validators.

Covers:
1. JS Syntax Check: node --check (server.js), esbuild (App.js/api.js) with file + line.
2. Route Contract: app.METHOD route parsing, :id parameter normalization, api_spec matching, and services/api.js URL mapping.
3. Import Allowlist: react, react-dom, lucide-react (introspecting installed exports), express, cors.
4. package.json: Strict json.loads parsing (no blind single-quote replacement).
5. Reviewer Node: Structured errors output schema [{file, line, rule, message}].
6. Regression tests for audit corruptions:
   - await outside async / illegal await vs valid async/await
   - .data.map and defensive array chaining
   - string .slice (preserving string slicing from array healer corruption)
   - comments (inline // and multi-line /* */ with quotes and braces)
7. Delimited Block Parser & Targeted File Re-request Tests.
"""

import os
import sys

# Ensure backend root is on Python sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.coder import re_request_single_file
from agents.reviewer import reviewer_node
from file_parser import parse_delimited_files
from validators import (
    normalize_route_path,
    validate_import_allowlist,
    validate_package_json,
    validate_route_contract,
    validate_syntax,
)

# ==============================================================================
# 1. JS SYNTAX CHECK TESTS (node --check & esbuild)
# ==============================================================================

def test_syntax_valid_server_js():
    files = {
        "/server.js": "const express = require('express');\nconst app = express();\napp.listen(5000);\n"
    }
    errors = validate_syntax(files)
    assert errors == []


def test_syntax_invalid_server_js():
    # server.js with broken syntax
    files = {
        "/server.js": "const express = require('express');\nconst app = ;\napp.listen(5000);"
    }
    errors = validate_syntax(files)
    assert len(errors) == 1
    err = errors[0]
    assert err["file"] == "/server.js"
    assert err["rule"] == "syntax"
    assert err["line"] == 2
    assert "SyntaxError" in err["message"] or "Unexpected token" in err["message"]


def test_syntax_valid_app_js_esbuild():
    files = {
        "/App.js": (
            "import React, { useState } from 'react';\n"
            "export default function App() {\n"
            "  const [count, setCount] = useState(0);\n"
            "  return <div className=\"p-4\"><button onClick={() => setCount(c => c + 1)}>Count: {count}</button></div>;\n"
            "}\n"
        )
    }
    errors = validate_syntax(files)
    assert errors == []


def test_syntax_invalid_app_js_esbuild():
    # JSX with mismatched closing tags
    files = {
        "/App.js": (
            "import React from 'react';\n"
            "export default function App() {\n"
            "  return <div><span>Mismatched</div>;\n"
            "}\n"
        )
    }
    errors = validate_syntax(files)
    assert len(errors) >= 1
    assert any(e["file"] == "/App.js" and e["rule"] == "syntax" for e in errors)
    first = errors[0]
    assert first["line"] == 3


def test_syntax_valid_api_js_esbuild():
    files = {
        "/services/api.js": (
            "export async function fetchItems() {\n"
            "  const res = await fetch('http://localhost:5000/api/items');\n"
            "  return res.json();\n"
            "}\n"
        )
    }
    errors = validate_syntax(files)
    assert errors == []


# ==============================================================================
# 2. AUDIT CORRUPTION REGRESSION TESTS
# ==============================================================================

def test_regression_illegal_await_syntax():
    """Regression: top-level or synchronous function with invalid await is caught."""
    files = {
        "/App.js": (
            "function syncFunction() {\n"
            "  const res = await fetch('/api/data');\n"
            "  return res;\n"
            "}\n"
        )
    }
    errors = validate_syntax(files)
    assert len(errors) >= 1
    assert any("await" in e["message"].lower() for e in errors)


def test_regression_valid_await_inside_async():
    """Regression: valid async/await expressions are preserved and pass syntax checking."""
    files = {
        "/services/api.js": (
            "export const getTodos = async () => {\n"
            "  try {\n"
            "    const response = await fetch('/api/todos');\n"
            "    if (!response.ok) throw new Error('Network error');\n"
            "    return await response.json();\n"
            "  } catch (err) {\n"
            "    return [];\n"
            "  }\n"
            "};\n"
        )
    }
    errors = validate_syntax(files)
    assert errors == []


def test_regression_data_map_syntax():
    """Regression: (res.data || []).map(...) and chained array calls pass without syntax corruption."""
    files = {
        "/App.js": (
            "import React from 'react';\n"
            "export default function App({ result }) {\n"
            "  const list = (result?.data || []).map((item, idx) => (\n"
            "    <li key={idx}>{item.title}</li>\n"
            "  ));\n"
            "  return <ul>{list}</ul>;\n"
            "}\n"
        )
    }
    errors = validate_syntax(files)
    assert errors == []


def test_regression_string_slice_integrity():
    """Regression: string .slice() calls (e.g. auth header token stripping) must NOT be mangled or corrupted."""
    files = {
        "/server.js": (
            "const express = require('express');\n"
            "const app = express();\n"
            "app.use((req, res, next) => {\n"
            "  const header = req.headers['authorization'] || '';\n"
            "  const token = header.startsWith('Bearer ') ? header.slice(7) : '';\n"
            "  const prefix = 'sample_string'.slice(0, 6);\n"
            "  req.token = token;\n"
            "  req.prefix = prefix;\n"
            "  next();\n"
            "});\n"
            "app.listen(5000);\n"
        )
    }
    errors = validate_syntax(files)
    assert errors == []


def test_regression_complex_comments():
    """Regression: single-line and multi-line comments containing quotes, brackets, and code snippets pass cleanly."""
    files = {
        "/App.js": (
            "import React from 'react';\n"
            "// Single line comment: Don't break on quotes or { brackets }\n"
            "/*\n"
            " * Multi-line JSDoc comment\n"
            " * const broken = 'test';\n"
            " * <div>nested JSX comment</div>\n"
            " */\n"
            "export default function App() {\n"
            "  return <div>Comments safe</div>;\n"
            "}\n"
        )
    }
    errors = validate_syntax(files)
    assert errors == []


def test_regression_unclosed_block_comment_detected():
    """Regression: unclosed block comment is identified as syntax error with exact line."""
    files = {
        "/App.js": (
            "import React from 'react';\n"
            "/* unclosed comment start\n"
            "export default function App() {\n"
            "  return <div>Test</div>;\n"
            "}\n"
        )
    }
    errors = validate_syntax(files)
    assert len(errors) >= 1
    assert any(e["rule"] == "syntax" for e in errors)

def test_normalize_optional_route_parameter():
    assert normalize_route_path("/api/users/:userId?") == "/api/users/:id?"


def test_normalize_required_route_parameter():
    assert normalize_route_path("/api/users/:userId") == "/api/users/:id"


def test_normalize_query_string_with_value():
    assert normalize_route_path("/api/items?limit=10") == "/api/items"


def test_normalize_query_string_without_value():
    assert normalize_route_path("/api/items?search") == "/api/items"


def test_normalize_trailing_slash():
    assert normalize_route_path("/api/items/") == "/api/items"
# ==============================================================================
# 3. ROUTE CONTRACT CHECK TESTS
# ==============================================================================

def test_route_contract_all_routes_matched():
    server_code = (
        "const express = require('express');\n"
        "const app = express();\n"
        "app.get('/api/items', (req, res) => res.json([]));\n"
        "app.post('/api/items', (req, res) => res.json({}));\n"
        "app.delete('/api/items/:id', (req, res) => res.json({ success: true }));\n"
        "app.listen(5000);\n"
    )
    api_spec = [
        {"method": "GET", "path": "/api/items"},
        {"method": "POST", "path": "/api/items"},
        {"method": "DELETE", "path": "/api/items/:id"}
    ]
    files = {
        "/server.js": server_code,
        "/services/api.js": "export const getItems = () => fetch('/api/items');"
    }
    errors = validate_route_contract(files, api_spec)
    assert errors == []


def test_route_contract_missing_api_spec_route():
    server_code = (
        "const express = require('express');\n"
        "const app = express();\n"
        "app.get('/api/items', (req, res) => res.json([]));\n"
        "app.listen(5000);\n"
    )
    api_spec = [
        {"method": "GET", "path": "/api/items"},
        {"method": "DELETE", "path": "/api/items/:id"}
    ]
    files = {"/server.js": server_code}
    errors = validate_route_contract(files, api_spec)
    assert len(errors) == 1
    err = errors[0]
    assert err["rule"] == "route-contract"
    assert "DELETE /api/items/:id" in err["message"]


def test_route_contract_param_normalization():
    # Server uses :todoId, spec uses :id
    server_code = (
        "const express = require('express');\n"
        "const app = express();\n"
        "app.put('/api/todos/:todoId', (req, res) => res.json({}));\n"
        "app.listen(5000);\n"
    )
    api_spec = [{"method": "PUT", "path": "/api/todos/:id"}]
    files = {"/server.js": server_code}
    errors = validate_route_contract(files, api_spec)
    assert errors == []


def test_route_contract_unmapped_client_url():
    server_code = (
        "const express = require('express');\n"
        "const app = express();\n"
        "app.get('/api/items', (req, res) => res.json([]));\n"
        "app.listen(5000);\n"
    )
    api_client_code = (
        "export const getItems = () => fetch('/api/items');\n"
        "export const getSecret = () => fetch('http://localhost:5000/api/unmapped-endpoint');\n"
    )
    files = {
        "/server.js": server_code,
        "/services/api.js": api_client_code
    }
    errors = validate_route_contract(files, [])
    assert len(errors) == 1
    err = errors[0]
    assert err["file"] == "/services/api.js"
    assert err["line"] == 2
    assert err["rule"] == "route-contract"
    assert "/api/unmapped-endpoint" in err["message"]


# ==============================================================================
# 4. IMPORT ALLOWLIST TESTS
# ==============================================================================

def test_import_allowlist_valid_frontend():
    files = {
        "/App.js": (
            "import React, { useState, useEffect } from 'react';\n"
            "import { createRoot } from 'react-dom/client';\n"
            "import { Plus, Trash2, Search, Check } from 'lucide-react';\n"
            "import './styles.css';\n"
            "import api from './services/api';\n"
        )
    }
    errors = validate_import_allowlist(files)
    assert errors == []


def test_import_allowlist_unapproved_frontend_package():
    files = {
        "/App.js": (
            "import React from 'react';\n"
            "import axios from 'axios';\n"
            "import _ from 'lodash';\n"
        )
    }
    errors = validate_import_allowlist(files)
    assert len(errors) == 2
    pkgs = [e["message"] for e in errors]
    assert any("axios" in p for p in pkgs)
    assert any("lodash" in p for p in pkgs)
    assert all(e["rule"] == "import-allowlist" for e in errors)


def test_import_allowlist_invalid_lucide_icon():
    files = {
        "/App.js": (
            "import React from 'react';\n"
            "import { Plus, TotallyFakeIconThatDoesNotExistXYZ } from 'lucide-react';\n"
        )
    }
    errors = validate_import_allowlist(files)
    assert len(errors) == 1
    err = errors[0]
    assert err["rule"] == "import-allowlist"
    assert "TotallyFakeIconThatDoesNotExistXYZ" in err["message"]


def test_import_allowlist_backend_allowed_and_unapproved():
    files = {
        "/server.js": (
            "const express = require('express');\n"
            "const cors = require('cors');\n"
            "const path = require('path');\n"
            "const mongoose = require('mongoose');\n"
        )
    }
    errors = validate_import_allowlist(files)
    assert len(errors) == 1
    err = errors[0]
    assert err["rule"] == "import-allowlist"
    assert "mongoose" in err["message"]


# ==============================================================================
# 5. PACKAGE.JSON VALIDATION TESTS
# ==============================================================================

def test_package_json_valid():
    files = {
        "/package.json": '{\n  "name": "client",\n  "dependencies": {\n    "lucide-react": "^1.0.0"\n  }\n}'
    }
    errors = validate_package_json(files)
    assert errors == []


def test_package_json_single_quotes_fails_strict():
    """Verify strict parsing without blind quote replacement."""
    files = {
        "/package.json": "{ 'name': 'client', 'dependencies': { 'lucide-react': 'latest' } }"
    }
    errors = validate_package_json(files)
    assert len(errors) == 1
    err = errors[0]
    assert err["file"] == "/package.json"
    assert err["rule"] == "package-json"
    assert "Invalid JSON" in err["message"]


def test_package_json_malformed_syntax():
    files = {
        "/server/package.json": '{\n  "name": "server",\n  "dependencies": {\n}'
    }
    errors = validate_package_json(files)
    assert len(errors) == 1
    assert errors[0]["rule"] == "package-json"


# ==============================================================================
# 6. REVIEWER NODE INTEGRATION & STRUCTURED ERRORS
# ==============================================================================

def test_reviewer_node_returns_structured_errors_list():
    state = {
        "files": {
            "/server.js": "const app = ;\napp.listen(5000);",
            "/App.js": "import React from 'react';\nimport axios from 'axios';\nexport default function App() { return <div>Test</div>; }",
            "/package.json": "{ 'invalid': 'json' }"
        },
        "api_spec": [{"method": "GET", "path": "/api/items"}],
        "attempt": 1
    }
    result = reviewer_node(state)
    errors = result["errors"]
    assert isinstance(errors, list)
    assert len(errors) >= 3

    # Verify each structured error adheres to the schema: {file, line, rule, message}
    for err in errors:
        assert "file" in err
        assert "line" in err
        assert isinstance(err["line"], int)
        assert "rule" in err
        assert err["rule"] in {"syntax", "route-contract", "import-allowlist", "package-json"}
        assert "message" in err


# ==============================================================================
# 7. DELIMITED BLOCK PARSER & FILE ASSEMBLY TESTS
# ==============================================================================

def test_delimited_parser_handles_nested_quotes_and_templates():
    raw_output = """=== FILE: /server.js ===
const express = require('express');
const app = express();
const msg = "Don't break on 'nested' \\"quotes\\" or `templates`";
app.get('/api/test', (req, res) => res.json({ msg }));
app.listen(5000);
=== END FILE ===

=== FILE: /services/api.js ===
export const testApi = async () => {
  const url = `http://localhost:5000/api/test`;
  return fetch(url).then(r => r.json());
};
=== END FILE ==="""
    parsed = parse_delimited_files(raw_output)
    assert "/server.js" in parsed
    assert "/services/api.js" in parsed
    assert "nested" in parsed["/server.js"]
    assert "testApi" in parsed["/services/api.js"]


def test_delimited_parser_strips_markdown_fences():
    raw_output = """=== FILE: /App.js ===
```javascript
import React from 'react';
export default function App() {
  return <h1>No Fences</h1>;
}
```
=== END FILE ==="""
    parsed = parse_delimited_files(raw_output)
    assert "/App.js" in parsed
    assert not parsed["/App.js"].startswith("```")
    assert not parsed["/App.js"].endswith("```")
    assert "No Fences" in parsed["/App.js"]


def test_re_request_single_file_mock():
    class MockLLM:
        def invoke(self, messages):
            class Resp:
                content = "=== FILE: /server/package.json ===\n{\n  \"name\": \"server\"\n}\n=== END FILE ==="
            return Resp()
    recovered = re_request_single_file("/server/package.json", "Backend", "Test plan", "[]", MockLLM())
    assert recovered is not None
    assert '"name": "server"' in recovered


# ==============================================================================
# 8. EXPRESS ROUTERS, CHAINING, MULTI-LINE IMPORTS & FALLBACK TESTS
# ==============================================================================

def test_route_contract_express_router_mounting():
    """Verify Express router definitions with app.use('/prefix', router) prefix resolution."""
    files = {
        "/server.js": """
const express = require('express');
const app = express();
const itemRouter = express.Router();

itemRouter.get('/items', (req, res) => res.json([]));
itemRouter.post('/items', (req, res) => res.json({ success: true }));
itemRouter.delete('/items/:id', (req, res) => res.json({ deleted: true }));

app.use('/api/v1', itemRouter);
app.listen(5000);
"""
    }
    api_spec = [
        {"method": "GET", "path": "/api/v1/items"},
        {"method": "POST", "path": "/api/v1/items"},
        {"method": "DELETE", "path": "/api/v1/items/:id"}
    ]
    errors = validate_route_contract(files, api_spec)
    assert errors == []


def test_route_contract_app_route_chaining():
    """Verify chained method declarations via app.route('/path').get().post().delete()."""
    files = {
        "/server.js": """
const express = require('express');
const app = express();

app.route('/api/todos/:id')
   .get((req, res) => res.json({ id: req.params.id }))
   .put((req, res) => res.json({ updated: true }))
   .delete((req, res) => res.json({ deleted: true }));

app.listen(5000);
"""
    }
    api_spec = [
        {"method": "GET", "path": "/api/todos/:id"},
        {"method": "PUT", "path": "/api/todos/:id"},
        {"method": "DELETE", "path": "/api/todos/:id"}
    ]
    errors = validate_route_contract(files, api_spec)
    assert errors == []


def test_route_contract_client_base_url_and_trailing_param():
    """Verify ${API_BASE}/api URLs and trailing ${id} as optional parameter."""
    files = {
        "/server.js": """
const express = require('express');
const app = express();
app.get('/api/users', (req, res) => res.json([]));
app.get('/api/users/:id', (req, res) => res.json({}));
app.post('/api/users', (req, res) => res.json({}));
app.listen(5000);
""",
        "/services/api.js": """
const API_URL = 'http://localhost:5000';
export const getUsers = () => fetch(`${API_URL}/api/users`).then(r => r.json());
export const getUserById = (id) => fetch(`${API_URL}/api/users/${id}`).then(r => r.json());
"""
    }
    api_spec = [
        {"method": "GET", "path": "/api/users"},
        {"method": "GET", "path": "/api/users/:id"},
        {"method": "POST", "path": "/api/users"}
    ]
    errors = validate_route_contract(files, api_spec)
    assert errors == []


def test_route_contract_client_unmapped_template_url():
    """Verify client URL template calling an unmapped backend endpoint reports an error."""
    files = {
        "/server.js": """
const express = require('express');
const app = express();
app.get('/api/users', (req, res) => res.json([]));
app.listen(5000);
""",
        "/services/api.js": """
const BASE = 'http://localhost:5000';
export const getComments = (postId) => fetch(`${BASE}/api/posts/${postId}/comments`);
"""
    }
    api_spec = [{"method": "GET", "path": "/api/users"}]
    errors = validate_route_contract(files, api_spec)
    assert len(errors) == 1
    assert errors[0]["rule"] == "route-contract"
    assert "/api/posts/:param/comments" in errors[0]["message"] or "/api/posts" in errors[0]["message"]


def test_import_allowlist_multiline_lucide_imports():
    """Verify multi-line lucide-react import parsing and invalid icon detection."""
    valid_files = {
        "/App.js": """
import React, { useState } from 'react';
import {
  CheckCircle,
  AlertTriangle,
  Trash2
} from 'lucide-react';

export default function App() { return <div>Test</div>; }
"""
    }
    errors = validate_import_allowlist(valid_files)
    assert errors == []

    invalid_files = {
        "/App.js": """
import React from 'react';
import {
  CheckCircle,
  NonExistentLucideIconXYZ123
} from 'lucide-react';
"""
    }
    errors = validate_import_allowlist(invalid_files)
    assert len(errors) == 1
    assert errors[0]["rule"] == "import-allowlist"
    assert "NonExistentLucideIconXYZ123" in errors[0]["message"]
    assert errors[0]["line"] == 5


def test_validator_unavailable_when_lucide_unresolved(monkeypatch):
    """When lucide-react cannot be resolved, return explicit validator-unavailable warning."""
    import validators
    monkeypatch.setattr(validators, "get_installed_lucide_exports", lambda: None)

    files = {
        "/App.js": "import { CheckCircle } from 'lucide-react';"
    }
    errors = validate_import_allowlist(files)
    assert len(errors) == 1
    assert errors[0]["rule"] == "validator-unavailable"
    assert "lucide-react" in errors[0]["message"]


def test_validator_unavailable_when_esbuild_unresolved(monkeypatch):
    """When esbuild is unavailable, validate_syntax returns validator-unavailable warning."""
    import json
    import subprocess

    class FakeCompletedProcess:
        returncode = 0
        stdout = json.dumps({
            "valid": False,
            "unavailable": True,
            "errors": [],
            "warning": "esbuild unavailable in environment"
        })
        stderr = ""

    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: FakeCompletedProcess())

    files = {
        "/App.js": "export default function App() { return <div>Test</div>; }"
    }
    errors = validate_syntax(files)
    assert len(errors) == 1
    assert errors[0]["rule"] == "validator-unavailable"
    assert "esbuild" in errors[0]["message"]


def test_route_contract_allows_dynamic_query_string_suffix():
    """Client URLs like `/api/patients${query}` or `/api/books${params}` must match base `/api/patients` / `/api/books`."""
    files = {
        "/server.js": (
            "const express = require('express');\n"
            "const app = express();\n"
            "app.get('/api/patients', (req, res) => res.json([]));\n"
            "app.get('/api/books/:id', (req, res) => res.json({}));\n"
        ),
        "/services/api.js": (
            "const API = 'http://localhost:5000';\n"
            "export const getPatients = (query = '') => fetch(`${API}/api/patients${query}`);\n"
            "export const getBook = (id) => fetch(`${API}/api/books/${id}`);\n"
        ),
    }
    errors = validate_route_contract(files, [{"method": "GET", "path": "/api/patients"}])
    assert errors == []
