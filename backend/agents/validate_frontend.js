/**
 * Validates generated frontend JS/JSX/TS/TSX files using @babel/parser from
 * frontend/node_modules:
 * 1. Full JS/JSX/TS syntax check on every frontend file
 * 2. Relative import resolution & default/named export compatibility check
 * 3. lucide-react icon export verification & unknown icon detection
 * 4. Forbidden Node/backend module import check in browser code
 *
 * Reads JSON from stdin: { "files": { "/App.js": "...", ... } }
 * Writes JSON to stdout: { "errors": [...], "unknownLucideIcons": { "/App.js": ["FooIcon"] } }
 */
const fs = require("fs");
const path = require("path");

function loadBabelParser() {
  const candidates = [
    path.resolve(__dirname, "../../frontend/node_modules/@babel/parser"),
    path.resolve(process.cwd(), "frontend/node_modules/@babel/parser"),
    path.resolve(process.cwd(), "../frontend/node_modules/@babel/parser"),
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) {
      return require(p);
    }
  }
  return null;
}

function loadLucideExports() {
  const candidates = [
    path.resolve(__dirname, "../../frontend/node_modules/lucide-react/dist/esm/lucide-react.mjs"),
    path.resolve(process.cwd(), "frontend/node_modules/lucide-react/dist/esm/lucide-react.mjs"),
    path.resolve(process.cwd(), "../frontend/node_modules/lucide-react/dist/esm/lucide-react.mjs"),
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) {
      const src = fs.readFileSync(p, "utf8");
      const exportsSet = new Set();
      // Match `export { default as Foo }` or `export { A, B as C }`
      const exportBlockRegex = /export\s*\{([^}]+)\}/g;
      let blockMatch;
      while ((blockMatch = exportBlockRegex.exec(src)) !== null) {
        const items = blockMatch[1].split(",");
        for (const raw of items) {
          const cleaned = raw.trim();
          if (!cleaned) continue;
          const asMatch = cleaned.match(/\bas\s+([A-Za-z0-9_$]+)$/);
          if (asMatch) {
            exportsSet.add(asMatch[1]);
          } else {
            const plain = cleaned.replace(/^type\s+/, "").trim();
            if (/^[A-Za-z0-9_$]+$/.test(plain)) {
              exportsSet.add(plain);
            }
          }
        }
      }
      return exportsSet;
    }
  }
  return null;
}

function collectExportedIdentifiersFromDecl(node, namedSet) {
  if (!node) return;
  if (node.type === "FunctionDeclaration" || node.type === "ClassDeclaration") {
    if (node.id && node.id.name) namedSet.add(node.id.name);
  } else if (node.type === "VariableDeclaration") {
    for (const decl of node.declarations || []) {
      collectPatternNames(decl.id, namedSet);
    }
  }
}

function collectPatternNames(pattern, outSet) {
  if (!pattern) return;
  if (pattern.type === "Identifier") {
    outSet.add(pattern.name);
  } else if (pattern.type === "ObjectPattern") {
    for (const prop of pattern.properties || []) {
      if (prop.type === "RestElement") {
        collectPatternNames(prop.argument, outSet);
      } else {
        collectPatternNames(prop.value, outSet);
      }
    }
  } else if (pattern.type === "ArrayPattern") {
    for (const elem of pattern.elements || []) {
      collectPatternNames(elem, outSet);
    }
  } else if (pattern.type === "AssignmentPattern") {
    collectPatternNames(pattern.left, outSet);
  }
}

function resolveImportPath(sourcePath, spec, fileMapLower) {
  const baseDir = path.posix.dirname(sourcePath);
  let joined = path.posix.normalize(path.posix.join(baseDir, spec));
  if (!joined.startsWith("/")) joined = "/" + joined;
  const lower = joined.toLowerCase();
  const candidates = [
    lower,
    `${lower}.js`,
    `${lower}.jsx`,
    `${lower}.ts`,
    `${lower}.tsx`,
    `${lower}/index.js`,
    `${lower}/index.jsx`,
  ];
  for (const c of candidates) {
    if (fileMapLower.has(c)) {
      return fileMapLower.get(c);
    }
  }
  return null;
}

