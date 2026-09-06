# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Delegated and already recorded by the project: React 18 + Vite 5 + TypeScript 5,
Tailwind CSS 3, shadcn/ui (Radix primitives), TanStack Query 5 (30 s refetch),
Zustand 4 for light global state (selected zone, filters), Framer Motion 11 for
motion, Chart.js 4 via react-chartjs-2 for time-series and distribution charts,
Leaflet 1.9 + react-leaflet for maps, lucide-react for iconography. The frontend
lives in `new bloomwatch/frontend/` and its production build is served by the
FastAPI entry point `backend/app/main.py` from `frontend/dist` (wired in Phase 9).
Full manifest and scaffold commands in `SKILLS-Y-REQUIREMENTS.txt`.

## Users

Primary users are staff at agro-industrial producers in the Dominican Republic:
field operators (often not technically trained) who need to know at a glance which
zones need attention, and the agronomist or production supervisor who reviews the
analysis and is the named human that approves or rejects every recommendation
before it reaches the external irrigation system. Secondary audience: the buyers
and investors the product is demonstrated to, who read the same screens as proof
that the product is real and reliable.

## Product Purpose

Bloom Watch RD is a remote crop-visibility module that attaches as an add-on to
an existing automated-irrigation system. It observes crop state from field
telemetry (ESP32 devices) and external data (satellite, weather), analyses it
into a 0-100 health score with a green/amber/red status per zone, predicts
short-term risk (soil moisture at 6/12/24 h, health score at 3/7 d, probability
of a zone turning critical within 48 h), and recommends operational actions.
Success is a customer who trusts the screen enough to act on it during a real
operating day, and a demo that never fails in front of a buyer.

## Positioning

Bloom Watch observes, analyses, predicts and recommends; it never controls
irrigation. The external irrigation system executes. Every recommendation is
marked as a suggestion and requires confirmation from a named human professional;
the external system is contacted only from the approval step, with the approver's
name in the trace. This human-approval gate is a product commitment, not a
technical limitation, and it is the line a competitor bolting an "auto-apply"
button onto the same data could not truthfully copy.

## Operating Context

Delicate crops, non-technical field staff, and limited rural connectivity. The
customer is buying operational peace of mind, not features. A live demo must run
without depending on external services or field connectivity, which is why
`DEMO_MODE=True` (the default) makes the backend serve deterministic sample data.
The dashboard is the product's front door (`/`); the SCADA map is one screen
among several (`/scada`). Data on screen refreshes on a ~30 s cadence.

## Capabilities and Constraints

- Backend is Python 3.11+ / FastAPI. Business logic lives in `services/` (and the
  predictive layer in `ml/`); routers in `api/` only validate and delegate.
- Domain models are Pydantic; no loose dicts between layers. Domain vocabulary is
  Spanish (`Predio`, `Zona`, `LecturaRemota`, `EventoOperativo`, `EstadoZona`,
  `Alerta`, `Recomendacion`, `PrediccionZona`, and field/literal names such as
  `humedad_suelo_pct`, `factores_riesgo`, `"riego"`, `"optimo"`). Everything else
  — functions, variables, components, filenames, comments — is English.
- Every external data source is reached through an abstract interface
  (Protocol/ABC), never called directly from a service. No hardcoded secrets.
- The predictive layer never returns a bare number: always an interval plus a
  confidence, and it never executes anything.
- Every file opens with a header comment stating its purpose, inputs and outputs.
  No dead code, nothing kept "just in case". Small, frequent, descriptive commits.
- Each phase closes only with the test suite green (`backend/.venv/Scripts/pytest`;
  currently 70 passing).
- Current API surface: `GET /api/health`, `GET /api/providers`,
  `POST /api/telemetry` (+ config and latest-per-zone), SCADA
  (`/api/predios/{id}/scada|kpis`, `/api/zonas/{codigo}/detalle`, `/api/alertas`,
  `POST /api/alertas/{id}/reconocer`), Intelligence
  (`/api/zonas/{codigo}/prediccion|recomendacion`,
  `/api/predios/{id}/recomendaciones`, `POST /api/recomendaciones/{id}/aprobar`).
- Undecided / not yet built: read endpoints backing several Phase 7 screens
  (operational-event log with CSV export, scheduled-irrigation calendar, device
  list with battery/signal, automation rules with per-crop editable thresholds,
  active-provider selection). These are to be added with services and tests as
  part of the frontend phase.
- Known gap to close in the frontend phase: `scada_service` reads from the
  provider while `telemetry_service.ingest` writes to the in-memory repository, so
  simulator telemetry does not currently move the SCADA grid; the fix (merge
  sensor readings from the repository over provider readings, per zone) must ship
  with tests.

## Brand Commitments

- Name: **Bloom Watch RD** (product line "Bloom Watch RD 2.0"). UI language is
  Spanish; documentation is read by business readers as well as developers.
- The "recommends, never executes" and "a named professional approves" language
  is binding and must be visible wherever a recommendation appears on screen
  (legend: "La decisión final la toma el profesional a cargo").
- Working aesthetic, settled with the user: "glass over blueprint" — keep the
  Phase 6 "Híbrido técnico" base (light cool ground, faint blueprint grid,
  monospace numerics in Fira Code, engineering corner registration marks, solid
  green/amber/red status chips) and render panel surfaces as translucent frosted
  glass over that grid. Recorded here as a binding constraint only; the full
  visual system is owned by the surface brief and DESIGN.md.

## Evidence on Hand

- Reference mockups (static HTML, gitignored):
  `new bloomwatch/.superpowers/brainstorm/6766-1788714948/content/dashboard-v2.html`
  (dashboard bento, current lead), `dashboard-hibrido.html`, and
  `visual-direction.html` (three token sets; the default `:root` is the chosen
  "Híbrido técnico" one).
- Deterministic demo data in `backend/app/db/demo_data.py` and
  `backend/app/providers/_demo_world.py`, calibrated to a realistic SCADA grid
  distribution (roughly 13 óptimo / 8 atención / 3 crítico across 24 zones of a
  48 ha banana demo farm).
- No real customers, pricing, benchmarks, or third-party endpoints exist yet;
  future work must not fabricate them. Screens demonstrated to buyers run on
  `DEMO_MODE` sample data and should be understood as such.

## Product Principles

1. Demonstrable and reliable beats theoretically elegant: everything on screen
   must survive a live demo without failing.
2. Every technical decision must be defensible to a buyer or investor, not only
   to another engineer — and stated in one line when a path is chosen.
3. The human-approval gate is sacred: the UI never implies the software acts on
   the field on its own, and any outward action asks for explicit confirmation.
4. Built for delicate crops, non-technical field staff, and limited connectivity;
   the customer is buying operational peace of mind.
5. No screen ships empty, broken, or on placeholder data — a route that exists is
   a route that works.

## Accessibility & Inclusion

Production floor for all shipped UI: WCAG AA contrast, functional text ≥ 11px and
body text ≥ 14px, no purely decorative glow, and `prefers-reduced-motion`
respected for every entrance and chart-draw animation. Field operators are often
not technically trained, so status must be legible from colour plus shape plus
label, never colour alone.
