# Integración con el sistema de riego externo

> Documento de negociación técnica. Describe **exactamente** cómo Bloom Watch RD
> se conecta a un sistema de riego automático de terceros: qué datos consume, qué
> señales emite, qué contrato de API necesita del otro lado y qué **no** hace.

Bloom Watch RD es un **módulo de visibilidad**. Observa el cultivo, analiza,
predice y **recomienda**. No abre válvulas, no fija programaciones, no cambia
dosis y no decide sin un profesional humano que apruebe. La ejecución del riego
es, siempre, del sistema externo y de la persona a cargo.

---

## 1. Contexto del sistema

```mermaid
flowchart LR
    subgraph Campo
        ESP[Nodos ESP32<br/>humedad · temperatura · batería]
    end
    subgraph Remoto
        SAT[Proveedor de teledetección<br/>NDVI · humedad · temperatura]
    end
    subgraph Externo["Sistema de riego externo (tercero)"]
        RIEGO[Controlador de riego<br/>válvulas · bombas · programación]
        OPAPI[(API operativa<br/>del tercero)]
    end
    subgraph BW["Bloom Watch RD  (un proceso, un puerto)"]
        API[API FastAPI  /api]
        ENG[Motor de análisis + predicción]
        UI[Dashboard React  /]
    end

    ESP -->|POST /api/telemetry| API
    SAT -->|lecturas remotas| ENG
    OPAPI -->|eventos de riego / calendario| ENG
    API --- ENG
    ENG --> UI
    ENG -->|recomendación aprobada por un humano| OPAPI
    OPAPI --> RIEGO

    classDef ext fill:#f6e8c8,stroke:#a35c07;
    class Externo,RIEGO,OPAPI ext;
```

Bloom Watch nunca habla directo con el controlador de riego. Todo lo que sale de
Bloom Watch hacia el mundo del riego pasa por **un solo método** —
`OperationalDataProvider.send_recommendation()`— y sólo después de una aprobación
humana con nombre.

---

## 2. Qué datos consume Bloom Watch

| Fuente | Transporte | Contenido | Interfaz interna |
|---|---|---|---|
| **Nodos ESP32** (campo) | `POST /api/telemetry`, header `X-Device-Key` | `device_id`, `zona_codigo`, `timestamp`, `humedad_suelo_pct`, `temperatura_c`, `bateria_pct`, `rssi` | `telemetry_service` |
| **Teledetección** (satélite / API) | cliente saliente HTTPS | NDVI, humedad de suelo, temperatura por zona y fecha | `RemoteDataProvider` |
| **Sistema de riego externo** | cliente saliente HTTPS (a definir con el tercero) | eventos de riego y fertilización aplicados; calendario de riego programado | `OperationalDataProvider` |

### 2.1 Contrato que Bloom Watch necesita del sistema externo (entrada)

El tercero debe exponer, sobre HTTPS autenticado, lo siguiente. Los nombres son
ilustrativos; lo que importa es la forma.

```
GET  /eventos?zona_ids=A1,B2&desde=<iso8601>&hasta=<iso8601>
     -> 200  [
          {
            "id": "op-2026-0912-A1",
            "zona_id": "A1",
            "timestamp": "2026-09-12T05:00:00Z",
            "tipo": "riego" | "fertilizacion",
            "dosis_l_m2": 2.8,
            "nutrientes": { "N": 18, "P": 5, "K": 10 } | null,
            "origen": "sistema_externo"
          }, ...
        ]

GET  /zonas/{zona_id}/ultimo-riego
     -> 200  { ...un evento tipo "riego"... } | 204

GET  /riego-programado?desde=<iso8601>&hasta=<iso8601>
     -> 200  [ { "zona_id": "A1", "timestamp": "...", "dosis_l_m2": 2.5 }, ... ]
```

Requisitos:

- **Identidad de zona compartida.** Debe existir un mapa estable entre el
  identificador de zona del tercero y el código de grilla de Bloom Watch
  (`A1`..`F4`). Se acuerda una sola vez.
- **Tiempos en UTC, ISO-8601.**
- **Sólo lectura.** Bloom Watch nunca escribe en estos endpoints.
- **Idempotencia y paginación** para rangos largos (históricos de 30+ días).

---

## 3. Qué señal emite Bloom Watch

