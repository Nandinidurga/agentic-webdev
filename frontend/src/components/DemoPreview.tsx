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

interface DemoPreviewProps {
  demoSpec: DemoSpec;
  demoImage: string;
  demoImages?: Record<string, string>;
  apiSpec: ApiEndpointSummary[];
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
  const [showEndpoints, setShowEndpoints] = useState<boolean>(false);

  const isLight = uiTheme === "light";
  const safeIdx = activeViewIdx < views.length ? activeViewIdx : 0;
  const activeView = views[safeIdx];
  const currentPicture = demoImages[activeView.id] || demoImage;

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
    if (layout === "dashboard" || idx === 0) return <LayoutDashboard className="w-3.5 h-3.5" />;
    if (layout === "analytics") return <BarChart3 className="w-3.5 h-3.5" />;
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
          <div className="flex items-center space-x-2">
            <span
              className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider border ${
                isLight
                  ? "bg-amber-50 text-amber-700 border-amber-200"
                  : "bg-amber-500/15 text-amber-300 border-amber-500/30"
              }`}
            >
              <ImageIcon className="w-3 h-3" />
              <span>Interactive Demo Pictures</span>
            </span>
            <span className={`text-[11px] ${isLight ? "text-slate-500" : "text-gray-400"}`}>
              {views.length} Clickable UIs • {apiSpec.length} Planned APIs • No files generated yet
            </span>
          </div>
          <h2 className={`text-sm font-bold truncate ${isLight ? "text-slate-900" : "text-white"}`}>
            {demoSpec.appName || "Application Demo Picture"}
          </h2>
          <p className={`text-[11px] truncate max-w-2xl ${isLight ? "text-slate-600" : "text-gray-400"}`}>
            Click different UI screens below (or in the sidebar of the picture). Request changes in chat, or click{" "}
            <strong className={isLight ? "text-emerald-700" : "text-emerald-300"}>Start Build</strong>{" "}when ready.
          </p>
        </div>

        <div className="flex items-center space-x-2 shrink-0">
          {currentPicture && (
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
            onClick={() => setShowEndpoints((prev) => !prev)}
            className={`flex items-center space-x-1.5 px-3 py-2 rounded-xl text-xs font-medium border transition ${
              isLight
                ? "bg-slate-100 hover:bg-slate-200 text-slate-700 border-slate-200"
                : "bg-gray-800/80 hover:bg-gray-700 text-gray-200 border-gray-700"
            }`}
          >
            <Server className={`w-3.5 h-3.5 ${isLight ? "text-indigo-600" : "text-indigo-400"}`} />
            <span>{showEndpoints ? "Show Demo Pictures" : `API Routes (${apiSpec.length})`}</span>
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
            disabled={loading}
            className="flex items-center space-x-2 px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-600/25 transition active:scale-[0.98] disabled:opacity-50"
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
      {!showEndpoints && (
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

      {/* Main Demo Picture Canvas */}
      <div className={`flex-1 p-4 overflow-y-auto flex flex-col items-center justify-start ${isLight ? "bg-slate-100" : "bg-[#090b12]"}`}>
        {showEndpoints ? (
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
                  These endpoints will be generated in /server.js only after you click Start Build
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
        ) : (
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

            {/* Bottom Confirmation Strip */}
            <div
              className={`w-full flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 rounded-xl border ${
                isLight ? "bg-white border-slate-200 shadow-sm" : "bg-[#121625] border-gray-800/90"
              }`}
            >
              <div className={`flex items-center space-x-2 text-xs ${isLight ? "text-slate-700" : "text-gray-300"}`}>
                <Sparkles className="w-4 h-4 text-amber-500 shrink-0" />
                <span>
                  Viewing <strong>{activeView.title}</strong>: {activeView.description}
                </span>
              </div>
              <div className="flex items-center space-x-2">
                {onRequestViewModification && (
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
                  disabled={loading}
                  className="flex items-center space-x-2 px-4 py-1.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-md transition disabled:opacity-50"
                >
                  <Play className="w-3.5 h-3.5 fill-current" />
                  <span>{loading ? "Building..." : "Start Build"}</span>
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
