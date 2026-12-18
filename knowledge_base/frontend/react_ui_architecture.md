# Modular React & Tailwind CSS Multi-View Application Architecture

When building large, production-grade React applications (dashboards, SaaS platforms, portals, marketplaces, CRMs), structure the UI into clean, reusable components rather than a single monolithic `App.js`.

## 1. Recommended Modular File Tree
- `/App.js`: Top-level application shell managing active route/tab (`overview`, `workspace`, `analytics`, `settings`), shared domain state, toast notifications, and data loading.
- `/components/Sidebar.js`: Persistent navigation rail with brand logo, grouped navigation items, item count badges, and system status indicator.
- `/components/Header.js`: Top bar with current view title, global search input, quick-create action button, and connection/mode badge.
- `/components/OverviewView.js`: Executive dashboard with 3-4 KPI summary cards, trend bars/charts (pure SVG or CSS progress bars), and recent activity feed.
- `/components/EntityManager.js`: Rich interactive workspace (filterable cards or sortable data table, status pills, category tabs, bulk/row actions).
- `/components/FormModal.js`: Accessible modal/drawer for creating or inspecting/editing records with field validation.
- `/services/api.js`: Dual-mode API client with rich domain seed stores for all entities.
- `/styles.css`: Supplemental custom scrollbar, animation, and utility styling alongside Tailwind CSS classes.

## 2. Visual Design & Layout Rules
- Use a cohesive color system (e.g., clean slate/zinc dark or crisp light theme with 1 primary accent and semantic status badges: emerald for success/active, amber for pending/warning, rose for alert/critical).
- Use responsive Tailwind grids (`grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4`) and generous spacing (`p-6`, `space-y-6`).
- Always include empty states, loading indicators, confirmation actions, and live derived metrics (totals, counts, averages, completion percentages).
- Keep all component imports relative with `.js` extensions (e.g. `import Sidebar from './components/Sidebar';`) so Sandpack resolves every module cleanly.
