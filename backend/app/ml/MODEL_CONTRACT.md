# Contrato de modelos — Bloom Watch RD

Cómo enchufar un modelo entrenado para **riesgo**, **recomendaciones** o
**alertas** sin tocar el código de servicio. Mientras no haya artefacto, cada
consumidor usa su heurística transparente y la API nunca falla.

## Dónde va el artefacto

```
backend/app/ml/artifacts/
  risk_critico_48h.joblib          # kind = "risk"          (probabilidad de 'crítico' a 48 h)
  recomendacion_riego.joblib       # kind = "recomendacion" (acción / dosis / ventana sugerida)
  alerta_calidad_cultivo.joblib    # kind = "alerta"        (severidad de alerta por calidad/vida del cultivo)
```

`app/ml/model_bundle.py` los descubre por nombre. `get_model(kind)` devuelve un
`ModelBundle` o `None`.

## Forma del `.joblib`

Un dict serializado con `joblib.dump(...)`:

```python
{
    "model": <estimador sklearn ya entrenado>,   # requiere .predict_proba o .predict
    "feature_names": [ ... ],                     # orden EXACTO de las columnas
    "modelo": "logreg-critico-48h-v2",            # etiqueta legible (se muestra en la UI)
    "version": "2",
    "trained_at": "2026-09-20T12:00:00Z",
    "accuracy": 0.87,                             # métrica de validación (opcional)
    # cualquier otra clave queda en bundle.metadata
}
```

## Features disponibles

El vector se arma en **un solo lugar**: `app/ml/features.py` →
`build_features(...)`. Fusiona los dos streams que va a consumir el modelo:

| origen   | claves |
|----------|--------|
| **ESP32 (campo)** | `humedad_esp32`, `temperatura_esp32`, `dias_desde_esp32` |
| **Satélite / dato digital de zona** | `humedad_actual`, `temperatura_c`, `ndvi`, `horas_desde_riego`, `dosis_ultimo_riego`, `riegos_ventana` |
| **Derivadas** | `pendiente_humedad_h`, `ndvi_tendencia_d`, `score_actual`, `banda_humedad_min`, `banda_humedad_max` |

`feature_names` en el artefacto es cualquier **subconjunto ordenado** de esas
claves. `build_features` siempre devuelve todas; el modelo toma las que declaró.

## Entrenamiento

`scripts/train_models.py` entrena y serializa. Debe:

1. construir el dataset con las mismas features de `build_features` (mismo nombre,
   misma unidad, mismo orden que va a guardar en `feature_names`);
2. `joblib.dump({...}, "backend/app/ml/artifacts/<nombre>.joblib")` con la forma
   de arriba.

Tras dejar un artefacto nuevo, reiniciar el proceso (o llamar
`model_bundle.reload()`); `GET /api/health` y la pantalla de Configuración
muestran qué modelos están cargados.

## Garantía

Los modelos **solo puntúan**. Ninguna predicción dispara riego ni ninguna acción
de campo: eso sigue pasando únicamente por el paso de aprobación humana.
