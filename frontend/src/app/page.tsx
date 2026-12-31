"use client";

import { useState, useRef, useSyncExternalStore } from "react";
import { 
  SandpackProvider, 
  SandpackLayout, 
  SandpackCodeEditor, 
  SandpackPreview,
  SandpackFileExplorer
} from "@codesandbox/sandpack-react";
import { 
  Server, 
  Terminal, 
  Play, 
  CheckCircle2, 
  Sparkles, 
  Download, 
  Copy, 
  Check, 
  ChevronRight, 
  Code2, 
  Cpu, 
  FileCode, 
  Send, 
  Zap, 
  RefreshCw, 
  Eye,
  Columns2,
  PanelRightClose,
  PanelRightOpen,
  Sun,
  Moon,
  Paperclip,
  X,
  FileText
} from "lucide-react";
import { buildZipBlob } from "../lib/zipExporter";
import DemoPreview, { DemoSpec, SdlcReport } from "../components/DemoPreview";

interface ApiEndpoint {
  method: string;
  path: string;
  description: string;
  sampleRequest?: any;
  sampleResponse?: any;
}

interface AttachedFile {
  id: string;
  name: string;
  size: number;
  mime_type: string;
  content: string;
  is_base64: boolean;
}

// Polyfill window.crypto.subtle.digest for non-localhost/HTTP contexts (e.g. LAN IP 100.126.227.102)
if (typeof window !== "undefined") {
  if (!window.crypto) {
    (window as any).crypto = {};
  }
  if (!window.crypto.subtle || typeof window.crypto.subtle.digest !== "function") {
    const sha256 = (bytes: BufferSource): ArrayBuffer => {
      const b = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes as ArrayBuffer);
      const K = [
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
        0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
        0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
        0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
        0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
        0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
        0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
        0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
      ];
      const H = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19];
      const bitLen = b.length * 8;
      const newLen = (((b.length + 8) >> 6) + 1) << 6;
      const p = new Uint8Array(newLen);
      p.set(b);
      p[b.length] = 0x80;
      const v = new DataView(p.buffer);
      v.setUint32(newLen - 4, bitLen >>> 0);
      v.setUint32(newLen - 8, Math.floor(bitLen / 0x100000000));
      const W = new Uint32Array(64);
      for (let i = 0; i < newLen; i += 64) {
        for (let t = 0; t < 16; t++) W[t] = v.getUint32(i + t * 4);
        for (let t = 16; t < 64; t++) {
          const s0 = ((W[t-15] >>> 7) | (W[t-15] << 25)) ^ ((W[t-15] >>> 18) | (W[t-15] << 14)) ^ (W[t-15] >>> 3);
          const s1 = ((W[t-2] >>> 17) | (W[t-2] << 15)) ^ ((W[t-2] >>> 19) | (W[t-2] << 13)) ^ (W[t-2] >>> 10);
          W[t] = (W[t-16] + s0 + W[t-7] + s1) | 0;
        }
        let a = H[0], b_ = H[1], c = H[2], d = H[3], e = H[4], f = H[5], g = H[6], h = H[7];
        for (let t = 0; t < 64; t++) {
          const S1 = ((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7));
          const ch = (e & f) ^ (~e & g);
          const temp1 = (h + S1 + ch + K[t] + W[t]) | 0;
          const S0 = ((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10));
          const maj = (a & b_) ^ (a & c) ^ (b_ & c);
          const temp2 = (S0 + maj) | 0;
          h = g; g = f; f = e; e = (d + temp1) | 0; d = c; c = b_; b_ = a; a = (temp1 + temp2) | 0;
        }
        H[0] = (H[0] + a) | 0; H[1] = (H[1] + b_) | 0; H[2] = (H[2] + c) | 0; H[3] = (H[3] + d) | 0;
        H[4] = (H[4] + e) | 0; H[5] = (H[5] + f) | 0; H[6] = (H[6] + g) | 0; H[7] = (H[7] + h) | 0;
      }
      const res = new ArrayBuffer(32);
      const out = new DataView(res);
      for (let j = 0; j < 8; j++) out.setUint32(j * 4, H[j]);
      return res;
    };

    const subtlePolyfill = {
      digest: async (_algo: any, data: BufferSource) => sha256(data)
    };

    try {
      Object.defineProperty(window.crypto, "subtle", { value: subtlePolyfill, configurable: true, writable: true });
    } catch {
      (window.crypto as any).subtle = subtlePolyfill;
    }
  }
}

const subscribeThemeStore = (onStoreChange: () => void) => {
  if (typeof window === "undefined") return () => {};
  const handler = () => onStoreChange();
  window.addEventListener("storage", handler);
  window.addEventListener("agentic-ide-theme-change", handler);
  return () => {
    window.removeEventListener("storage", handler);
    window.removeEventListener("agentic-ide-theme-change", handler);
  };
};

const getThemeSnapshot = (): "dark" | "light" => {
  try {
    const saved = window.localStorage.getItem("agentic_ide_theme");
    return saved === "light" ? "light" : "dark";
  } catch {
    return "dark";
  }
};

const getServerThemeSnapshot = (): "dark" | "light" => "dark";