Una única señal saliente: **una recomendación ya aprobada por un profesional**.

```
POST /recomendaciones            (endpoint del tercero, a definir)
Body:
{
  "recomendacion_id": "rec-000123",
  "zona_id": "A1",
  "accion": "Elevar riego a 2.1 L/m² en las próximas 6 horas",
  "parametros": { "dosis_l_m2": 2.1, "ventana_horas": 6, "tipo": "ajuste_riego" },
  "confianza_modelo": 0.84,
  "aprobada_por": "Ing. Agr. Juan Pérez",
  "aprobada_en": "2026-09-15T14:03:11Z",
  "origen": "bloom-watch-rd",
  "naturaleza": "sugerencia"        // nunca es una orden
}

Respuesta esperada (acuse, no ejecución):
{
  "status": "received",
  "recomendacion_id": "rec-000123",
  "accion_ejecutada": false,
  "riego_disparado": false,
  "recibido_en": "2026-09-15T14:03:12Z"
}
```

El sistema externo **decide** si actúa. Bloom Watch registra el acuse y lo muestra
al operador ("señal recibida por el sistema externo · sin ejecución automática").
Si el tercero prefiere un webhook o una cola en vez de un `POST` síncrono, el
contrato es el mismo payload; cambia sólo el transporte.

### 3.1 Flujo de aprobación (el único camino hacia el sistema externo)

```mermaid
sequenceDiagram
    actor Pro as Profesional
    participant UI as Dashboard
    participant API as Bloom Watch API
    participant REC as recommendation_service
    participant OP as OperationalDataProvider
    participant EXT as Sistema de riego externo

    UI->>API: GET /api/predios/{id}/recomendaciones
    API-->>UI: recomendaciones (marcadas "sugerencia")
    Pro->>UI: "Aprobar y enviar al sistema de riego"
    UI->>Pro: diálogo de confirmación (pide nombre y cargo)
    Pro->>UI: confirma + nombre
    UI->>API: POST /api/recomendaciones/{id}/aprobar { aprobado_por }
    API->>REC: approve(id, aprobado_por)
    REC->>OP: send_recommendation(rec)
    OP->>EXT: POST /recomendaciones (payload de §3)
    EXT-->>OP: acuse { accion_ejecutada: false }
    OP-->>REC: acuse
    REC-->>API: { recomendacion, acuse }
    API-->>UI: muestra "entregada · sin ejecución automática"
```

Sin aprobación humana con nombre, `send_recommendation()` no se llama. No hay
ningún otro punto del código que contacte al sistema externo.

---

## 4. Qué NO hace Bloom Watch

- **No controla el riego.** No abre ni cierra válvulas, no arranca bombas.
- **No programa.** No modifica el calendario del sistema externo.
- **No cambia dosis** en el sistema externo.
- **No actúa sin un humano.** Toda recomendación exige la confirmación explícita
  de un profesional a cargo, cuyo nombre queda en la traza.
- **No requiere internet ni Supabase para una demo.** Con `DEMO_MODE=true` todo
  funciona con datos deterministas locales.

---

## 5. Autenticación

| Canal | Mecanismo |
|---|---|
| ESP32 → Bloom Watch | header `X-Device-Key` (una clave por flota o por dispositivo) |
| Bloom Watch → API del tercero | a acordar: **bearer token** de servicio o **mTLS**. Rotación de credenciales del lado del tercero. |
| Operador → Dashboard | autenticación humana: fase posterior (hoy la UI es de solo lectura salvo el paso de aprobación) |

Ningún secreto vive en el código. Las credenciales del tercero se cargan por
variables de entorno / `.env`, nunca se commitean.

---

## 6. Resumen para la contraparte

Lo que Bloom Watch pide al sistema de riego externo:

1. Un endpoint de **lectura** de eventos de riego/fertilización por zona y rango.
2. Un endpoint de **lectura** del calendario de riego programado.
3. Un endpoint (o webhook/cola) que **reciba y acuse** una recomendación
   aprobada, sin ejecutarla automáticamente.
4. Un **mapa de identidad de zonas** estable.
5. Credenciales de servicio (bearer o mTLS) y tiempos en UTC.

A cambio, el sistema externo obtiene visibilidad continua del estado del cultivo,
detección temprana de riesgo y recomendaciones de riego trazables — todas
sujetas a decisión humana.
