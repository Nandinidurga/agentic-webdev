"use client";

import { useState } from "react";
import {
  Play,
  Server,
  X,
  Sparkles,
  Image as ImageIcon,
  Download,
  RefreshCw,
  Pencil,
  LayoutDashboard,
  Table2,
  BarChart3,
  ShoppingBag,
  Columns3,
  MessageSquare,
  Gamepad2,
  Lock,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  ClipboardCheck,
} from "lucide-react";

export interface DemoView {
  id: string;
  title: string;
  description: string;
  layout?: string;
}

export interface DemoKpi {
  label: string;
  value: string;
  trend?: string;
}

export interface DemoSpec {
  appName: string;
  archetype?: string;
  tagline: string;
  accent?: string;
  kpis: DemoKpi[];
  views: DemoView[];
  sampleRows: Record<string, unknown>[];
}

export interface ApiEndpointSummary {
  method: string;
  path: string;
  description: string;
}

export interface SdlcCheck {
  rule: string;
  passed: boolean;
  detail: string;
}

export interface SdlcPhase {
  id: string;
  phase: string;
  status: "passed" | "warning" | "failed";
  checks: SdlcCheck[];
}

export interface SdlcEntity {
  name: string;
  fields: string[];
}

export interface SdlcSpec {
  roles: string[];
  entities: SdlcEntity[];
  functionalRequirements: string[];
  nonFunctionalRequirements: string[];
  sePrinciples: string[];
  testCases: string[];
}

export interface SdlcReport {
  passed: boolean;
  score: number;
  blocking_issues: string[];
  phases: SdlcPhase[];
  sdlc_spec: SdlcSpec;
}

interface DemoPreviewProps {
  demoSpec: DemoSpec;
  demoImage: string;
  demoImages?: Record<string, string>;
  apiSpec: ApiEndpointSummary[];
  sdlcReport?: SdlcReport | null;
  uiTheme?: "dark" | "light";
  loading: boolean;
  onAccept: () => void;
  onCancel: () => void;
  onRequestViewModification?: (viewTitle: string) => void;
}

