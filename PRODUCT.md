# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

React 19 + Vite + TypeScript 5, Tailwind CSS v4 (`@tailwindcss/vite`), Radix
Dialog + `class-variance-authority` + a `cn` helper (clsx + tailwind-merge) for
components, TanStack Query 5 (~30 s refetch), react-router 7, Chart.js 4 via
react-chartjs-2 for time-series and distribution charts, Leaflet 1.9 +
react-leaflet 5 (+ `@turf/area`) for maps, lucide-react for iconography.
`framer-motion` and `zustand` are installed but the access screen's motion is
plain CSS (`src/access/access.css`). The frontend lives in
`new bloomwatch/frontend/`; its production build (`frontend/dist`, versioned) is
served at `/` by the root `main.py` launcher via `backend/app/main.py` with an
SPA catch-all. Full manifest in `SKILLS-Y-REQUIREMENTS.txt`.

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
- Each phase closes only with the full suite green (`backend/.venv/Scripts/pytest`;
  currently **106 passing**). Day-to-day, only the tests touching the change are
  run, not the whole suite.
- Accounts (Phase 8.1): farmer login/register gated before the dashboard.
  Passwords are Argon2id-hashed (never reversible); email and phone are AES-256-GCM
  encrypted at rest. Persistence routes through `DB_MODE=auto` — Supabase when
  reachable and keyed with a service_role key, transparently falling back to a
  local JSON store (the "offline emergency" mode) otherwise. Email verification
  (6-digit code + link) goes out over real SMTP.
- API surface: `GET /api/health` (with `persistence`), `GET /api/providers`,
  `POST /api/telemetry` (+ config and latest-per-zone), SCADA
  (`/api/predios/{id}/scada|kpis`, `/api/zonas/{codigo}/detalle`, `/api/alertas`,
  `POST /api/alertas/{id}/reconocer`), Intelligence
  (`/api/zonas/{codigo}/prediccion|recomendacion`,
  `/api/predios/{id}/recomendaciones`, `POST /api/recomendaciones/{id}/aprobar`),
  dashboard support (`/api/predios/{id}/historial|prediccion`,
  `/api/recomendaciones/{descartar,historial}`, `/api/automatizacion`,
  `/api/configuracion`, `/api/terrenos`), crop map
  (`GET /api/mapa/zonas-verdes`), and Access
  (`POST /api/access/{register,verify,verify-link,resend,login,logout}`,
  `GET /api/access/{me,empresas}`).
- The provider↔repository gap is closed: `scada_service` merges the repository's
  sensor readings (`fuente="sensor"`, from `telemetry_service.ingest`) over the
  provider's synthetic readings per zone, so simulator telemetry moves the grid.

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
- The access screen (`frontend/src/access/`) extends this into its own layered
  system (Phase 8.2): a drawn field backdrop behind glass panels, the official
  logo as monochrome SVG, and an animated per-phrase SVG vignette — all motion in
  `src/access/access.css`, all of it frozen under `prefers-reduced-motion`.

## Evidence on Hand

- Reference mockups (static HTML, gitignored):
  `new bloomwatch/.superpowers/brainstorm/6766-1788714948/content/dashboard-v2.html`
  (dashboard bento, current lead), `dashboard-hibrido.html`, and
  `visual-direction.html` (three token sets; the default `:root` is the chosen
  "Híbrido técnico" one).
- Deterministic demo data: `scripts/seed_demo.py` +
  `backend/app/providers/_demo_world.py`, calibrated to a realistic SCADA grid
  distribution — **14 óptimo / 7 atención / 3 crítico** across 24 zones (A1..F4)
  of an **84 ha tobacco demo farm** in the Cibao (Villa González), with 30 days of
  synthetic history and a fixed seed. `DEMO_FREEZE_CLOCK` pins the analysis clock
  so a frozen demo renders identically every run.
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
