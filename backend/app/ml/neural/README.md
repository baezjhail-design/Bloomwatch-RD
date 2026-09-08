# Plan de migración a red neuronal (TensorFlow) — NO implementado

> Este directorio está reservado. Hoy la capa predictiva usa modelos lineales
> (Ridge / LogisticRegression de scikit-learn), que son suficientes para el
> piloto y **defendibles frente a un comprador**: rápidos, interpretables, sin
> GPU, sin riesgo de sobreajuste con pocos datos. Esta nota documenta cuándo y
> cómo se pasaría a una red neuronal, para que la decisión sea informada y la
> migración sea sustitución, no reescritura.

## Cuándo conviene migrar

- Cuando haya **≥ 6 meses de telemetría real** de varias fincas (miles de
  series por zona, muestreo sub-diario), no datos sintéticos.
- Cuando el error del modelo lineal a 24 h deje de bajar al agregar features.
- Cuando se necesiten horizontes largos (7–14 días) con dinámica no lineal
  (retención de suelo, fenología del cultivo) que la regresión lineal no captura.

## Arquitectura propuesta: LSTM para las series temporales

```
Entrada:  ventana de las últimas 48–72 lecturas por zona (paso ~1–3 h)
          features por paso: humedad_suelo_pct, temperatura_c, ndvi,
          horas_desde_riego, dosis_ultimo_riego, hora_del_día (sin/cos),
          día_del_año (sin/cos), lluvia_mm (si hay estación)

Modelo:   Input (T, F)
          -> Masking (padding de series cortas)
          -> LSTM(64, return_sequences=True)
          -> LSTM(32)
          -> Dense(16, relu)
          -> dos cabezas:
             a) Dense(3)  -> humedad a 6/12/24 h        (regresión)
             b) Dense(1, sigmoid) -> P(crítico en 48 h)  (clasificación)

Incertidumbre: MC-Dropout (dropout activo en inferencia, ~30 pasadas) para
               obtener media y desvío -> se mantiene el contrato actual de
               "intervalo, nunca número pelado".
```

Para el `score_salud` a 3/7 días: segunda LSTM más chica sobre la serie de
`score` reconstruida, o una cabeza extra en el mismo modelo con horizonte diario.

## Features y preprocesamiento

- Normalización por feature (media/desvío guardados junto al modelo).
- Imputación de huecos por interpolación temporal + flag de "dato imputado".
- Aumento de datos: ventanas deslizantes con solapamiento; jitter de ruido
  gaussiano calibrado al ruido real del sensor.
- Split temporal (no aleatorio): train = primeros 70 % del tiempo, val = 15 %,
  test = 15 % final, para no filtrar el futuro.

## Estrategia de entrenamiento

- Pérdida: `Huber` para las cabezas de regresión (robusta a outliers de sensor)
  + `binary_crossentropy` para la de riesgo, ponderadas.
- `class_weight` en la cabeza de riesgo (los eventos críticos son minoría).
- Early stopping sobre la pérdida de validación; `ReduceLROnPlateau`.
- Reentrenamiento programado (semanal o mensual) desde `scripts/train_models.py`,
  que serializaría a `app/ml/artifacts/` un `SavedModel` de TensorFlow además
  del scaler. La API sigue cargando "el artefacto" sin cambios de contrato.
- Validación de negocio antes de promover: el modelo nuevo tiene que mejorar el
  MAE a 24 h **y** no empeorar el recall de eventos críticos en el set de test.

## Cómo entra sin reescribir

`app/ml/forecast.py` y `app/ml/risk.py` exponen funciones puras
(`forecast_humedad`, `forecast_score`, `predict_risk_critico_48h`). La versión
LSTM implementa exactamente esas firmas y devuelve los mismos modelos
(`Interval`, dict de riesgo). El resto del backend (`recommendation_service`, los
routers) no se toca. El fallback heurístico de `risk.py` se mantiene como red de
seguridad si el artefacto no carga.