export default function Home() {
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [statusStep, setStatusStep] = useState<string>("");
  const [messages, setMessages] = useState<{ role: string; text: string; attachments?: string[]; details?: any }[]>([]);
  const [files, setFiles] = useState<Record<string, string> | null>(null);
  const [rawFiles, setRawFiles] = useState<Record<string, string> | null>(null);
  const [attachments, setAttachments] = useState<AttachedFile[]>([]);
  const [isDraggingFiles, setIsDraggingFiles] = useState<boolean>(false);
  const uiTheme = useSyncExternalStore(
    subscribeThemeStore,
    getThemeSnapshot,
    getServerThemeSnapshot
  );
  const [demoPreview, setDemoPreview] = useState<{
    prompt: string;
    plan: string;
    api_spec: ApiEndpoint[];
    demo_spec: DemoSpec;
    demo_image: string;
    demo_images: Record<string, string>;
    sdlc_report?: SdlcReport | null;
    attachments?: AttachedFile[];
  } | null>(null);
  const promptInputRef = useRef<HTMLTextAreaElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const isLight = uiTheme === "light";

  const toggleUiTheme = () => {
    const next = uiTheme === "dark" ? "light" : "dark";
    try {
      window.localStorage.setItem("agentic_ide_theme", next);
      window.dispatchEvent(new Event("agentic-ide-theme-change"));
    } catch {
      // ignore storage errors
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const handleFilesSelected = async (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return;

    const readOne = (file: File): Promise<AttachedFile> =>
      new Promise((resolve) => {
        const isBinary =
          file.type.startsWith("image/") ||
          file.type === "application/pdf" ||
          file.name.toLowerCase().endsWith(".pdf");

        const reader = new FileReader();
        reader.onload = () => {
          resolve({
            id: `${file.name}-${file.size}-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
            name: file.name,
            size: file.size,
            mime_type: file.type || (isBinary ? "application/octet-stream" : "text/plain"),
            content: typeof reader.result === "string" ? reader.result : "",
            is_base64: isBinary,
          });
        };
        reader.onerror = () => {
          resolve({
            id: `${file.name}-${Date.now()}`,
            name: file.name,
            size: file.size,
            mime_type: "text/plain",
            content: `[Could not read file ${file.name}]`,
            is_base64: false,
          });
        };

        if (isBinary) {
          reader.readAsDataURL(file);
        } else {
          reader.readAsText(file);
        }
      });

    const newlyRead = await Promise.all(Array.from(fileList).slice(0, 10).map(readOne));
    setAttachments((prev) => [...prev, ...newlyRead].slice(0, 10));
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const removeAttachment = (id: string) => {
    setAttachments((prev) => prev.filter((item) => item.id !== id));
  };
  const [refineMode, setRefineMode] = useState<boolean>(true);
  const [previewLayout, setPreviewLayout] = useState<"preview" | "split" | "code">("preview");
  const [showChat, setShowChat] = useState<boolean>(true);
  const [sandpackKey, setSandpackKey] = useState<number>(0);
  const [apiSpec, setApiSpec] = useState<ApiEndpoint[]>([]);
  const [plan, setPlan] = useState<string>("");
  const [activeTab, setActiveTab] = useState<"preview" | "backend" | "plan">("preview");
  const [selectedEndpoint, setSelectedEndpoint] = useState<ApiEndpoint | null>(null);
  const [testResult, setTestResult] = useState<{ status: number; duration: number; data: any; source: string } | null>(null);
  const [testingApi, setTestingApi] = useState(false);
  const [copiedServerCode, setCopiedServerCode] = useState(false);
  const [template, setTemplate] = useState<"react" | "vanilla">("react");
  const [dependencies, setDependencies] = useState<Record<string, string>>({
    "lucide-react": "latest"
  });

  const presetPrompts = [
    "Online Bookstore & Reading Club with book grid, shopping cart drawer, checkout, and member reviews",
    "Kanban Project Board with drag/move status columns, sprint backlog cards, and priority filters",
    "Team Chat & Community Channels app with channel switcher, live message composer, and thread reactions",
    "Interactive Coding Quiz & Flashcard Studio with timed quiz runner, live scorecards, and leaderboard",
    "Personal Finance & Expense Splitter with group budgets, split bills calculator, and monthly spending charts",
    "Hospital Clinic Portal with patient records, doctor schedules, appointment booking, and revenue analytics"
  ];

  const callBackendEndpoints = async (path: string, payload: Record<string, unknown>) => {
    const host = typeof window !== "undefined" ? window.location.hostname : "localhost";
    const candidateUrls = Array.from(new Set([
      `http://${host}:8000${path}`,
      `http://localhost:8000${path}`,
      `http://127.0.0.1:8000${path}`,
    ]));

    let lastError: any = null;
    for (const url of candidateUrls) {
      try {
        const res = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const resData = await res.json().catch(() => null);
        if (res.ok && resData && resData.status !== "error") {
          return resData;
        }
        const rawDetail = resData?.detail;
        const detailMsg = typeof rawDetail === "string" ? rawDetail : rawDetail?.message;
        const errMsg = detailMsg || resData?.message || `Server returned ${res.status}: ${res.statusText}`;
        lastError = new Error(errMsg);
        if (resData && (resData.detail || resData.message)) {
          break;
        }
      } catch (err: any) {
        lastError = err;
      }
    }
    throw lastError || new Error("Failed to connect to backend on port 8000. Please ensure the Python server is running: uvicorn main:app --reload --port 8000");
  };

  const runFullGeneration = async (payload: {
    prompt: string;
    ui_theme?: "dark" | "light";
    attachments?: AttachedFile[];
    existing_files?: Record<string, string>;
    approved_plan?: string;
    approved_api_spec?: ApiEndpoint[];
    approved_demo_spec?: DemoSpec;
    approved_sdlc_report?: SdlcReport | null;
    sdlc_approved?: boolean;
  }) => {
    setLoading(true);
    setStatusStep("Retrieving React & Express RAG architecture patterns...");

    const stepTimer1 = setTimeout(() => setStatusStep("Generating Express APIs & modular React + Tailwind components..."), 3500);
    const stepTimer2 = setTimeout(() => setStatusStep("Running Node syntax check & self-healing verification..."), 12000);

    try {
      const data = await callBackendEndpoints("/generate", {
        ...payload,
        ui_theme: payload.ui_theme || uiTheme,
        attachments: payload.attachments?.map(({ name, mime_type, content, is_base64 }) => ({
          name,
          mime_type,
          content,
          is_base64,
        })),
      });

      clearTimeout(stepTimer1);
      clearTimeout(stepTimer2);

      const backendCount = Object.keys(data.backend_files || {}).length;
      const frontendCount = Object.keys(data.frontend_files || {}).length;

      setMessages(prev => [...prev, {
        role: 'agent',
        text: `Full-Stack generation complete!\n• Created ${backendCount} Backend files (Node.js/Express)\n• Created ${frontendCount} Frontend files (Modular React + Tailwind)\n• Configured ${data.api_spec?.length || 0} REST API Endpoints`,
        details: {
          backendFiles: Object.keys(data.backend_files || {}),
          frontendFiles: Object.keys(data.frontend_files || {}),
          endpoints: data.api_spec || []
        }
      }]);

      setDemoPreview(null);
      setPlan(data.plan || "");
      setApiSpec(data.api_spec || []);
      setRawFiles(data.files || {});

      if (data.api_spec && data.api_spec.length > 0) {
        setSelectedEndpoint(data.api_spec[0]);
      }

      if (data.files && Object.keys(data.files).length > 0) {
        const fileKeys = Object.keys(data.files).map(k => k.toLowerCase());
        const isVanilla = fileKeys.some(k => k.includes('index.html')) && !fileKeys.some(k => k.includes('app.js') || k.includes('app.jsx') || k.includes('react'));
        
        setTemplate(isVanilla ? "vanilla" : "react");

        const formattedFiles: Record<string, string> = {};
        let parsedDependencies: Record<string, string> = {
            "lucide-react": "latest"
        };

        const parsePackageJson = (content: any): Record<string, string> => {
            if (!content) return {};
            if (typeof content === 'object' && content !== null) {
                return (content.dependencies && typeof content.dependencies === 'object') ? content.dependencies : {};
            }
            if (typeof content !== 'string') return {};

            let clean = content.trim();
            clean = clean.replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/i, '').trim();
            clean = clean.replace(/\/\/.*$/gm, '').replace(/\/\*[\s\S]*?\*\//g, '');
            clean = clean.replace(/,\s*([}\]])/g, '$1');

            try {
                const parsed = JSON.parse(clean);
                return (parsed && typeof parsed.dependencies === 'object') ? parsed.dependencies : {};
            } catch {
                try {
                    const doubleQuoted = clean.replace(/'/g, '"');
                    const parsed = JSON.parse(doubleQuoted);
                    return (parsed && typeof parsed.dependencies === 'object') ? parsed.dependencies : {};
                } catch {
                    const deps: Record<string, string> = {};
                    const depMatch = clean.match(/["']dependencies["']\s*:\s*\{([^}]+)\}/i);
                    if (depMatch) {
                        const pairRegex = /["']([^"']+)["']\s*:\s*["']([^"']+)["']/g;
                        let m;
                        while ((m = pairRegex.exec(depMatch[1])) !== null) {
                            deps[m[1]] = m[2];
                        }
                    }
                    return deps;
                }
            }
        };

        for (const [key, value] of Object.entries(data.files)) {
            let safeKey = key.startsWith('/') ? key : `/${key}`;
            const lowerKey = safeKey.toLowerCase();
            
            // 1. Exclude backend server files from Sandpack client preview to prevent Node.js module conflicts
            if (lowerKey.startsWith('/server') || lowerKey.includes('server.js')) {
                continue;
            }

            // 2. Safely collect package dependencies without throwing SyntaxErrors
            if (lowerKey.endsWith('package.json')) {
                const deps = parsePackageJson(value);
                if (deps && Object.keys(deps).length > 0) {
                    const filteredDeps: Record<string, string> = {};
                    for (const [depName, depVer] of Object.entries(deps)) {
                        if (!['react', 'react-dom', 'react-scripts', 'tailwindcss'].includes(depName.toLowerCase())) {
                            filteredDeps[depName] = depVer;
                        }
                    }
                    parsedDependencies = { ...parsedDependencies, ...filteredDeps };
                }
                continue; // Do not include package.json in Sandpack directly to avoid template conflicts
            }

            if (isVanilla) {
                if (lowerKey.endsWith('index.html')) safeKey = '/index.html';
                if (lowerKey.endsWith('script.js') || lowerKey.endsWith('main.js') || lowerKey.endsWith('index.js')) safeKey = '/index.js';
                if (lowerKey.endsWith('style.css') || lowerKey.endsWith('styles.css')) safeKey = '/styles.css';
            } else {
                // Ensure ONLY root App entry maps to /App.js (never clobber /components/*App.js)
                if (['/app.js', '/app.jsx', '/app.tsx', '/src/app.js', '/src/app.jsx', '/src/app.tsx'].includes(lowerKey)) {
                    safeKey = '/App.js';
                }
                
                // Ensure root stylesheet maps to /styles.css
                if (['/styles.css', '/index.css', '/globals.css', '/src/styles.css', '/src/index.css', '/src/globals.css'].includes(lowerKey)) {
                    safeKey = '/styles.css';
                }
            }

            let fileContent = typeof value === 'string' ? value : String(value);

            // Auto-detect imports for external browser-safe packages (supports multi-line imports)
            if (safeKey.endsWith('.js') || safeKey.endsWith('.jsx') || safeKey.endsWith('.tsx') || safeKey.endsWith('.ts')) {
                const blockedNodePkgs = new Set(['react', 'react-dom', 'react-scripts', 'tailwindcss', 'express', 'cors', 'fs', 'path', 'http', 'https', 'crypto', 'os', 'stream', 'url', 'util']);
                const importRegex = /import\s+(?:[\s\S]*?\s+from\s+)?['"]([^'".\\][^'"]*)['"]/g;
                let match;
                while ((match = importRegex.exec(fileContent)) !== null) {
                    const pkgName = match[1].trim();
                    if (pkgName && !pkgName.startsWith('.') && !pkgName.startsWith('/') && !pkgName.startsWith('node:') && !pkgName.startsWith('react/')) {
                         let basePkg = pkgName;
                         if (pkgName.startsWith('@')) {
                             const parts = pkgName.split('/');
                             if (parts.length > 1) {
                                 basePkg = parts[0] + '/' + parts[1];
                             }
                         } else {
                             basePkg = pkgName.split('/')[0];
                         }
                         if (!blockedNodePkgs.has(basePkg.toLowerCase())) {
                             parsedDependencies[basePkg] = "latest";
                         }
                    }
                }

                // Defensive React code sanitization: immunity against runtime map/null/undefined crashes in Sandpack
                // 1. Uninitialized useState() or useState(undefined)
                fileContent = fileContent.replace(/useState\s*\(\s*\)/g, "useState([])");
                fileContent = fileContent.replace(/useState\s*\(\s*undefined\s*\)/g, "useState([])");

                // 2. Defensive array-only methods (excludes .slice and excludes `.` in lookbehind so `res?.data.map(` is never corrupted)
                const arrayMethodsRegex = /(?<![\)\w\?\]\.])\b([a-zA-Z_$][a-zA-Z0-9_$]*(?:\.[a-zA-Z_$][a-zA-Z0-9_$]*)*)\.(map|filter|reduce|forEach|some|every)\(/g;
                fileContent = fileContent.replace(arrayMethodsRegex, (m, varChain, method) => {
                    if (['Array', 'React', 'Promise', 'Object', 'JSON', 'Math', 'console'].includes(varChain.split('.')[0])) return m;
                    return `(${varChain} || []).${method}(`;
                });

                // 3. Defensive number formatting: amount.toFixed(2) -> (Number(amount) || 0).toFixed(2)
                const toFixedRegex = /(?<!Number\()(?<!\|\|\s*0\)\.)(?<![\.\)\]\w])\b([a-zA-Z_$][a-zA-Z0-9_$\.]*)\.toFixed\(/g;
                fileContent = fileContent.replace(toFixedRegex, (m, expr) => {
                    return `(Number(${expr}) || 0).toFixed(`;
                });
            }
            
            // Rewrite style imports in App.js & strip raw @tailwind / overflow:hidden in styles.css
            if (safeKey === '/App.js') {
                fileContent = fileContent.replace(/import\s+['"](?:\.\/)?(?:index\.css|globals\.css)['"]\s*;?/g, "import './styles.css';");
            }
            if (safeKey === '/styles.css') {
                fileContent = fileContent
                    .replace(/@tailwind\s+(?:base|components|utilities)\s*;/g, '')
                    .replace(/overflow\s*:\s*hidden\s*;/g, 'overflow-x: hidden;');
            }

            formattedFiles[safeKey] = fileContent;
        }

        // Compile real static Tailwind v4 CSS for all generated classes so Sandpack & CodeSandbox always render full styles
        let compiledTailwindCss = "";
        if (!isVanilla) {
            try {
                const twRes = await fetch("/api/compile-tailwind", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ files: formattedFiles }),
                });
                if (twRes.ok) {
                    const twData = await twRes.json();
                    if (twData?.css) {
                        compiledTailwindCss = twData.css;
                    }
                }
            } catch {
                // Fallback to CDN if compile route is unavailable
            }

            if (compiledTailwindCss) {
                formattedFiles['/styles.css'] = `${compiledTailwindCss}\n\n${formattedFiles['/styles.css'] || ''}`;
            }

            formattedFiles['/public/index.html'] = `<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Agentic App Preview</title>
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
    ${compiledTailwindCss ? "" : '<script src="https://cdn.tailwindcss.com"></script>'}
    <style>
      body { font-family: 'Inter', system-ui, -apple-system, sans-serif; margin: 0; }
    </style>
  </head>
  <body class="${isLight ? "bg-slate-50 text-slate-900" : "bg-slate-950 text-slate-100"} antialiased">
    <div id="root"></div>
  </body>
</html>`;
        }

        // Inject protective React ErrorBoundary entry (/index.js) so component runtime issues are recoverable
        if (!isVanilla && !formattedFiles['/index.js'] && formattedFiles['/App.js']) {
            formattedFiles['/index.js'] = `import React, { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";
import App from "./App";

class AppErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: "" };
  }
  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || "Unexpected component rendering error." };
  }
  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center p-6 ${isLight ? "bg-slate-50 text-slate-900" : "bg-slate-950 text-slate-100"}">
          <div className="max-w-md w-full rounded-2xl border p-6 shadow-lg ${isLight ? "bg-white border-slate-200" : "bg-slate-900 border-slate-800"}">
            <h2 className="text-base font-bold mb-2">Preview Recovery Mode</h2>
            <p className="text-xs opacity-80 mb-4">{this.state.message}</p>
            <button
              onClick={() => this.setState({ hasError: false, message: "" })}
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold"
            >
              Retry Render
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

const root = createRoot(document.getElementById("root"));
root.render(
  <StrictMode>
    <AppErrorBoundary>
      <App />
    </AppErrorBoundary>
  </StrictMode>
);
`;
        }

        // Guarantee fallback mock API client if /App.js imports api but /services/api.js is missing
        if (!formattedFiles['/services/api.js'] && formattedFiles['/App.js'] && formattedFiles['/App.js'].includes('services/api')) {
            formattedFiles['/services/api.js'] = `// Auto-generated fallback preview store
let store = [];
export const api = {
    getAll: async () => [...store],
    create: async (item) => { const n = { id: Date.now(), ...item }; store.push(n); return n; },
    update: async (id, item) => { store = store.map(x => x.id == id ? { ...x, ...item } : x); return item; },
    delete: async (id) => { store = store.filter(x => x.id != id); return { success: true }; },
    health: async () => ({ status: 'ok', mode: 'sandpack-preview' })
};
export default api;
`;
        }
        
        setDependencies(parsedDependencies);
        setFiles(formattedFiles);
        if (compiledTailwindCss) {
            setRawFiles(prev => prev ? { ...prev, '/styles.css': formattedFiles['/styles.css'] } : prev);
        }
        setSandpackKey(prev => prev + 1);
      } else {
        setMessages(prev => [...prev, {
          role: 'agent',
          text: `Generation returned no renderable files.${data?.errors ? `\n\nValidation errors:\n${data.errors}` : ""}`
        }]);
      }
    } catch (error: any) {
      clearTimeout(stepTimer1);
      clearTimeout(stepTimer2);
      console.error(error);
      const errMsg = error?.message || "Error connecting to AI Orchestrator backend.";
      setMessages(prev => [...prev, { 
        role: 'agent', 
        text: `Generation Failed: ${errMsg}\n\nPlease ensure the Python FastAPI backend is running: \`uvicorn main:app --reload --port 8000\`` 
      }]);
    } finally {
      setLoading(false);
      setStatusStep("");
    }
  };

  const handleGenerate = async (customPrompt?: string) => {
    if (loading) return;
    const rawTyped = (customPrompt || prompt).trim();
    const currentAttachments = !customPrompt ? attachments : [];
    const promptToUse =
      rawTyped ||
      (currentAttachments.length > 0
        ? `Build a complete full-stack web application based on the attached file(s): ${currentAttachments.map((a) => a.name).join(", ")}`
        : "");
    if (!promptToUse) {
      promptInputRef.current?.focus();
      return;
    }

    if (!customPrompt) {
      setPrompt("");
      setAttachments([]);
    }

    setMessages(prev => [...prev, {
      role: 'user',
      text: promptToUse,
      attachments: currentAttachments.map((a) => a.name),
    }]);

    const shouldRefineExisting = Boolean(!customPrompt && refineMode && rawFiles && Object.keys(rawFiles).length > 0);
    if (shouldRefineExisting && rawFiles) {
      await runFullGeneration({
        prompt: promptToUse,
        ui_theme: uiTheme,
        attachments: currentAttachments,
        existing_files: rawFiles,
      });
      return;
    }

    // Step 1: Generate Demo Picture & Blueprint first (NO code files generated yet)
    const effectivePrompt = demoPreview && !customPrompt
      ? `Original request: ${demoPreview.prompt}\n\nRequested demo changes: ${promptToUse}`
      : promptToUse;
    const combinedAttachments =
      demoPreview && !customPrompt && demoPreview.attachments?.length
        ? [...demoPreview.attachments, ...currentAttachments]
        : currentAttachments;

    setLoading(true);
    setStatusStep("Generating demo UI picture & API blueprint...");
    try {
      const previewData = await callBackendEndpoints("/preview", {
        prompt: effectivePrompt,
        ui_theme: uiTheme,
        attachments: combinedAttachments.map(({ name, mime_type, content, is_base64 }) => ({
          name,
          mime_type,
          content,
          is_base64,
        })),
      });

      setFiles(null);
      setDemoPreview({
        prompt: effectivePrompt,
        plan: previewData.plan || "",
        api_spec: previewData.api_spec || [],
        demo_spec: previewData.demo_spec || {
          appName: "Application Demo",
          tagline: effectivePrompt,
          kpis: [],
          views: [],
          sampleRows: [],
        },
        demo_image: previewData.demo_image || "",
        demo_images: previewData.demo_images || {},
        sdlc_report: previewData.sdlc_report || null,
        attachments: combinedAttachments,
      });
      setPlan(previewData.plan || "");
      setApiSpec(previewData.api_spec || []);

      const viewCount = previewData.demo_spec?.views?.length || 0;
      const epCount = previewData.api_spec?.length || 0;
      const sdlcScore = previewData.sdlc_report?.score ?? 100;
      setMessages(prev => [...prev, {
        role: 'agent',
        text: `Demo picture & SDLC specification ready for "${previewData.demo_spec?.appName || 'your app'}" (${viewCount} UI views, ${epCount} REST APIs, SDLC Gate: ${sdlcScore}%).\nNo files have been generated yet. Review the SDLC & SE checklist and demo picture, check the approval box, and click "Start Build".`,
      }]);
    } catch (error: any) {
      console.error(error);
      const errMsg = error?.message || "Failed to generate demo preview.";
      setMessages(prev => [...prev, {
        role: 'agent',
        text: `Demo Preview Failed: ${errMsg}\n\nPlease ensure the Python FastAPI backend is running: \`uvicorn main:app --reload --port 8000\``,
      }]);
    } finally {
      setLoading(false);
      setStatusStep("");
    }
  };

  const handleAcceptDemo = async () => {
    if (!demoPreview || loading) return;
    setMessages(prev => [...prev, {
      role: 'user',
      text: `SDLC & SE Rules Approved (${demoPreview.sdlc_report?.score ?? 100}%) — Start Build for "${demoPreview.demo_spec.appName}".`,
    }]);
    await runFullGeneration({
      prompt: demoPreview.prompt,
      ui_theme: uiTheme,
      attachments: demoPreview.attachments,
      approved_plan: demoPreview.plan,
      approved_api_spec: demoPreview.api_spec,
      approved_demo_spec: demoPreview.demo_spec,
      approved_sdlc_report: demoPreview.sdlc_report || null,
      sdlc_approved: true,
    });
  };

  const handleCancelDemo = () => {
    setDemoPreview(null);
    setMessages(prev => [...prev, {
      role: 'agent',
      text: "Demo cancelled. Enter a new prompt or pick a preset whenever you're ready.",
    }]);
  };

  const handleTestEndpoint = async (endpoint: ApiEndpoint) => {
    setTestingApi(true);
    const startTime = performance.now();
    
    try {
      // First try live backend on port 5000
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 1200);

      const host = typeof window !== "undefined" ? window.location.hostname : "localhost";
      const targetUrl = `http://${host}:5000${endpoint.path}`;
      const res = await fetch(targetUrl, {
        method: endpoint.method,
        headers: { "Content-Type": "application/json" },
        body: (endpoint.method !== 'GET' && endpoint.sampleRequest) ? JSON.stringify(endpoint.sampleRequest) : undefined,
        signal: controller.signal
      });
      clearTimeout(timeoutId);

      const duration = Math.round(performance.now() - startTime);
      const data = await res.json();
      setTestResult({
        status: res.status,
        duration,
        data,
        source: "Live Server (http://localhost:5000)"
      });
    } catch (err) {
      // Graceful fallback: return mock data derived from API spec / server code
      const duration = Math.round(performance.now() - startTime) + 15;
      const fallbackData = endpoint.sampleResponse || {
        status: "success",
        message: `Endpoint ${endpoint.method} ${endpoint.path} simulated successfully`,
        data: endpoint.sampleRequest ? { id: 101, ...endpoint.sampleRequest, createdAt: new Date().toISOString() } : [{ id: 1, title: "Sample Item", status: "active" }]
      };
      
      setTestResult({
        status: 200,
        duration,
        data: fallbackData,
        source: "In-Memory Simulation (Local Server Offline)"
      });
    } finally {
      setTestingApi(false);
    }
  };

  const getServerCode = () => {
    if (!rawFiles) return "";
    for (const [path, code] of Object.entries(rawFiles)) {
      if (path.toLowerCase().endsWith("server.js")) {
        return code;
      }
    }
    return "// Express server.js will appear here once generated.";
  };

  const copyServerCode = () => {
    const code = getServerCode();
    navigator.clipboard.writeText(code);
    setCopiedServerCode(true);
    setTimeout(() => setCopiedServerCode(false), 2000);
  };

  const downloadFullstackProject = () => {
    if (!rawFiles) return;
    const zipEntries: Record<string, string> = {};

    for (const [rawPath, content] of Object.entries(rawFiles)) {
      const norm = rawPath.replace(/^\/+/, "");
      const lower = norm.toLowerCase();
      if (lower === "readme.md") {
        zipEntries["README.md"] = content;
      } else if (lower === "server.js") {
        zipEntries["server/server.js"] = content;
      } else if (lower.startsWith("server/")) {
        zipEntries[norm] = content;
      } else if (lower === "package.json") {
        zipEntries["client/package.json"] = content;
      } else {
        zipEntries[`client/src/${norm}`] = content;
      }
    }

    if (!zipEntries["client/package.json"]) {
      zipEntries["client/package.json"] = JSON.stringify(
        {
          name: "agentic-client",
          version: "1.0.0",
          private: true,
          dependencies: { react: "^19.0.0", "react-dom": "^19.0.0", "react-scripts": "5.0.1", "lucide-react": "latest" },
          scripts: { start: "react-scripts start", build: "react-scripts build" },
        },
        null,
        2
      );
    }

    zipEntries["api-spec.json"] = JSON.stringify(apiSpec, null, 2);

    const blob = buildZipBlob(zipEntries);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `agentic-fullstack-app-${Date.now()}.zip`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className={`flex h-screen font-sans overflow-hidden ${isLight ? "bg-slate-100 text-slate-900" : "bg-[#0d0f17] text-gray-200"}`}>
      
      {/* Main Workspace Area (Left + Center) */}
      <div className={`flex-1 flex flex-col min-w-0 ${isLight ? "bg-slate-50" : "bg-[#12141f]"}`}>
        
        {/* Top Header / Navigation */}
        <header className={`h-14 border-b px-4 flex items-center justify-between shrink-0 shadow-sm ${isLight ? "border-slate-200 bg-white" : "border-gray-800/80 bg-[#151824]"}`}>
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-blue-600 to-indigo-500 flex items-center justify-center text-white shadow-md shadow-blue-500/20">
              <Zap className="w-4 h-4" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className={`font-bold tracking-wide text-sm ${isLight ? "text-slate-900" : "text-white"}`}>AGENTIC IDE</span>
                <span className={`text-[10px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded border ${isLight ? "bg-blue-50 text-blue-700 border-blue-200" : "bg-blue-500/20 text-blue-400 border-blue-500/30"}`}>
                  Full-Stack
                </span>
              </div>
              <p className={`text-[11px] ${isLight ? "text-slate-500" : "text-gray-400"}`}>Autonomous React + Node.js Express Generator</p>
            </div>
          </div>

          {/* Center Tabs Switcher */}
          {files && (
            <div className={`flex items-center p-1 rounded-xl border ${isLight ? "bg-slate-100 border-slate-200" : "bg-[#0d0f17]/80 border-gray-800"}`}>
              <button
                onClick={() => setActiveTab("preview")}
                className={`flex items-center space-x-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all ${
                  activeTab === "preview" 
                    ? "bg-blue-600 text-white shadow-sm" 
                    : isLight
                    ? "text-slate-600 hover:text-slate-900 hover:bg-white/70"
                    : "text-gray-400 hover:text-white hover:bg-gray-800/50"
                }`}
              >
                <Eye className="w-3.5 h-3.5" />
                <span>Live App Preview</span>
              </button>

              <button
                onClick={() => setActiveTab("backend")}
                className={`flex items-center space-x-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all ${
                  activeTab === "backend" 
                    ? "bg-blue-600 text-white shadow-sm" 
                    : isLight
                    ? "text-slate-600 hover:text-slate-900 hover:bg-white/70"
                    : "text-gray-400 hover:text-white hover:bg-gray-800/50"
                }`}
              >
                <Server className="w-3.5 h-3.5" />
                <span>Backend & API Inspector</span>
                {apiSpec.length > 0 && (
                  <span className={`ml-1 px-1.5 py-0.2 rounded-full text-[10px] font-mono ${isLight ? "bg-indigo-100 text-indigo-700" : "bg-indigo-500/30 text-indigo-300"}`}>
                    {apiSpec.length}
                  </span>
                )}
              </button>

              <button
                onClick={() => setActiveTab("plan")}
                className={`flex items-center space-x-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all ${
                  activeTab === "plan" 
                    ? "bg-blue-600 text-white shadow-sm" 
                    : isLight
                    ? "text-slate-600 hover:text-slate-900 hover:bg-white/70"
                    : "text-gray-400 hover:text-white hover:bg-gray-800/50"
                }`}
              >
                <Code2 className="w-3.5 h-3.5" />
                <span>Architecture Plan</span>
              </button>
            </div>
          )}

          {/* Right Action Buttons */}
          <div className="flex items-center space-x-2">
            {files && (
              <button
                onClick={downloadFullstackProject}
                className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition shadow-sm ${isLight ? "bg-slate-100 hover:bg-slate-200 text-slate-800 border-slate-200" : "bg-gray-800 hover:bg-gray-700 text-gray-200 border-gray-700"}`}
                title="Download full-stack files as ZIP bundle"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Export ZIP</span>
              </button>
            )}
            <button
              onClick={toggleUiTheme}
              className={`flex items-center space-x-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition ${isLight ? "bg-slate-100 hover:bg-slate-200 text-amber-600 border-slate-200" : "bg-gray-800/70 hover:bg-gray-700 text-amber-300 border-gray-700/80"}`}
              title={isLight ? "Switch to Dark Mode" : "Switch to Light Mode"}
            >
              {isLight ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5" />}
              <span className="hidden sm:inline">{isLight ? "Dark" : "Light"}</span>
            </button>
            <button
              onClick={() => setShowChat(prev => !prev)}
              className={`flex items-center space-x-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition ${isLight ? "bg-slate-100 hover:bg-slate-200 text-slate-700 border-slate-200" : "bg-gray-800/70 hover:bg-gray-700 text-gray-300 border-gray-700/80"}`}
              title={showChat ? "Hide AI Copilot sidebar for full-width preview" : "Show AI Copilot sidebar"}
            >
              {showChat ? <PanelRightClose className="w-3.5 h-3.5" /> : <PanelRightOpen className="w-3.5 h-3.5" />}
            </button>
          </div>
        </header>

        {/* Dynamic Workspace Body */}
        <div className="flex-1 flex overflow-hidden relative">
          
          {/* STATE 1: Empty state (No code generated and no active demo preview) */}
          {!files && !demoPreview && (
            <div className={`flex-1 flex items-center justify-center relative overflow-y-auto p-8 ${isLight ? "bg-gradient-to-br from-slate-50 via-white to-blue-50/50" : "bg-gradient-to-br from-[#0c0e17] via-[#121420] to-[#151829]"}`}>
              <div className="max-w-2xl w-full text-center space-y-6 relative z-10 my-auto">
                <div className={`inline-flex p-3.5 rounded-2xl border mb-1 shadow-inner ${isLight ? "bg-blue-50 border-blue-200 text-blue-600" : "bg-blue-500/10 border-blue-500/20 text-blue-400"}`}>
                  <Cpu className="w-10 h-10 animate-pulse" />
                </div>
                
                <div className="space-y-2">
                  <h1 className={`text-3xl font-extrabold tracking-tight ${isLight ? "text-slate-900" : "text-white"}`}>
                    Full-Stack AI Application Developer
                  </h1>
                  <p className={`text-sm leading-relaxed max-w-lg mx-auto ${isLight ? "text-slate-600" : "text-gray-400"}`}>
                    Describe <span className={`font-semibold ${isLight ? "text-slate-900" : "text-white"}`}>any web application</span> — storefront, kanban board, chat community, interactive quiz/game, SaaS portal, or custom tool — to engineer a matching <span className={`font-semibold ${isLight ? "text-blue-600" : "text-blue-400"}`}>React Frontend</span> and <span className={`font-semibold ${isLight ? "text-indigo-600" : "text-indigo-400"}`}>Express REST Backend</span>.
                  </p>
                </div>

                {/* Open-Ended Center Prompt Box */}
                <div className={`p-2 rounded-2xl border shadow-lg text-left ${isLight ? "bg-white border-slate-200" : "bg-[#151828]/90 border-gray-800"}`}>
                  <div className="flex items-center gap-2">
                    <input
                      type="text"
                      value={prompt}
                      onChange={(e) => setPrompt(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && !e.shiftKey) {
                          e.preventDefault();
                          if (!loading && (prompt.trim() || attachments.length > 0)) handleGenerate();
                        }
                      }}
                      placeholder="Describe ANY full-stack app (e.g., Podcast player with playlists, Hotel booking, Budget splitter, Bug tracker...)"
                      className={`flex-1 bg-transparent px-3 py-2.5 text-sm outline-none ${isLight ? "text-slate-900 placeholder-slate-400" : "text-white placeholder-gray-500"}`}
                    />
                    <button
                      type="button"
                      onClick={() => handleGenerate()}
                      disabled={loading || (!prompt.trim() && attachments.length === 0)}
                      className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 disabled:opacity-40 disabled:cursor-not-allowed text-white text-xs font-semibold flex items-center space-x-1.5 shrink-0 transition"
                    >
                      <Send className="w-3.5 h-3.5" />
                      <span>Preview App</span>
                    </button>
                  </div>
                </div>

                {/* Diverse Inspiration Prompts */}
                <div className="pt-1 text-left">
                  <div className={`text-xs font-semibold uppercase tracking-wider mb-2.5 flex items-center space-x-1.5 ${isLight ? "text-slate-500" : "text-gray-500"}`}>
                    <Sparkles className={`w-3 h-3 ${isLight ? "text-blue-600" : "text-blue-400"}`} />
                    <span>Or try a quick inspiration across different app types:</span>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {presetPrompts.map((preset, idx) => (
                      <button
                        key={idx}
                        onClick={() => handleGenerate(preset)}
                        className={`text-left p-3 rounded-xl border text-xs transition-all duration-200 group flex items-start justify-between ${isLight ? "bg-white hover:bg-blue-50/50 border-slate-200 hover:border-blue-400 text-slate-700 hover:text-slate-900 shadow-sm" : "bg-gray-800/40 hover:bg-gray-800/80 border-gray-800 hover:border-blue-500/40 text-gray-300 hover:text-white"}`}
                      >
                        <span className="line-clamp-2">{preset}</span>
                        <ChevronRight className={`w-3.5 h-3.5 shrink-0 ml-1 mt-0.5 ${isLight ? "text-slate-400 group-hover:text-blue-600" : "text-gray-500 group-hover:text-blue-400"}`} />
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* STATE 1B: Demo Picture Approval View */}
          {!files && demoPreview && (
            <DemoPreview
              key={demoPreview.prompt}
              demoSpec={demoPreview.demo_spec}
              demoImage={demoPreview.demo_image}
              demoImages={demoPreview.demo_images}
              apiSpec={demoPreview.api_spec}
              sdlcReport={demoPreview.sdlc_report || null}
              uiTheme={uiTheme}
              loading={loading}
              onAccept={handleAcceptDemo}
              onCancel={handleCancelDemo}
              onRequestViewModification={(viewTitle) => {
                setShowChat(true);
                setPrompt(`Update the "${viewTitle}" UI screen: `);
                setTimeout(() => promptInputRef.current?.focus(), 50);
              }}
            />
          )}

          {/* STATE 2: Tab 1 - Live App Preview (Sandpack React) */}
          {files && activeTab === "preview" && (
            <div className="flex-1 flex flex-col h-full w-full min-h-0">
              {/* Preview Layout Toolbar */}
              <div className={`h-9 border-b px-3 flex items-center justify-between text-[11px] shrink-0 ${isLight ? "bg-slate-100 border-slate-200 text-slate-600" : "bg-[#181b28] border-gray-800 text-gray-400"}`}>
                <div className="flex items-center space-x-2">
                  <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
                  <span className={`font-medium ${isLight ? "text-slate-700" : "text-gray-300"}`}>Interactive React + Tailwind Sandbox</span>
                </div>

                <div className={`flex items-center p-0.5 rounded-lg border ${isLight ? "bg-white border-slate-200" : "bg-[#0e1017] border-gray-800"}`}>
                  <button
                    onClick={() => setPreviewLayout("preview")}
                    className={`flex items-center space-x-1 px-2.5 py-1 rounded-md text-[11px] font-medium transition ${
                      previewLayout === "preview" ? "bg-blue-600 text-white" : isLight ? "text-slate-600 hover:text-slate-900" : "text-gray-400 hover:text-white"
                    }`}
                  >
                    <Eye className="w-3 h-3" />
                    <span>Full Preview</span>
                  </button>
                  <button
                    onClick={() => setPreviewLayout("split")}
                    className={`flex items-center space-x-1 px-2.5 py-1 rounded-md text-[11px] font-medium transition ${
                      previewLayout === "split" ? "bg-blue-600 text-white" : isLight ? "text-slate-600 hover:text-slate-900" : "text-gray-400 hover:text-white"
                    }`}
                  >
                    <Columns2 className="w-3 h-3" />
                    <span>Split</span>
                  </button>
                  <button
                    onClick={() => setPreviewLayout("code")}
                    className={`flex items-center space-x-1 px-2.5 py-1 rounded-md text-[11px] font-medium transition ${
                      previewLayout === "code" ? "bg-blue-600 text-white" : isLight ? "text-slate-600 hover:text-slate-900" : "text-gray-400 hover:text-white"
                    }`}
                  >
                    <Code2 className="w-3 h-3" />
                    <span>Code</span>
                  </button>
                </div>
              </div>

              <div className="flex-1 min-h-0 w-full">
                <SandpackProvider
                  key={`${sandpackKey}-${uiTheme}`}
                  template={template}
                  theme={uiTheme}
                  files={files}
                  customSetup={{
                    dependencies
                  }}
                >
                  <SandpackLayout style={{ display: 'flex', height: '100%', width: '100%', borderRadius: 0, border: 'none' }}>
                    {previewLayout !== "preview" && (
                      <div style={{ display: 'flex', flex: previewLayout === "code" ? 1 : 0.85, minWidth: '320px', height: '100%', borderRight: previewLayout === "split" ? (isLight ? '1px solid #e2e8f0' : '1px solid #232738') : 'none' }}>
                        <SandpackFileExplorer style={{ width: '26%', minWidth: '150px', height: '100%' }} />
                        <SandpackCodeEditor style={{ flex: 1, height: '100%' }} showLineNumbers showTabs closableTabs />
                      </div>
                    )}
                    {previewLayout !== "code" && (
                      <div style={{ flex: 1.25, minWidth: '380px', height: '100%', display: 'flex', flexDirection: 'column' }}>
                        <SandpackPreview style={{ height: '100%', width: '100%' }} showNavigator showRefreshButton />
                      </div>
                    )}
                  </SandpackLayout>
                </SandpackProvider>
              </div>
            </div>
          )}

          {/* STATE 3: Tab 2 - Backend & API Inspector */}
          {files && activeTab === "backend" && (
            <div className={`flex-1 flex flex-col h-full overflow-hidden ${isLight ? "bg-slate-50" : "bg-[#0f111a]"}`}>
              {/* Backend Sub-Header Bar */}
              <div className={`h-12 border-b px-5 flex items-center justify-between shrink-0 ${isLight ? "border-slate-200 bg-white" : "border-gray-800/80 bg-[#161826]"}`}>
                <div className="flex items-center space-x-3">
                  <span className="flex h-2.5 w-2.5 relative">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
                  </span>
                  <div className="text-xs">
                    <span className={`font-semibold ${isLight ? "text-slate-900" : "text-white"}`}>Express.js Backend Server</span>
                    <span className={`ml-2 ${isLight ? "text-slate-500" : "text-gray-400"}`}>Port: 5000</span>
                  </div>
                </div>

                <div className="flex items-center space-x-3">
                  <div className={`flex items-center px-2.5 py-1 rounded-md border text-[11px] font-mono ${isLight ? "bg-slate-100 border-slate-200 text-slate-700" : "bg-[#0e1017] border-gray-800 text-gray-300"}`}>
                    <Terminal className="w-3 h-3 mr-1.5 text-blue-500" />
                    <span>node server.js</span>
                  </div>
                  <button
                    onClick={copyServerCode}
                    className={`flex items-center space-x-1 px-2.5 py-1 rounded-md text-xs border transition ${isLight ? "bg-slate-100 hover:bg-slate-200 text-slate-700 border-slate-200" : "bg-gray-800 hover:bg-gray-700 text-gray-200 border-gray-700"}`}
                  >
                    {copiedServerCode ? <Check className="w-3 h-3 text-emerald-500" /> : <Copy className="w-3 h-3" />}
                    <span>{copiedServerCode ? "Copied" : "Copy Server Code"}</span>
                  </button>
                </div>
              </div>

              {/* Split Inspector: Endpoints List & Test Console */}
              <div className="flex-1 flex overflow-hidden">
                
                {/* Left: Endpoints List */}
                <div className={`w-80 border-r flex flex-col shrink-0 ${isLight ? "border-slate-200 bg-white" : "border-gray-800/80 bg-[#131522]"}`}>
                  <div className={`p-3 border-b font-semibold text-xs uppercase tracking-wider flex items-center justify-between ${isLight ? "border-slate-200 text-slate-500" : "border-gray-800/60 text-gray-400"}`}>
                    <span>Configured Endpoints ({apiSpec.length})</span>
                  </div>

                  <div className="flex-1 overflow-y-auto p-2 space-y-1.5">
                    {apiSpec.length === 0 ? (
                      <div className={`p-4 text-xs text-center ${isLight ? "text-slate-500" : "text-gray-500"}`}>
                        No structured endpoints parsed. Check `/server.js` directly.
                      </div>
                    ) : (
                      apiSpec.map((ep, idx) => {
                        const isSelected = selectedEndpoint?.path === ep.path && selectedEndpoint?.method === ep.method;
                        const methodColors: Record<string, string> = {
                          GET: "bg-blue-500/20 text-blue-500 border-blue-500/30",
                          POST: "bg-emerald-500/20 text-emerald-500 border-emerald-500/30",
                          PUT: "bg-amber-500/20 text-amber-500 border-amber-500/30",
                          PATCH: "bg-amber-500/20 text-amber-500 border-amber-500/30",
                          DELETE: "bg-rose-500/20 text-rose-500 border-rose-500/30",
                        };

                        return (
                          <div
                            key={idx}
                            onClick={() => {
                              setSelectedEndpoint(ep);
                              setTestResult(null);
                            }}
                            className={`p-2.5 rounded-xl border cursor-pointer transition-all ${
                              isSelected
                                ? isLight
                                  ? "bg-blue-50 border-blue-300 text-slate-900 shadow-sm"
                                  : "bg-blue-600/10 border-blue-500/50 text-white shadow-sm"
                                : isLight
                                ? "bg-slate-50 hover:bg-slate-100 border-slate-200 text-slate-700"
                                : "bg-gray-800/30 hover:bg-gray-800/70 border-gray-800/60 text-gray-300"
                            }`}
                          >
                            <div className="flex items-center space-x-2 mb-1">
                              <span className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-bold border ${methodColors[ep.method] || "bg-gray-700 text-gray-300"}`}>
                                {ep.method}
                              </span>
                              <span className={`font-mono text-xs font-semibold truncate ${isLight ? "text-slate-900" : "text-gray-100"}`}>
                                {ep.path}
                              </span>
                            </div>
                            <p className={`text-[11px] line-clamp-1 ${isLight ? "text-slate-500" : "text-gray-400"}`}>
                              {ep.description}
                            </p>
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>

                {/* Right: Endpoint Test Console & Server Code Preview */}
                <div className={`flex-1 flex flex-col overflow-y-auto p-5 space-y-5 ${isLight ? "bg-slate-50" : "bg-[#0f111a]"}`}>
                  {selectedEndpoint ? (
                    <div className="space-y-4">
                      {/* Endpoint Header Card */}
                      <div className={`p-4 rounded-xl border shadow-sm ${isLight ? "bg-white border-slate-200" : "bg-[#171a29] border-gray-800 shadow-md"}`}>
                        <div className="flex items-center justify-between mb-3">
                          <div className="flex items-center space-x-3">
                            <span className="px-2.5 py-1 rounded-md text-xs font-mono font-bold bg-blue-500/20 text-blue-500 border border-blue-500/30">
                              {selectedEndpoint.method}
                            </span>
                            <span className={`font-mono text-sm font-semibold ${isLight ? "text-slate-900" : "text-white"}`}>
                              http://localhost:5000{selectedEndpoint.path}
                            </span>
                          </div>
                          
                          <button
                            onClick={() => handleTestEndpoint(selectedEndpoint)}
                            disabled={testingApi}
                            className="flex items-center space-x-1.5 px-4 py-2 rounded-lg bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-semibold shadow-md transition disabled:opacity-50"
                          >
                            <Play className="w-3.5 h-3.5 fill-current" />
                            <span>{testingApi ? "Sending..." : "Send Test Request"}</span>
                          </button>
                        </div>

                        <p className={`text-xs ${isLight ? "text-slate-600" : "text-gray-400"}`}>
                          {selectedEndpoint.description}
                        </p>
                      </div>

                      {/* Request Payload Card */}
                      {selectedEndpoint.sampleRequest && (
                        <div className={`rounded-xl border overflow-hidden ${isLight ? "border-slate-200 bg-white" : "border-gray-800 bg-[#141624]"}`}>
                          <div className={`px-3.5 py-2 border-b text-[11px] font-semibold uppercase tracking-wider ${isLight ? "bg-slate-100 border-slate-200 text-slate-600" : "bg-[#181b2d] border-gray-800 text-gray-400"}`}>
                            Sample Request Body (JSON)
                          </div>
                          <pre className={`p-3.5 text-xs font-mono overflow-x-auto ${isLight ? "text-emerald-700 bg-slate-50" : "text-emerald-300 bg-[#0f111c]"}`}>
                            {JSON.stringify(selectedEndpoint.sampleRequest, null, 2)}
                          </pre>
                        </div>
                      )}

                      {/* Live Test Results Card */}
                      {testResult && (
                        <div className={`rounded-xl border overflow-hidden shadow-lg ${isLight ? "border-slate-200 bg-white" : "border-gray-800 bg-[#141624]"}`}>
                          <div className={`px-3.5 py-2 border-b flex items-center justify-between text-xs ${isLight ? "bg-slate-100 border-slate-200" : "bg-[#181b2d] border-gray-800"}`}>
                            <div className="flex items-center space-x-3">
                              <span className={`font-semibold ${isLight ? "text-slate-900" : "text-white"}`}>Response Payload</span>
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/20 text-emerald-500 border border-emerald-500/30 font-mono">
                                {testResult.status} OK
                              </span>
                              <span className={`text-[11px] font-mono ${isLight ? "text-slate-500" : "text-gray-400"}`}>
                                {testResult.duration}ms
                              </span>
                            </div>
                            <span className={`text-[11px] font-mono ${isLight ? "text-indigo-600" : "text-indigo-400"}`}>
                              {testResult.source}
                            </span>
                          </div>
                          <pre className={`p-4 text-xs font-mono overflow-x-auto max-h-72 ${isLight ? "text-blue-700 bg-slate-50" : "text-blue-300 bg-[#0d0f17]"}`}>
                            {JSON.stringify(testResult.data, null, 2)}
                          </pre>
                        </div>
                      )}

                      {/* Full Server Code Viewer */}
                      <div className={`rounded-xl border overflow-hidden shadow-md ${isLight ? "border-slate-200 bg-white" : "border-gray-800 bg-[#141624]"}`}>
                        <div className={`px-3.5 py-2.5 border-b flex items-center justify-between text-xs ${isLight ? "bg-slate-100 border-slate-200" : "bg-[#181b2d] border-gray-800"}`}>
                          <div className={`flex items-center space-x-2 font-semibold ${isLight ? "text-slate-700" : "text-gray-300"}`}>
                            <FileCode className="w-4 h-4 text-blue-500" />
                            <span>/server.js (Node.js Express Source)</span>
                          </div>
                          <button
                            onClick={copyServerCode}
                            className={`text-[11px] flex items-center space-x-1 ${isLight ? "text-slate-600 hover:text-slate-900" : "text-gray-400 hover:text-white"}`}
                          >
                            <Copy className="w-3 h-3" />
                            <span>Copy Code</span>
                          </button>
                        </div>
                        <pre className={`p-4 text-xs font-mono overflow-x-auto max-h-96 leading-relaxed ${isLight ? "text-slate-800 bg-slate-50" : "text-gray-300 bg-[#0c0e17]"}`}>
                          {getServerCode()}
                        </pre>
                      </div>

                    </div>
                  ) : (
                    <div className={`text-center py-12 text-xs ${isLight ? "text-slate-500" : "text-gray-500"}`}>
                      Select an API endpoint from the left to inspect and test.
                    </div>
                  )}
                </div>

              </div>
            </div>
          )}

          {/* STATE 4: Tab 3 - Architecture & Contract View */}
          {files && activeTab === "plan" && (
            <div className={`flex-1 overflow-y-auto p-6 ${isLight ? "bg-slate-50" : "bg-[#0f111a]"}`}>
              <div className="max-w-3xl mx-auto space-y-6">
                <div className={`p-4 rounded-xl border flex items-center justify-between ${isLight ? "bg-blue-50 border-blue-200" : "bg-gradient-to-r from-blue-900/20 to-indigo-900/20 border-blue-500/20"}`}>
                  <div>
                    <h2 className={`text-base font-bold ${isLight ? "text-slate-900" : "text-white"}`}>Full-Stack Architecture Specification</h2>
                    <p className={`text-xs ${isLight ? "text-slate-600" : "text-gray-400"}`}>Generated by Orchestrator Agent with RAG technical context</p>
                  </div>
                  <div className={`flex items-center space-x-2 text-xs font-mono px-3 py-1.5 rounded-lg border ${isLight ? "text-blue-700 bg-white border-blue-200" : "text-blue-400 bg-blue-500/10 border-blue-500/30"}`}>
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>Contract Active</span>
                  </div>
                </div>

                <div className={`p-6 rounded-xl border max-w-none text-xs leading-relaxed ${isLight ? "bg-white border-slate-200 shadow-sm" : "bg-[#151824] border-gray-800"}`}>
                  <div className={`whitespace-pre-wrap font-sans ${isLight ? "text-slate-700" : "text-gray-300"}`}>
                    {plan || "No architectural plan details recorded."}
                  </div>
                </div>
              </div>
            </div>
          )}

        </div>
      </div>

      {/* Right Sidebar: AI Developer Chat & Prompts */}
      {showChat && (
      <div className={`w-96 flex flex-col border-l shadow-2xl shrink-0 z-20 ${isLight ? "border-slate-200 bg-white" : "border-gray-800/80 bg-[#141624]"}`}>
        
        {/* Sidebar Header */}
        <div className={`p-4 border-b flex items-center justify-between ${isLight ? "border-slate-200 bg-slate-50" : "border-gray-800 bg-[#161928]"}`}>
          <div className="flex items-center space-x-2">
            <Sparkles className={`w-4 h-4 ${isLight ? "text-blue-600" : "text-blue-400"}`} />
            <span className={`font-bold tracking-wider text-xs uppercase ${isLight ? "text-slate-900" : "text-white"}`}>AI FULL-STACK COPILOT</span>
          </div>
          <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
        </div>
        
        {/* Messages Stream */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 && (
            <div className={`text-center py-8 text-xs space-y-3 ${isLight ? "text-slate-500" : "text-gray-500"}`}>
              <div className={`w-10 h-10 rounded-full flex items-center justify-center mx-auto ${isLight ? "bg-slate-100 text-slate-500" : "bg-gray-800/50 text-gray-400"}`}>
                <Code2 className="w-5 h-5" />
              </div>
              <p>Describe your web app or attach multiple spec/code/image files below.</p>
            </div>
          )}

          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`p-3.5 rounded-xl shadow-sm text-xs ${
                msg.role === 'user'
                  ? isLight
                    ? 'bg-blue-50 text-slate-900 ml-4 border border-blue-200'
                    : 'bg-blue-600/20 text-blue-100 ml-4 border border-blue-800/40'
                  : isLight
                  ? 'bg-slate-100 mr-4 border border-slate-200 text-slate-800'
                  : 'bg-gray-800/60 mr-4 border border-gray-700/50 text-gray-200'
              }`}
            >
              <div className={`font-semibold mb-1.5 uppercase tracking-wider text-[10px] flex items-center space-x-1.5 ${isLight ? "text-slate-500" : "text-gray-400"}`}>
                <span>{msg.role === 'user' ? 'You' : 'Orchestrator'}</span>
              </div>
              <div className="whitespace-pre-wrap leading-relaxed">{msg.text}</div>

              {msg.attachments && msg.attachments.length > 0 && (
                <div className="mt-2.5 flex flex-wrap gap-1.5">
                  {msg.attachments.map((fname, fIdx) => (
                    <span
                      key={fIdx}
                      className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded-md text-[10px] font-mono border ${
                        isLight
                          ? "bg-white text-slate-700 border-slate-200"
                          : "bg-gray-900/70 text-gray-300 border-gray-700"
                      }`}
                    >
                      <FileText className="w-2.5 h-2.5 text-blue-500" />
                      <span className="truncate max-w-[140px]">{fname}</span>
                    </span>
                  ))}
                </div>
              )}
              
              {/* Extra badges for Agent messages */}
              {msg.details && (
                <div className={`mt-3 pt-2.5 border-t flex flex-wrap gap-1.5 ${isLight ? "border-slate-200" : "border-gray-700/40"}`}>
                  <span className="px-2 py-0.5 rounded bg-blue-500/10 text-blue-500 border border-blue-500/20 text-[10px] font-mono">
                    Express Server
                  </span>
                  <span className="px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-500 border border-indigo-500/20 text-[10px] font-mono">
                    React Frontend
                  </span>
                  <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-500 border border-emerald-500/20 text-[10px] font-mono">
                    Dual-Mode API
                  </span>
                </div>
              )}
            </div>
          ))}

          {/* Loading Indicator with Stage Progression */}
          {loading && (
             <div className={`p-3.5 mr-4 rounded-xl text-xs border shadow-md space-y-2 ${isLight ? "bg-slate-100 border-slate-200" : "bg-gray-800/70 border-gray-700/60"}`}>
                <div className="flex items-center space-x-2 text-blue-500">
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  <span className={`font-semibold ${isLight ? "text-slate-900" : "text-white"}`}>Engineering Full-Stack Solution...</span>
                </div>
                {statusStep && (
                  <p className={`text-[11px] pl-5 italic font-mono ${isLight ? "text-slate-500" : "text-gray-400"}`}>
                    {statusStep}
                  </p>
                )}
             </div>
          )}
        </div>

        {/* Prompt Input Box (Supports Multi-File Upload & Drag-and-Drop) */}
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setIsDraggingFiles(true);
          }}
          onDragLeave={() => setIsDraggingFiles(false)}
          onDrop={(e) => {
            e.preventDefault();
            setIsDraggingFiles(false);
            handleFilesSelected(e.dataTransfer.files);
          }}
          className={`p-4 border-t space-y-2.5 transition ${
            isDraggingFiles
              ? isLight
                ? "border-blue-400 bg-blue-50"
                : "border-blue-500 bg-blue-950/30"
              : isLight
              ? "border-slate-200 bg-slate-50"
              : "border-gray-800 bg-[#161826]"
          }`}
        >
          {files && (
            <div className={`flex items-center justify-between text-[11px] ${isLight ? "text-slate-600" : "text-gray-400"}`}>
              <label className="flex items-center space-x-2 cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={refineMode}
                  onChange={(e) => setRefineMode(e.target.checked)}
                  className="rounded border-gray-600 text-blue-500 focus:ring-0"
                />
                <span>Refine current app on follow-up</span>
              </label>
              <button
                type="button"
                onClick={() => {
                  setFiles(null);
                  setRawFiles(null);
                  setDemoPreview(null);
                  setApiSpec([]);
                  setPlan("");
                }}
                className={`underline ${isLight ? "text-slate-600 hover:text-slate-900" : "text-gray-400 hover:text-white"}`}
              >
                New App
              </button>
            </div>
          )}

          {/* Attached Multiple Files Chips */}
          {attachments.length > 0 && (
            <div className="flex flex-wrap gap-1.5 max-h-24 overflow-y-auto">
              {attachments.map((file) => (
                <div
                  key={file.id}
                  className={`inline-flex items-center space-x-1.5 px-2 py-1 rounded-lg text-[11px] border ${
                    isLight
                      ? "bg-white border-slate-200 text-slate-700"
                      : "bg-[#0e1017] border-gray-700 text-gray-200"
                  }`}
                >
                  <FileText className="w-3 h-3 text-blue-500 shrink-0" />
                  <span className="truncate max-w-[130px] font-medium">{file.name}</span>
                  <span className={`text-[10px] ${isLight ? "text-slate-400" : "text-gray-500"}`}>
                    {formatFileSize(file.size)}
                  </span>
                  <button
                    type="button"
                    onClick={() => removeAttachment(file.id)}
                    className={`rounded-full p-0.5 transition ${isLight ? "hover:bg-slate-100 text-slate-400 hover:text-rose-600" : "hover:bg-gray-800 text-gray-400 hover:text-rose-400"}`}
                    title="Remove file"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </div>
              ))}
            </div>
          )}

          <textarea
            ref={promptInputRef}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                if (!loading) handleGenerate();
              }
            }}
            placeholder={
              files && refineMode
                ? "e.g. Add a revenue analytics chart tab and export CSV button..."
                : demoPreview
                ? "Type changes to update the demo picture (e.g. add billing view), or click Start Build..."
                : "Describe your app or drop multiple files (SQL, JSON, CSV, PDF, images)..."
            }
            className={`w-full rounded-xl p-3 outline-none focus:ring-2 focus:ring-blue-500/80 focus:border-transparent resize-none h-24 border text-xs shadow-inner transition-all ${
              isLight
                ? "bg-white text-slate-900 border-slate-300 placeholder-slate-400"
                : "bg-[#0e1017] text-white border-gray-700/80 placeholder-gray-500"
            }`}
          />

          {/* Hidden multi-file input + Attach button */}
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".txt,.md,.json,.csv,.js,.jsx,.ts,.tsx,.html,.css,.py,.sql,.pdf,image/*"
            onChange={(e) => handleFilesSelected(e.target.files)}
            className="hidden"
          />

          <div className="flex items-center space-x-2">
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              disabled={loading}
              className={`flex items-center space-x-1.5 px-3 py-2.5 rounded-xl border text-xs font-medium transition shrink-0 disabled:opacity-50 ${
                isLight
                  ? "bg-white hover:bg-slate-100 border-slate-300 text-slate-700"
                  : "bg-[#0e1017] hover:bg-gray-800 border-gray-700 text-gray-200"
              }`}
              title="Upload multiple reference files (SQL, JSON, CSV, PDF, Code, Images)"
            >
              <Paperclip className="w-3.5 h-3.5 text-blue-500" />
              <span>{attachments.length > 0 ? `Files (${attachments.length})` : "Attach"}</span>
            </button>

            <button
              onClick={() => handleGenerate()}
              disabled={loading || (!prompt.trim() && attachments.length === 0)}
              className="flex-1 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-2.5 rounded-xl transition-all shadow-lg hover:shadow-blue-500/25 active:scale-[0.98] text-xs flex items-center justify-center space-x-2"
            >
              {loading ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  <span>{demoPreview ? "Building..." : "Generating Demo..."}</span>
                </>
              ) : (
                <>
                  <Send className="w-3.5 h-3.5" />
                  <span>
                    {files && refineMode
                      ? "Apply Changes"
                      : demoPreview
                      ? "Update Demo Picture"
                      : prompt.trim() || attachments.length > 0
                      ? "Show Demo Picture"
                      : "Show Demo Picture"}
                  </span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>
      )}
    </div>
  );
}
