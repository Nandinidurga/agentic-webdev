import { NextRequest, NextResponse } from "next/server";
import fs from "node:fs";
import path from "node:path";
import { compile } from "tailwindcss";

export const runtime = "nodejs";

let cachedCompiler: Awaited<ReturnType<typeof compile>> | null = null;

async function getCompiler() {
  if (cachedCompiler) return cachedCompiler;

  const twIndexPath = path.join(
    process.cwd(),
    "node_modules",
    "tailwindcss",
    "index.css"
  );

  cachedCompiler = await compile('@import "tailwindcss";', {
    loadStylesheet: async (id: string, base: string) => {
      const target =
        id === "tailwindcss" ? twIndexPath : path.resolve(base, id);
      return {
        path: target,
        content: fs.readFileSync(target, "utf8"),
        base: path.dirname(target),
      };
    },
  });

  return cachedCompiler;
}

function extractCandidateTokens(files: Record<string, string>): string[] {
  const tokenSet = new Set<string>();
  const tokenRegex = /[a-zA-Z0-9_@:\/.\[\]\-#%!\(\)]+/g;

  for (const [filePath, content] of Object.entries(files)) {
    const lower = filePath.toLowerCase();
    if (
      !lower.endsWith(".js") &&
      !lower.endsWith(".jsx") &&
      !lower.endsWith(".ts") &&
      !lower.endsWith(".tsx") &&
      !lower.endsWith(".html")
    ) {
      continue;
    }
    if (typeof content !== "string") continue;

    let match: RegExpExecArray | null;
    while ((match = tokenRegex.exec(content)) !== null) {
      const token = match[0];
      if (token.length >= 2 && token.length <= 80) {
        tokenSet.add(token);
      }
    }
  }

  // Always include base shell utilities
  [
    "bg-slate-950",
    "text-slate-100",
    "antialiased",
    "min-h-screen",
    "flex",
    "grid",
  ].forEach((cls) => tokenSet.add(cls));

  return Array.from(tokenSet);
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const files = (body?.files || {}) as Record<string, string>;
    const compiler = await getCompiler();
    const candidates = extractCandidateTokens(files);
    const css = compiler.build(candidates);

    return NextResponse.json({ css, candidateCount: candidates.length });
  } catch (error) {
    console.error("Tailwind compile error:", error);
    return NextResponse.json(
      { css: "", error: error instanceof Error ? error.message : "Compile failed" },
      { status: 500 }
    );
  }
}
