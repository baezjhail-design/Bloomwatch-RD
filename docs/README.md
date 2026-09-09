# Documentación — Bloom Watch RD 2.0

- [`HARDWARE.md`](HARDWARE.md) — contrato de cable del ESP32 y el header `X-Device-Key`.
- [`INTEGRACION.md`](INTEGRACION.md) — cómo Bloom Watch se conecta al sistema
  externo de riego: qué datos consume, qué señales emite, el contrato de API que
  hace falta, y lo que **no** hace. Con diagramas Mermaid.
- [`screenshots/`](screenshots/) — capturas por pantalla del flujo end-to-end
  (E2E de Playwright). `access-redesign-*.png` son el rediseño de la pantalla de
  acceso (Fase 8.2).
- `backend/app/ml/MODEL_CONTRACT.md` — forma del artefacto `.joblib` que espera el
  seam del modelo ML.

Las reglas duras del proyecto están en [`../CLAUDE.MD`](../CLAUDE.MD); la visión
de producto en [`../PRODUCT.md`](../PRODUCT.md); el arranque en
[`../README.md`](../README.md).