export default function DemoPreview({
  demoSpec,
  demoImage,
  demoImages = {},
  apiSpec,
  sdlcReport = null,
  uiTheme = "dark",
  loading,
  onAccept,
  onCancel,
  onRequestViewModification,
}: DemoPreviewProps) {
  const views =
    demoSpec.views && demoSpec.views.length > 0
      ? demoSpec.views
      : [{ id: "overview", title: "Overview Dashboard", description: "Main dashboard", layout: "dashboard" }];

  const [activeViewIdx, setActiveViewIdx] = useState<number>(0);
  const [activePanel, setActivePanel] = useState<"pictures" | "sdlc" | "routes">("pictures");
  const [sdlcConfirmed, setSdlcConfirmed] = useState<boolean>(false);

  const isLight = uiTheme === "light";
  const safeIdx = activeViewIdx < views.length ? activeViewIdx : 0;
  const activeView = views[safeIdx];
  const currentPicture = demoImages[activeView.id] || demoImage;

  const sdlcPassed = sdlcReport ? sdlcReport.passed : true;
  const sdlcScore = sdlcReport?.score ?? 100;
  const canStartBuild = !loading && sdlcPassed && sdlcConfirmed;

  const handleDownloadPicture = () => {
    if (!currentPicture) return;
    const a = document.createElement("a");
    a.href = currentPicture;
    a.download = `${(demoSpec.appName || "demo").toLowerCase().replace(/[^a-z0-9]+/g, "-")}-${activeView.id}.svg`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  };

  const getViewIcon = (layout?: string, idx?: number) => {
    const l = (layout || "").toLowerCase();
    if (l === "auth" || l === "login") return <Lock className="w-3.5 h-3.5" />;
    if (l === "storefront" || l === "catalog" || l === "shop") return <ShoppingBag className="w-3.5 h-3.5" />;
    if (l === "kanban" || l === "board") return <Columns3 className="w-3.5 h-3.5" />;
    if (l === "feed" || l === "chat" || l === "social") return <MessageSquare className="w-3.5 h-3.5" />;
    if (l === "interactive" || l === "quiz" || l === "game" || l === "player" || l === "tool") {
      return <Gamepad2 className="w-3.5 h-3.5" />;
    }
    if (l === "analytics") return <BarChart3 className="w-3.5 h-3.5" />;
    if (l === "table") return <Table2 className="w-3.5 h-3.5" />;
    if (l === "dashboard" || idx === 0) return <LayoutDashboard className="w-3.5 h-3.5" />;
    return <Table2 className="w-3.5 h-3.5" />;
  };

  return (
    <div className={`flex-1 flex flex-col h-full overflow-hidden ${isLight ? "bg-slate-50" : "bg-[#0c0e17]"}`}>
      {/* Top Approval Action Banner */}
      <div
        className={`border-b px-5 py-3 flex flex-wrap items-center justify-between gap-3 shrink-0 ${
          isLight
            ? "border-slate-200 bg-white"
            : "border-blue-500/20 bg-gradient-to-r from-[#13182b] via-[#151a2e] to-[#131b2c]"
        }`}
      >
        <div className="space-y-0.5 min-w-0">
          <div className="flex items-center flex-wrap gap-2">
            <span
              className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider border ${
                isLight
                  ? "bg-amber-50 text-amber-700 border-amber-200"
                  : "bg-amber-500/15 text-amber-300 border-amber-500/30"
              }`}
            >
              <ImageIcon className="w-3 h-3" />
              <span>Pre-Build SDLC &amp; Demo Gate</span>
            </span>
            <span
              className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                sdlcPassed
                  ? isLight
                    ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                    : "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                  : isLight
                  ? "bg-rose-50 text-rose-700 border-rose-200"
                  : "bg-rose-500/15 text-rose-300 border-rose-500/30"
              }`}
            >
              <ShieldCheck className="w-3 h-3" />
              <span>SE Rules: {sdlcScore}%</span>
            </span>
            <span className={`text-[11px] ${isLight ? "text-slate-500" : "text-gray-400"}`}>
              {views.length} UIs • {apiSpec.length} APIs • No code generated yet
            </span>
          </div>
          <h2 className={`text-sm font-bold truncate ${isLight ? "text-slate-900" : "text-white"}`}>
            {demoSpec.appName || "Application Demo Picture"}
          </h2>
          <p className={`text-[11px] truncate max-w-2xl ${isLight ? "text-slate-600" : "text-gray-400"}`}>
            Verify the <strong>SDLC &amp; SE Rules</strong> checklist and UI mockups, confirm the gate below, then click{" "}
            <strong className={isLight ? "text-emerald-700" : "text-emerald-300"}>Start Build</strong>.
          </p>
        </div>

        <div className="flex items-center flex-wrap gap-2 shrink-0">
          {currentPicture && activePanel === "pictures" && (
            <button
              type="button"
              onClick={handleDownloadPicture}
              className={`flex items-center space-x-1.5 px-3 py-2 rounded-xl text-xs font-medium border transition ${
                isLight
                  ? "bg-slate-100 hover:bg-slate-200 text-slate-700 border-slate-200"
                  : "bg-gray-800/80 hover:bg-gray-700 text-gray-200 border-gray-700"
              }`}
              title="Download current UI screen picture"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Save Picture</span>
            </button>
          )}

          <button
            type="button"
            onClick={() => setActivePanel(activePanel === "sdlc" ? "pictures" : "sdlc")}
            className={`flex items-center space-x-1.5 px-3 py-2 rounded-xl text-xs font-semibold border transition ${
              activePanel === "sdlc"
                ? "bg-emerald-600 text-white border-emerald-500 shadow-sm"
                : isLight
                ? "bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border-emerald-200"
                : "bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-300 border-emerald-500/30"
            }`}
          >
            <ClipboardCheck className="w-3.5 h-3.5" />
            <span>{activePanel === "sdlc" ? "Show Demo Pictures" : `SDLC & SE Rules (${sdlcScore}%)`}</span>
          </button>

          <button
            type="button"
            onClick={() => setActivePanel(activePanel === "routes" ? "pictures" : "routes")}
            className={`flex items-center space-x-1.5 px-3 py-2 rounded-xl text-xs font-medium border transition ${
              activePanel === "routes"
                ? "bg-indigo-600 text-white border-indigo-500"
                : isLight
                ? "bg-slate-100 hover:bg-slate-200 text-slate-700 border-slate-200"
                : "bg-gray-800/80 hover:bg-gray-700 text-gray-200 border-gray-700"
            }`}
          >
            <Server className={`w-3.5 h-3.5 ${activePanel === "routes" ? "text-white" : isLight ? "text-indigo-600" : "text-indigo-400"}`} />
            <span>{activePanel === "routes" ? "Show Demo Pictures" : `API Routes (${apiSpec.length})`}</span>
          </button>

          <button
            type="button"
            onClick={onCancel}
            disabled={loading}
            className={`flex items-center space-x-1 px-3 py-2 rounded-xl text-xs font-medium border transition disabled:opacity-50 ${
              isLight
                ? "bg-white hover:bg-rose-50 text-slate-700 hover:text-rose-700 border-slate-200 hover:border-rose-300"
                : "bg-gray-800/60 hover:bg-rose-950/60 text-gray-300 hover:text-rose-200 border-gray-700 hover:border-rose-700/60"
            }`}
          >
            <X className="w-3.5 h-3.5" />
            <span>Cancel</span>
          </button>

          <button
            type="button"
            onClick={onAccept}
            disabled={!canStartBuild}
            title={
              !sdlcPassed
                ? "Fix blocking SDLC rule issues in chat before building"
                : !sdlcConfirmed
                ? "Check the SDLC & SE Gate sign-off below before building"
                : "Generate full-stack Express + React application"
            }
            className="flex items-center space-x-2 px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-600/25 transition active:scale-[0.98] disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {loading ? (
              <>
                <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                <span>Building Application...</span>
              </>
            ) : (
              <>
                <Play className="w-3.5 h-3.5 fill-current" />
                <span>Start Build</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Clickable UI Screen Switcher Bar */}
      {activePanel === "pictures" && (
        <div
          className={`border-b px-5 py-2 flex flex-wrap items-center justify-between gap-2 shrink-0 ${
            isLight ? "bg-slate-100/80 border-slate-200" : "bg-[#101422] border-gray-800/80"
          }`}
        >
          <div className="flex items-center space-x-1.5 overflow-x-auto">
            <span className={`text-[10px] uppercase tracking-wider font-semibold mr-1 ${isLight ? "text-slate-500" : "text-gray-500"}`}>
              UI Screens:
            </span>
            {views.slice(0, 6).map((v, idx) => {
              const active = idx === safeIdx;
              return (
                <button
                  key={v.id || idx}
                  type="button"
                  onClick={() => setActiveViewIdx(idx)}
                  className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition shrink-0 ${
                    active
                      ? "bg-blue-600 text-white shadow-sm"
                      : isLight
                      ? "bg-white text-slate-700 hover:bg-slate-200/70 border border-slate-200"
                      : "bg-gray-800/60 text-gray-300 hover:text-white hover:bg-gray-800 border border-gray-800"
                  }`}
                >
                  {getViewIcon(v.layout, idx)}
                  <span>{v.title}</span>
                </button>
              );
            })}
          </div>

          {onRequestViewModification && (
            <button
              type="button"
              onClick={() => onRequestViewModification(activeView.title)}
              className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border text-[11px] font-semibold transition shrink-0 ${
                isLight
                  ? "bg-amber-50 hover:bg-amber-100 text-amber-800 border-amber-200"
                  : "bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border-amber-500/30"
              }`}
            >
              <Pencil className="w-3 h-3" />
              <span>Modify &ldquo;{activeView.title}&rdquo;</span>
            </button>
          )}
        </div>
      )}

      {/* Main Content Area */}
      <div className={`flex-1 p-4 overflow-y-auto flex flex-col items-center justify-start ${isLight ? "bg-slate-100" : "bg-[#090b12]"}`}>
        {activePanel === "sdlc" && sdlcReport && (
          <div className="w-full max-w-5xl space-y-4">
            {/* SDLC Gate Summary Header */}
            <div
              className={`rounded-2xl border p-5 flex flex-wrap items-center justify-between gap-4 ${
                isLight ? "border-slate-200 bg-white shadow-sm" : "border-gray-800 bg-[#121523]"
              }`}
            >
              <div>
                <h3 className={`text-sm font-bold flex items-center space-x-2 ${isLight ? "text-slate-900" : "text-white"}`}>
                  <ShieldCheck className="w-4 h-4 text-emerald-500" />
                  <span>SDLC &amp; Software Engineering (SE) Pre-Generation Gate</span>
                </h3>
                <p className={`text-xs mt-1 ${isLight ? "text-slate-600" : "text-gray-400"}`}>
                  Enforces Requirements Analysis, System/Entity Design, Modular Architecture, and V&amp;V checks before generating code.
                </p>
              </div>
              <div
                className={`px-3.5 py-2 rounded-xl border text-xs font-bold ${
                  sdlcPassed
                    ? isLight
                      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                      : "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                    : isLight
                    ? "bg-rose-50 text-rose-700 border-rose-200"
                    : "bg-rose-500/15 text-rose-300 border-rose-500/30"
                }`}
              >
                {sdlcPassed ? `GATE PASSED • ${sdlcScore}%` : `GATE BLOCKED • ${sdlcScore}%`}
              </div>
            </div>

            {sdlcReport.blocking_issues && sdlcReport.blocking_issues.length > 0 && (
              <div className={`rounded-xl border p-4 space-y-1.5 ${isLight ? "bg-rose-50 border-rose-200 text-rose-800" : "bg-rose-950/30 border-rose-500/40 text-rose-200"}`}>
                <div className="text-xs font-bold uppercase tracking-wider">Blocking SDLC Issues</div>
                {sdlcReport.blocking_issues.map((issue, idx) => (
                  <div key={idx} className="text-xs flex items-center space-x-2">
                    <XCircle className="w-3.5 h-3.5 shrink-0" />
                    <span>{issue}</span>
                  </div>
                ))}
              </div>
            )}

            {/* 4 SDLC Phase Compliance Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
              {(sdlcReport.phases || []).map((phase) => (
                <div
                  key={phase.id}
                  className={`rounded-2xl border p-4 space-y-3 ${
                    isLight ? "bg-white border-slate-200 shadow-sm" : "bg-[#121523] border-gray-800"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <h4 className={`text-xs font-bold ${isLight ? "text-slate-900" : "text-white"}`}>{phase.phase}</h4>
                    <span
                      className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full border ${
                        phase.status === "passed"
                          ? isLight
                            ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                            : "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                          : phase.status === "warning"
                          ? isLight
                            ? "bg-amber-50 text-amber-700 border-amber-200"
                            : "bg-amber-500/15 text-amber-300 border-amber-500/30"
                          : isLight
                          ? "bg-rose-50 text-rose-700 border-rose-200"
                          : "bg-rose-500/15 text-rose-300 border-rose-500/30"
                      }`}
                    >
                      {phase.status}
                    </span>
                  </div>
                  <div className="space-y-2">
                    {(phase.checks || []).map((chk, cIdx) => (
                      <div key={cIdx} className="flex items-start space-x-2 text-xs">
                        {chk.passed ? (
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0 mt-0.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5 text-amber-500 shrink-0 mt-0.5" />
                        )}
                        <div>
                          <div className={`font-semibold ${isLight ? "text-slate-800" : "text-gray-200"}`}>{chk.rule}</div>
                          <div className={`text-[11px] ${isLight ? "text-slate-500" : "text-gray-400"}`}>{chk.detail}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>

            {/* SRS Specification Details (Roles, Entities, FR/NFR, SE Principles, Tests) */}
            {sdlcReport.sdlc_spec && (
              <div
                className={`rounded-2xl border p-5 grid grid-cols-1 md:grid-cols-2 gap-4 ${
                  isLight ? "bg-white border-slate-200 shadow-sm" : "bg-[#121523] border-gray-800"
                }`}
              >
                <div className="space-y-2">
                  <div className={`text-[11px] font-bold uppercase tracking-wider ${isLight ? "text-slate-500" : "text-gray-400"}`}>
                    SRS Roles &amp; Domain Entities
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {(sdlcReport.sdlc_spec.roles || []).map((role, rIdx) => (
                      <span
                        key={rIdx}
                        className={`px-2 py-0.5 rounded-md text-[11px] font-medium border ${
                          isLight ? "bg-blue-50 text-blue-700 border-blue-200" : "bg-blue-500/15 text-blue-300 border-blue-500/30"
                        }`}
                      >
                        {role}
                      </span>
                    ))}
                  </div>
                  <div className="space-y-1.5 pt-1">
                    {(sdlcReport.sdlc_spec.entities || []).map((ent, eIdx) => (
                      <div
                        key={eIdx}
                        className={`p-2 rounded-lg border text-[11px] font-mono ${
                          isLight ? "bg-slate-50 border-slate-200 text-slate-800" : "bg-[#0e101b] border-gray-800 text-gray-300"
                        }`}
                      >
                        <strong className={isLight ? "text-indigo-700" : "text-indigo-300"}>{ent.name}</strong>:{" "}
                        {(ent.fields || []).join(", ")}
                      </div>
                    ))}
                  </div>
                </div>

                <div className="space-y-2">
                  <div className={`text-[11px] font-bold uppercase tracking-wider ${isLight ? "text-slate-500" : "text-gray-400"}`}>
                    Functional / Non-Functional &amp; V&amp;V Plan
                  </div>
                  <ul className={`space-y-1 text-[11px] ${isLight ? "text-slate-700" : "text-gray-300"}`}>
                    {(sdlcReport.sdlc_spec.functionalRequirements || []).map((fr, idx) => (
                      <li key={`fr-${idx}`}>• {fr}</li>
                    ))}
                    {(sdlcReport.sdlc_spec.nonFunctionalRequirements || []).map((nfr, idx) => (
                      <li key={`nfr-${idx}`} className={isLight ? "text-slate-600" : "text-gray-400"}>• {nfr}</li>
                    ))}
                    {(sdlcReport.sdlc_spec.testCases || []).map((tc, idx) => (
                      <li key={`tc-${idx}`} className={isLight ? "text-emerald-700" : "text-emerald-300"}>✓ {tc}</li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </div>
        )}

        {activePanel === "routes" && (
          <div
            className={`w-full max-w-5xl rounded-2xl border p-5 space-y-3 ${
              isLight ? "border-slate-200 bg-white shadow-sm" : "border-gray-800 bg-[#121523]"
            }`}
          >
            <div className={`flex items-center justify-between border-b pb-3 ${isLight ? "border-slate-200" : "border-gray-800"}`}>
              <div>
                <h3 className={`text-sm font-bold ${isLight ? "text-slate-900" : "text-white"}`}>
                  Planned Express.js REST API Contract
                </h3>
                <p className={`text-xs ${isLight ? "text-slate-500" : "text-gray-400"}`}>
                  These endpoints will be generated in /server.js only after SDLC sign-off and Start Build
                </p>
              </div>
              <span
                className={`text-[11px] font-mono px-2.5 py-1 rounded-lg border ${
                  isLight
                    ? "text-indigo-700 bg-indigo-50 border-indigo-200"
                    : "text-indigo-300 bg-indigo-500/10 border-indigo-500/30"
                }`}
              >
                Port 5000 + Dual-Mode Mock
              </span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
              {apiSpec.map((ep, idx) => (
                <div
                  key={idx}
                  className={`p-3 rounded-xl border flex items-start space-x-3 ${
                    isLight ? "bg-slate-50 border-slate-200" : "bg-[#0e101b] border-gray-800/90"
                  }`}
                >
                  <span
                    className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border shrink-0 ${
                      isLight
                        ? "bg-blue-50 text-blue-700 border-blue-200"
                        : "bg-blue-500/15 text-blue-300 border-blue-500/30"
                    }`}
                  >
                    {ep.method}
                  </span>
                  <div className="min-w-0">
                    <div className={`font-mono text-xs font-semibold truncate ${isLight ? "text-slate-900" : "text-white"}`}>
                      {ep.path}
                    </div>
                    <div className={`text-[11px] line-clamp-2 mt-0.5 ${isLight ? "text-slate-600" : "text-gray-400"}`}>
                      {ep.description}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activePanel === "pictures" && (
          <div className="w-full max-w-5xl flex flex-col items-center space-y-3">
            {/* Rendered Demo Picture with Clickable Sidebar Hotspots */}
            <div
              className={`relative w-full rounded-2xl border p-2 shadow-xl overflow-hidden ${
                isLight ? "border-slate-200 bg-white" : "border-gray-800 bg-[#0d111c] shadow-blue-950/30"
              }`}
            >
              {currentPicture ? (
                <div className="relative w-full">
                  <img
                    src={currentPicture}
                    alt={`${demoSpec.appName || "App"} - ${activeView.title} Demo Picture`}
                    className="w-full h-auto rounded-xl block select-none"
                  />
                  {views.slice(0, 6).map((v, idx) => {
                    const topPct = ((165 + idx * 44) / 760) * 100;
                    const heightPct = (36 / 760) * 100;
                    return (
                      <button
                        key={v.id || idx}
                        type="button"
                        onClick={() => setActiveViewIdx(idx)}
                        title={`Switch to ${v.title} UI`}
                        aria-label={`Switch to ${v.title}`}
                        style={{
                          left: "1.875%",
                          width: "15%",
                          top: `${topPct}%`,
                          height: `${heightPct}%`,
                        }}
                        className="absolute rounded-lg cursor-pointer hover:ring-2 hover:ring-blue-400/70 transition bg-transparent"
                      />
                    );
                  })}
                </div>
              ) : (
                <div className={`h-96 flex items-center justify-center text-xs ${isLight ? "text-slate-500" : "text-gray-400"}`}>
                  Demo picture preview unavailable.
                </div>
              )}
            </div>
          </div>
        )}

        {/* Persistent Bottom SDLC Gate Sign-Off & Start Build Bar */}
        <div
          className={`w-full max-w-5xl mt-3 flex flex-wrap items-center justify-between gap-3 px-4 py-3 rounded-xl border ${
            isLight ? "bg-white border-slate-200 shadow-sm" : "bg-[#121625] border-gray-800/90"
          }`}
        >
          <div className="flex flex-col space-y-1">
            <label className={`inline-flex items-center space-x-2 text-xs cursor-pointer select-none ${isLight ? "text-slate-800" : "text-gray-200"}`}>
              <input
                type="checkbox"
                checked={sdlcConfirmed}
                onChange={(e) => setSdlcConfirmed(e.target.checked)}
                disabled={!sdlcPassed}
                className="w-4 h-4 rounded accent-emerald-600 cursor-pointer"
              />
              <span>
                <strong>SDLC / SE Gate Approval:</strong> I reviewed the SRS requirements, data entities, modular architecture &amp; V&amp;V checklist ({sdlcScore}%).
              </span>
            </label>
            <div className={`flex items-center space-x-2 text-[11px] pl-6 ${isLight ? "text-slate-500" : "text-gray-400"}`}>
              <Sparkles className="w-3.5 h-3.5 text-amber-500 shrink-0" />
              <span>
                Active View: <strong>{activeView.title}</strong> — {activeView.description}
              </span>
            </div>
          </div>

          <div className="flex items-center space-x-2">
            {activePanel !== "sdlc" && (
              <button
                type="button"
                onClick={() => setActivePanel("sdlc")}
                className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl text-xs font-medium border transition ${
                  isLight
                    ? "bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border-emerald-200"
                    : "bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300 border-emerald-500/30"
                }`}
              >
                <ClipboardCheck className="w-3.5 h-3.5" />
                <span>Inspect SDLC Checklist</span>
              </button>
            )}
            {onRequestViewModification && activePanel === "pictures" && (
              <button
                type="button"
                onClick={() => onRequestViewModification(activeView.title)}
                className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl text-xs font-medium border transition ${
                  isLight
                    ? "bg-slate-100 hover:bg-slate-200 text-slate-700 border-slate-200"
                    : "bg-gray-800 hover:bg-gray-700 text-gray-200 border-gray-700"
                }`}
              >
                <Pencil className="w-3 h-3 text-amber-500" />
                <span>Edit This UI</span>
              </button>
            )}
            <button
              type="button"
              onClick={onAccept}
              disabled={!canStartBuild}
              className="flex items-center space-x-2 px-4 py-1.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-md transition disabled:opacity-40 disabled:cursor-not-allowed"
            >
              <Play className="w-3.5 h-3.5 fill-current" />
              <span>{loading ? "Building..." : "Start Build"}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