function main() {
  const inputRaw = fs.readFileSync(0, "utf8");
  const payload = JSON.parse(inputRaw || "{}");
  const files = payload.files || {};

  const parser = loadBabelParser();
  if (!parser) {
    console.log(JSON.stringify({ errors: [], unknownLucideIcons: {}, parserAvailable: false }));
    return;
  }

  const lucideExports = loadLucideExports();
  const errors = [];
  const unknownLucideIcons = {};

  const frontendEntries = Object.entries(files).filter(([rawPath]) => {
    const p = rawPath.startsWith("/") ? rawPath : "/" + rawPath;
    const lower = p.toLowerCase();
    if (lower.startsWith("/server") || lower.includes("server.js")) return false;
    return /\.(js|jsx|ts|tsx)$/i.test(lower);
  });

  const fileMapLower = new Map();
  for (const [rawPath] of Object.entries(files)) {
    const norm = rawPath.startsWith("/") ? rawPath : "/" + rawPath;
    fileMapLower.set(norm.toLowerCase(), norm);
  }

  const parsedByPath = new Map();
  const forbiddenNodePkgs = new Set([
    "express",
    "cors",
    "fs",
    "node:fs",
    "path",
    "node:path",
    "http",
    "https",
    "crypto",
    "child_process",
    "os",
    "net",
    "tls",
  ]);

  // Pass 1: Parse AST + collect exports
  for (const [rawPath, code] of frontendEntries) {
    const normPath = rawPath.startsWith("/") ? rawPath : "/" + rawPath;
    if (typeof code !== "string") continue;

    try {
      const ast = parser.parse(code, {
        sourceType: "module",
        plugins: ["jsx", "typescript"],
      });

      const hasDefaultExport = ast.program.body.some(
        (n) =>
          n.type === "ExportDefaultDeclaration" ||
          (n.type === "ExportNamedDeclaration" &&
            (n.specifiers || []).some(
              (s) => s.exported && (s.exported.name === "default" || s.exported.value === "default")
            ))
      );

      const namedExports = new Set();
      for (const stmt of ast.program.body) {
        if (stmt.type === "ExportNamedDeclaration") {
          collectExportedIdentifiersFromDecl(stmt.declaration, namedExports);
          for (const spec of stmt.specifiers || []) {
            if (spec.exported) {
              const name = spec.exported.name || spec.exported.value;
              if (name && name !== "default") namedExports.add(name);
            }
          }
        }
      }

      parsedByPath.set(normPath, { ast, hasDefaultExport, namedExports });
    } catch (err) {
      const loc = err && err.loc ? ` (line ${err.loc.line}, col ${err.loc.column})` : "";
      errors.push(`Frontend Syntax Error in \`${normPath}\`${loc}: ${err.message}`);
    }
  }

  // Pass 2: Validate imports/exports & lucide-react icons
  for (const [normPath, info] of parsedByPath.entries()) {
    for (const stmt of info.ast.program.body) {
      if (stmt.type !== "ImportDeclaration") continue;
      const spec = stmt.source && stmt.source.value;
      if (!spec) continue;

      if (forbiddenNodePkgs.has(spec)) {
        errors.push(
          `Frontend Import Error: \`${normPath}\` imports Node/server package \`${spec}\` which cannot run in Sandpack browser.`
        );
        continue;
      }

      if (spec === "lucide-react" && lucideExports) {
        for (const s of stmt.specifiers || []) {
          if (s.type === "ImportSpecifier" && s.imported) {
            const iconName = s.imported.name || s.imported.value;
            if (iconName && !lucideExports.has(iconName)) {
              if (!unknownLucideIcons[normPath]) unknownLucideIcons[normPath] = [];
              if (!unknownLucideIcons[normPath].includes(iconName)) {
                unknownLucideIcons[normPath].push(iconName);
              }
            }
          }
        }
        continue;
      }

      if (spec.startsWith(".")) {
        if (/\.(css|scss|sass|less|png|jpg|jpeg|svg|json)$/i.test(spec)) {
          continue;
        }
        const resolved = resolveImportPath(normPath, spec, fileMapLower);
        if (!resolved) {
          errors.push(`Frontend Import Error: \`${normPath}\` imports missing module \`${spec}\`.`);
          continue;
        }
        const targetInfo = parsedByPath.get(resolved);
        if (!targetInfo) continue;

        for (const s of stmt.specifiers || []) {
          if (s.type === "ImportDefaultSpecifier") {
            if (!targetInfo.hasDefaultExport) {
              errors.push(
                `Frontend Export Mismatch: \`${normPath}\` uses default import \`${s.local.name}\` from \`${spec}\`, but \`${resolved}\` has no \`export default\`.`
              );
            }
          } else if (s.type === "ImportSpecifier" && s.imported) {
            const importedName = s.imported.name || s.imported.value;
            if (importedName === "default") {
              if (!targetInfo.hasDefaultExport) {
                errors.push(
                  `Frontend Export Mismatch: \`${normPath}\` imports \`default\` from \`${spec}\`, but \`${resolved}\` has no \`export default\`.`
                );
              }
            } else if (!targetInfo.namedExports.has(importedName)) {
              errors.push(
                `Frontend Export Mismatch: \`${normPath}\` imports \`{ ${importedName} }\` from \`${spec}\`, which is NOT exported by \`${resolved}\` (exports: ${Array.from(targetInfo.namedExports).join(", ") || "default only"}).`
              );
            }
          }
        }
      }
    }
  }

  console.log(
    JSON.stringify({
      errors,
      unknownLucideIcons,
      parserAvailable: true,
    })
  );
}

main();
