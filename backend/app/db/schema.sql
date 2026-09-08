-- ===========================================================================
-- Bloom Watch RD 2.0 - Supabase (PostgreSQL) schema
--
-- Purpose : Persistent store for the domain model. Farm geometry, the two
--           independent data feeds (remote readings, operational events) and the
--           analysis outputs (zone state, alerts, recommendations).
-- Usage   : Paste into the Supabase SQL editor and run. Idempotent: every
--           statement uses IF NOT EXISTS, so re-running is safe.
-- Mirrors : backend/app/models/*.py
-- ===========================================================================

-- ---------------------------------------------------------------------------
-- Geometry
-- ---------------------------------------------------------------------------

create table if not exists predio (
    id             text primary key,
    nombre         text not null,
    lat            double precision not null check (lat between -90 and 90),
    lon            double precision not null check (lon between -180 and 180),
    superficie_ha  double precision not null check (superficie_ha > 0),
    cultivo        text not null,
    fecha_siembra  date not null,
    creado_en      timestamptz not null default now()
);
comment on table predio is
    'Agricultural farm monitored by Bloom Watch. One row per client site. lat/lon is the farm centroid.';

create table if not exists zona (
    id             text primary key,
    predio_id      text not null references predio(id) on delete cascade,
    codigo         text not null,
    fila           integer not null check (fila >= 0),
    columna        integer not null check (columna >= 0),
    poligono       jsonb not null,
    superficie_ha  double precision not null check (superficie_ha > 0),
    creado_en      timestamptz not null default now(),
    unique (predio_id, codigo)
);
comment on table zona is
    'Grid cell of a predio (e.g. "B2"). poligono is a JSON array of {lat,lon} points drawn on the Leaflet map. Every feed and every result attaches to a zona.';
create index if not exists idx_zona_predio on zona (predio_id);

-- ---------------------------------------------------------------------------
-- Feed (a): remote readings - what the crop looks like
-- ---------------------------------------------------------------------------

create table if not exists lectura_remota (
    id                 text primary key,
    zona_id            text not null references zona(id) on delete cascade,
    "timestamp"        timestamptz not null,
    ndvi               double precision check (ndvi between -1 and 1),
    humedad_suelo_pct  double precision not null check (humedad_suelo_pct between 0 and 100),
    temperatura_c      double precision not null,
    fuente             text not null check (fuente in ('satelital', 'sensor', 'demo'))
);
comment on table lectura_remota is
    'Feed (a): satellite / sensor crop-state indices per zone. ndvi is null for ground sensors (fuente=''sensor'') that do not measure it. Read-only input for Bloom Watch; never written back to any external system.';
create index if not exists idx_lectura_remota_zona_ts
    on lectura_remota (zona_id, "timestamp" desc);

-- ---------------------------------------------------------------------------
-- Feed (b): operational events - what the external irrigation system did
-- ---------------------------------------------------------------------------

create table if not exists evento_operativo (
    id          text primary key,
    zona_id     text not null references zona(id) on delete cascade,
    "timestamp" timestamptz not null,
    tipo        text not null check (tipo in ('riego', 'fertilizacion', 'tratamiento')),
    dosis_l_m2  double precision not null check (dosis_l_m2 >= 0),
    nutrientes  jsonb,
    origen      text not null check (origen in ('sistema_externo', 'manual'))
);
comment on table evento_operativo is
    'Feed (b): actions the external irrigation system or an operator already applied to a zone. Bloom Watch records them, it does not command them.';
create index if not exists idx_evento_operativo_zona_ts
    on evento_operativo (zona_id, "timestamp" desc);

-- ---------------------------------------------------------------------------
-- Analysis outputs
-- ---------------------------------------------------------------------------

create table if not exists estado_zona (
    zona_id         text not null references zona(id) on delete cascade,
    "timestamp"     timestamptz not null,
    estado          text not null check (estado in ('optimo', 'atencion', 'critico')),
    score_salud     double precision not null check (score_salud between 0 and 100),
    factores_riesgo jsonb not null default '[]'::jsonb,
    primary key (zona_id, "timestamp")
);
comment on table estado_zona is
    'Analysis verdict for a zone at a point in time: health score plus the risk factors behind it.';
create index if not exists idx_estado_zona_zona_ts
    on estado_zona (zona_id, "timestamp" desc);

create table if not exists alerta (
    id         text primary key,
    zona_id    text not null references zona(id) on delete cascade,
    "timestamp" timestamptz not null,
    severidad  text not null check (severidad in ('atencion', 'critico')),
    mensaje    text not null,
    reconocida boolean not null default false
);
comment on table alerta is
    'Operator-facing warning raised from estado_zona. reconocida = the operator acknowledged it in the dashboard.';
create index if not exists idx_alerta_zona_ts
    on alerta (zona_id, "timestamp" desc);

create table if not exists recomendacion (
    id                           text primary key,
    zona_id                      text not null references zona(id) on delete cascade,
    "timestamp"                  timestamptz not null,
    accion                       text not null,
    justificacion                text not null,
    parametros                   jsonb not null default '{}'::jsonb,
    confianza                    double precision not null check (confianza between 0 and 1),
    requiere_confirmacion_humana boolean not null default true
        check (requiere_confirmacion_humana = true)
);
comment on table recomendacion is
    'Suggested action for a zone. requiere_confirmacion_humana is forced true at the database level: Bloom Watch recommends, a human professional authorizes.';
create index if not exists idx_recomendacion_zona_ts
    on recomendacion (zona_id, "timestamp" desc);

-- ---------------------------------------------------------------------------
-- Access (Phase 8.1): farmer accounts and their companies
-- ---------------------------------------------------------------------------

create table if not exists empresa (
    id         uuid primary key default gen_random_uuid(),
    nombre     text not null unique,
    creada_en  timestamptz not null default now()
);
comment on table empresa is
    'Agribusiness / farm company. A farmer account belongs to exactly one.';

create table if not exists agricultor (
    id               uuid primary key default gen_random_uuid(),
    nombre           text not null,
    email_hash       text not null unique,   -- HMAC of the lowercased e-mail (lookup)
    email_cifrado    text not null,          -- AES-256-GCM ciphertext
    telefono_cifrado text not null,          -- AES-256-GCM ciphertext
    password_hash    text not null,          -- Argon2id, never reversible
    rol              text not null check (rol in ('propietario', 'encargado', 'tecnico', 'operario')),
    empresa_id       uuid not null references empresa(id) on delete restrict,
    verificado       boolean not null default false,
    creada_en        timestamptz not null default now(),
    ultimo_acceso    timestamptz
);
comment on table agricultor is
    'Farmer / operator login. PII is encrypted at rest by the backend; the password is an Argon2id hash.';
create index if not exists idx_agricultor_empresa on agricultor (empresa_id);

-- RLS is enabled on every table. The trusted backend connects with the
-- service_role key and bypasses RLS; the public anon key has no policies, so it
-- can read nothing -- and persistence falls back to the local store.
alter table predio            enable row level security;
alter table zona              enable row level security;
alter table lectura_remota    enable row level security;
alter table evento_operativo  enable row level security;
alter table estado_zona       enable row level security;
alter table alerta            enable row level security;
alter table recomendacion     enable row level security;
alter table empresa           enable row level security;
alter table agricultor        enable row level security;
