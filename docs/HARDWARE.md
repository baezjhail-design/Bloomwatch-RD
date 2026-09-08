# Transporte en campo — opciones de hardware

> **Estado: documento de decisión, sin implementar.** Bloom Watch recibe la
> telemetría por HTTP (`POST /api/telemetry`). Cómo llega ese POST desde el
> sensor hasta un punto con internet es una decisión de infraestructura de la
> empresa que adopta el sistema, no de Bloom Watch. Este documento compara las
> tres opciones realistas para que esa decisión sea informada.

## El problema

Un cultivo puede tener decenas de hectáreas, sin electricidad ni WiFi en la
mayor parte del terreno, y personal de campo no técnico. El dispositivo de campo
(ESP32 + sensores de humedad de suelo y temperatura) tiene que:

1. medir cada X minutos,
2. entregar la medición al backend,
3. durar semanas o meses con una batería o un panel solar chico,
4. sobrevivir a que se caiga la señal sin perder datos.

## Opciones

### 1. WiFi directo (ESP32 → router → internet)

El ESP32 se asocia a un access point y hace el `POST` HTTPS él mismo.

- **Cuándo conviene:** invernaderos, viveros, parcelas chicas o fincas con WiFi
  que ya cubre el área de siembra. Es la ruta de menor fricción: no hay
  gateway intermedio, el firmware es el más simple, y el `POST` es exactamente
  el que ya expone el backend.
- **Límite real:** el alcance útil de WiFi 2.4 GHz al aire libre con antena de
  ESP32 es de ~30–80 m a un AP común. Con antena direccional y línea de vista se
  llega a algunos cientos de metros, pero deja de ser "plug and play".

### 2. ESP-NOW (malla ESP32 ↔ ESP32, un nodo hace de puente)

Protocolo peer-to-peer de Espressif sobre 2.4 GHz, sin AP. Los nodos de sensor
mandan la lectura a un nodo "puente" que sí tiene WiFi o celular y reenvía al
backend.

- **Cuándo conviene:** fincas medianas donde hay un punto con conectividad
  (casa, galpón, oficina) y los sensores están a algunos cientos de metros de
  ese punto, repartidos. Barato porque todo es ESP32.
- **Límite real:** alcance por salto ~200–400 m con línea de vista, bastante
  menos entre vegetación densa. Escala por saltos, pero cada salto agrega
  latencia y un punto de falla. No hay ACK de aplicación gratis: hay que
  implementarlo.

### 3. LoRa / LoRaWAN (sensor → gateway LoRa → internet)

Radio sub-GHz de largo alcance y bajo consumo. Los sensores hablan LoRa con uno
o pocos gateways; el gateway hace de puente a internet y entrega el `POST`.

- **Cuándo conviene:** fincas grandes o dispersas, terreno con obstáculos,
  cuando querés cubrir todo con 1–2 gateways y que cada sensor dure meses con
  una pila. Es el estándar de facto en agricultura de precisión.
- **Límite real:** ancho de banda muy chico (payloads de decenas de bytes,
  pocos mensajes por hora si se respeta el duty cycle). Hay que comprimir la
  telemetría y aceptar baja frecuencia de muestreo. El gateway y el stack
  (ChirpStack, TTN, etc.) son costo y complejidad extra de puesta en marcha.

## Tabla comparativa

| Criterio | WiFi directo | ESP-NOW | LoRa / LoRaWAN |
|---|---|---|---|
| Alcance típico | 30–80 m al AP | 200–400 m por salto | 2–15 km (rural, línea de vista) |
| Consumo del nodo | Alto (WiFi + TLS por envío) | Medio | Muy bajo |
| Ancho de banda | Alto | Medio | Muy bajo (payloads mínimos) |
| Costo por nodo | Bajo (solo ESP32) | Bajo (solo ESP32) | Medio (ESP32 + módulo LoRa) |
| Costo de infraestructura | Nulo si ya hay WiFi | Nulo (un ESP32 hace de puente) | Alto (gateway + servidor de red) |
| Complejidad de firmware | Baja | Media (malla + ACK propio) | Media/Alta (LoRaWAN, join, ADR) |
| Entrega al backend | El nodo hace el `POST` | El puente hace el `POST` | El gateway hace el `POST` |
| Mejor caso de uso | Invernadero / parcela con WiFi | Finca mediana con un punto conectado | Finca grande o dispersa, larga autonomía |

## Recomendación por defecto (revisable)

- **Demo y piloto chico:** WiFi directo. Es lo que el backend ya espera y no
  necesita nada más.
- **Despliegue productivo en campo abierto:** LoRa con 1–2 gateways que hagan de
  puente HTTP, y muestreo cada 15–30 min. ESP-NOW queda como opción intermedia
  barata cuando hay un punto con conectividad cerca de los sensores.

En los tres casos el contrato con Bloom Watch no cambia: alguien hace
`POST /api/telemetry` con el header `X-Device-Key`. El buffer local en el
dispositivo (guardar lecturas cuando no hay señal y reenviarlas después) es
responsabilidad del firmware, no del backend.
