"use client";

import { useState } from "react";
import {
  CheckCircle2,
  LayoutDashboard,
  Layers,
  BarChart3,
  Server,
  Search,
  Plus,
  X,
  Sparkles,
  ArrowRight,
  Table2,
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
  apiSpec: ApiEndpointSummary[];
  loading: boolean;
  onAccept: () => void;
  onCancel: () => void;
}

export default function DemoPreview({
  demoSpec,
  apiSpec,
  loading,
  onAccept,
  onCancel,
}: DemoPreviewProps) {
  const views = demoSpec.views && demoSpec.views.length > 0
    ? demoSpec.views
    : [{ id: "overview", title: "Overview", description: "Main workspace", layout: "dashboard" }];
  const [activeViewId, setActiveViewId] = useState<string>(views[0].id);
  const [showEndpoints, setShowEndpoints] = useState<boolean>(false);

  const activeView = views.find((v) => v.id === activeViewId) || views[0];
  const sampleRows = Array.isArray(demoSpec.sampleRows) ? demoSpec.sampleRows : [];
  const columns = sampleRows.length > 0 ? Object.keys(sampleRows[0]).slice(0, 5) : ["id", "name", "status"];

  const getViewIcon = (layout?: string, idx?: number) => {
    if (layout === "dashboard" || idx === 0) return <LayoutDashboard className="w-4 h-4" />;
    if (layout === "analytics") return <BarChart3 className="w-4 h-4" />;
    return <Table2 className="w-4 h-4" />;
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-[#0c0e17] overflow-hidden">
      {/* Top Approval Action Banner */}
      <div className="border-b border-blue-500/20 bg-gradient-to-r from-[#13182b] via-[#151a2e] to-[#131b2c] px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 shrink-0">
        <div className="space-y-0.5 min-w-0">
          <div className="flex items-center space-x-2">
            <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider bg-amber-500/15 text-amber-300 border border-amber-500/30">
              <Sparkles className="w-3 h-3" />
              <span>Interactive Demo Blueprint</span>
            </span>
            <span className="text-[11px] text-gray-400">
              {views.length} UI Views • {apiSpec.length} Planned API Routes
            </span>
          </div>
          <h2 className="text-sm font-bold text-white truncate">
            {demoSpec.appName || "Application Prototype"}
          </h2>
          <p className="text-[11px] text-gray-400 truncate max-w-2xl">
            Click through the mockup views below, type edits in the chat to revise, or accept to build the full-stack app.
          </p>
        </div>

        <div className="flex items-center space-x-2.5 shrink-0">
          <button
            type="button"
            onClick={() => setShowEndpoints((prev) => !prev)}
            className="flex items-center space-x-1.5 px-3 py-2 rounded-xl bg-gray-800/80 hover:bg-gray-700 text-xs font-medium text-gray-200 border border-gray-700 transition"
          >
            <Server className="w-3.5 h-3.5 text-indigo-400" />
            <span>{showEndpoints ? "Show UI Demo" : `API Routes (${apiSpec.length})`}</span>
          </button>

          <button
            type="button"
            onClick={onCancel}
            disabled={loading}
            className="flex items-center space-x-1 px-3 py-2 rounded-xl bg-gray-800/60 hover:bg-rose-950/60 text-xs font-medium text-gray-300 hover:text-rose-200 border border-gray-700 hover:border-rose-700/60 transition disabled:opacity-50"
          >
            <X className="w-3.5 h-3.5" />
            <span>Cancel</span>
          </button>

          <button
            type="button"
            onClick={onAccept}
            disabled={loading}
            className="flex items-center space-x-2 px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-600/20 transition active:scale-[0.98] disabled:opacity-50"
          >
            <CheckCircle2 className="w-4 h-4" />
            <span>{loading ? "Building Full App..." : "Accept & Generate Full-Stack App"}</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Main Demo Canvas */}
      <div className="flex-1 p-5 overflow-hidden flex flex-col">
        {showEndpoints ? (
          <div className="flex-1 rounded-2xl border border-gray-800 bg-[#121523] overflow-y-auto p-5 space-y-3">
            <div className="flex items-center justify-between border-b border-gray-800 pb-3">
              <div>
                <h3 className="text-sm font-bold text-white">Planned Express.js REST API Contract</h3>
                <p className="text-xs text-gray-400">
                  These endpoints will be generated in /server.js and wired to /services/api.js
                </p>
              </div>
              <span className="text-[11px] font-mono text-indigo-300 bg-indigo-500/10 border border-indigo-500/30 px-2.5 py-1 rounded-lg">
                Port 5000 + Dual-Mode Mock
              </span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
              {apiSpec.map((ep, idx) => (
                <div
                  key={idx}
                  className="p-3 rounded-xl bg-[#0e101b] border border-gray-800/90 flex items-start space-x-3"
                >
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-blue-500/15 text-blue-300 border border-blue-500/30 shrink-0">
                    {ep.method}
                  </span>
                  <div className="min-w-0">
                    <div className="font-mono text-xs text-white font-semibold truncate">{ep.path}</div>
                    <div className="text-[11px] text-gray-400 line-clamp-2 mt-0.5">{ep.description}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ) : (
          /* Interactive Clickable App Shell Mockup */
          <div className="flex-1 rounded-2xl border border-gray-800 bg-[#0b0e18] shadow-2xl overflow-hidden flex">
            {/* Mockup Left Sidebar */}
            <aside className="w-56 bg-[#111626] border-r border-slate-800/80 p-4 flex flex-col justify-between shrink-0">
              <div className="space-y-5">
                <div className="flex items-center space-x-2.5 px-2">
                  <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-blue-600 to-indigo-600 flex items-center justify-center text-white shadow">
                    <Layers className="w-4 h-4" />
                  </div>
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-white truncate">{demoSpec.appName}</div>
                    <div className="text-[10px] text-slate-400">Preview Prototype</div>
                  </div>
                </div>

                <nav className="space-y-1">
                  {views.map((view, idx) => {
                    const active = view.id === activeView.id;
                    return (
                      <button
                        key={view.id}
                        type="button"
                        onClick={() => setActiveViewId(view.id)}
                        className={`w-full flex items-center space-x-2.5 px-3 py-2.5 rounded-xl text-xs font-medium transition text-left ${
                          active
                            ? "bg-blue-600 text-white shadow-md shadow-blue-600/20"
                            : "text-slate-400 hover:text-white hover:bg-slate-800/60"
                        }`}
                      >
                        {getViewIcon(view.layout, idx)}
                        <span className="truncate">{view.title}</span>
                      </button>
                    );
                  })}
                </nav>
              </div>

              <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 text-[10px] text-slate-400 space-y-1">
                <div className="flex items-center space-x-1.5 text-emerald-400 font-semibold">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                  <span>Interactive Wireframe</span>
                </div>
                <p>Full business logic & Express server generate on Accept.</p>
              </div>
            </aside>

            {/* Mockup Main Area */}
            <div className="flex-1 flex flex-col min-w-0 bg-[#0d111d]">
              {/* Mockup Header */}
              <div className="h-14 border-b border-slate-800/80 px-6 flex items-center justify-between shrink-0 bg-[#101422]">
                <div>
                  <h3 className="text-sm font-bold text-white">{activeView.title}</h3>
                  <p className="text-[11px] text-slate-400 truncate max-w-md">{activeView.description}</p>
                </div>
                <div className="flex items-center space-x-2.5">
                  <div className="hidden sm:flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-[11px] text-slate-400">
                    <Search className="w-3.5 h-3.5" />
                    <span>Search records...</span>
                  </div>
                  <div className="flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-blue-600/90 text-white text-[11px] font-semibold">
                    <Plus className="w-3.5 h-3.5" />
                    <span>New Entry</span>
                  </div>
                </div>
              </div>

              {/* Mockup Body */}
              <div className="flex-1 overflow-y-auto p-6 space-y-6">
                {/* KPI Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                  {(demoSpec.kpis || []).slice(0, 4).map((kpi, idx) => (
                    <div
                      key={idx}
                      className="p-4 rounded-2xl bg-slate-900/70 border border-slate-800/90 space-y-1.5"
                    >
                      <div className="text-[11px] text-slate-400 font-medium">{kpi.label}</div>
                      <div className="text-xl font-bold text-white">{kpi.value}</div>
                      {kpi.trend && (
                        <div className="text-[10px] font-medium text-emerald-400">{kpi.trend}</div>
                      )}
                    </div>
                  ))}
                </div>

                {/* Simulated Chart Strip on Overview / Analytics */}
                {(activeView.layout === "dashboard" || activeView.layout === "analytics" || activeView.id === "overview") && (
                  <div className="p-5 rounded-2xl bg-slate-900/60 border border-slate-800/90 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-white">Live Distribution Preview ({activeView.title})</span>
                      <span className="text-[10px] text-slate-400 font-mono">Sample Visualization</span>
                    </div>
                    <div className="flex items-end space-x-3 h-24 pt-2">
                      {[48, 72, 58, 90, 64, 82, 95].map((pct, i) => (
                        <div key={i} className="flex-1 flex flex-col items-center space-y-1 h-full justify-end">
                          <div
                            className="w-full rounded-t-lg bg-gradient-to-t from-blue-600/80 to-indigo-400/90 transition-all"
                            style={{ height: `${pct}%` }}
                          />
                          <span className="text-[9px] text-slate-500 font-mono">D{i + 1}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Sample Entity Data Table */}
                <div className="rounded-2xl bg-slate-900/60 border border-slate-800/90 overflow-hidden">
                  <div className="px-4 py-3 border-b border-slate-800 flex items-center justify-between">
                    <span className="text-xs font-semibold text-white">
                      {activeView.title} — Sample Data Preview
                    </span>
                    <span className="text-[10px] text-slate-400">
                      Populated with live CRUD & Express sync after Accept
                    </span>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-slate-950/60 text-[10px] uppercase tracking-wider text-slate-400">
                        <tr>
                          {columns.map((col) => (
                            <th key={col} className="px-4 py-2.5 font-semibold">
                              {col}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/70">
                        {sampleRows.map((row, rIdx) => (
                          <tr key={rIdx} className="hover:bg-slate-800/30">
                            {columns.map((col) => (
                              <td key={col} className="px-4 py-2.5 text-slate-300 font-mono text-[11px] truncate max-w-[180px]">
                                {String(row[col] ?? "—")}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

