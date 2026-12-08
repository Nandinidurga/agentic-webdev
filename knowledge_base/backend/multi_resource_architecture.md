# Multi-Entity Express.js Backend & Analytics Architecture

Large full-stack web applications manage multiple interconnected domain resources rather than a single generic `/api/items` list.

## 1. Multi-Entity In-Memory Data Stores
Organize domain data into distinct collections with realistic, rich seed records (5-8 records per main entity) and cross-entity foreign keys (e.g., `customerId`, `departmentId`, `courseId`, `orderId`).

```javascript
let departments = [
  { id: 'dept-1', name: 'Cardiology', head: 'Dr. Elena Vance', capacity: 40 },
  { id: 'dept-2', name: 'Neurology', head: 'Dr. Marcus Chen', capacity: 28 }
];

let appointments = [
  { id: 'apt-101', patientName: 'Aarav Mehta', departmentId: 'dept-1', status: 'Confirmed', fee: 150, date: '2026-12-10' }
];
```

## 2. Domain-Specific Endpoints + Aggregation Analytics
In addition to standard CRUD routes per resource (`/api/<resource>`, `/api/<resource>/:id`), always expose:
- `GET /api/health`: Server health & uptime payload.
- `GET /api/analytics` (or `/api/summary`): Computes live KPI totals, grouped counts by status/category, and revenue/utilization metrics from the live stores.
- Workflow action endpoints (e.g., `PATCH /api/orders/:id/status`, `POST /api/enrollments`, `POST /api/bookings/:id/cancel`) that validate transitions and update related entities atomically.
