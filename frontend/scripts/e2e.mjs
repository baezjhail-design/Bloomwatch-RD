/**
 * Purpose: End-to-end smoke of the whole product against a running `python
 *          main.py` (frontend + API on one port). Walks every screen, exercises
 *          the approve-a-recommendation flow through its confirmation dialog,
 *          asserts the external-system acknowledgement says "received, not
 *          executed", and writes a screenshot per screen to docs/screenshots/.
 * Inputs:  argv[2] = base URL (default http://localhost:8000).
 * Outputs: PNGs in docs/screenshots/; exit 0 on pass, 1 on any failure or
 *          console error.
 */
import { mkdirSync, readdirSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { chromium } from 'playwright'

const base = process.argv[2] ?? 'http://localhost:8000'
const mailDir = process.argv[3] // local SMTP sink dir, for the auth prelude
const OUT = resolve(dirname(fileURLToPath(import.meta.url)), '../../docs/screenshots')
mkdirSync(OUT, { recursive: true })

// --- auth prelude: the access gate now stands in front of every screen ---
async function getSessionToken() {
  if (!mailDir) throw new Error('pasá el dir del SMTP sink como argv[3] para el login')
  const email = `walk.${Date.now()}@fincademo.do`
  const password = 'cibao-tabaco-2026'
  const reg = await fetch(`${base}/api/access/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      nombre: 'Walk E2E',
      telefono: '+1 809 555 0111',
      email,
      password,
      password_confirm: password,
      rol: 'propietario',
      empresa_nombre: `Walk ${Date.now()}`,
    }),
  })
  if (!reg.ok) throw new Error(`register ${reg.status}: ${await reg.text()}`)
  let code = null
  for (let i = 0; i < 25 && !code; i++) {
    await new Promise((r) => setTimeout(r, 300))
    const files = readdirSync(mailDir).filter((f) => f.endsWith('.eml')).sort().reverse()
    for (const f of files) {
      const raw = readFileSync(join(mailDir, f), 'latin1')
      if (raw.includes(email)) {
        const m = raw.match(/es:\s*([0-9]{6})/)
        if (m) code = m[1]
      }
      if (code) break
    }
  }
  if (!code) throw new Error('no llegó el código de verificación al sink')
  const ver = await fetch(`${base}/api/access/verify`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, codigo: code }),
  })
  if (!ver.ok) throw new Error(`verify ${ver.status}: ${await ver.text()}`)
  return (await ver.json()).token
}

const token = await getSessionToken()

const errors = []
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
await page.addInitScript((t) => {
  try {
    localStorage.setItem('bw.access.token', t)
  } catch {
    /* ignore */
  }
}, token)
page.on('console', (m) => {
  if (m.type() === 'error') errors.push(`console.error: ${m.text()}`)
})
page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`))

const shots = []
async function shot(name) {
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: true })
  shots.push(name)
  console.log('  shot', name)
}
async function open(path) {
  await page.goto(base + path, { waitUntil: 'domcontentloaded' })
  await page.waitForLoadState('networkidle').catch(() => {})
  await page.waitForTimeout(1500)
}
async function has(text) {
  return page.getByText(text, { exact: false }).first().isVisible().catch(() => false)
}
function assert(cond, msg) {
  if (!cond) throw new Error(`ASSERT FAILED: ${msg}`)
  console.log('  ok  ', msg)
}

try {
  // 1. Dashboard
  await open('/')
  assert(await has('84.0 ha'), 'dashboard shows the 84 ha tobacco predio')
  assert(await has('SALUD GENERAL DEL PREDIO'), 'dashboard health panel renders')
  await shot('01-dashboard')

  // 2. SCADA grid
  await open('/scada')
  const cells = page.locator('button[aria-pressed]')
  const cellCount = await cells.count()
  assert(cellCount === 24, `SCADA grid renders 24 zones (got ${cellCount})`)
  await shot('02-scada-grid')

  // 3. Zone detail
  await cells.first().click()
  await page.waitForTimeout(1000)
  assert(await has('Última lectura') || await has('NDVI') || await has('Humedad'), 'zone detail panel opens')
  await shot('03-zona-detalle')

  // 4. Satellite
  await open('/mapa')
  await shot('04-mapa-cultivos')

  // 5. History & trends
  await open('/historial')
  assert(await has('Rango y zonas'), 'history filters render')
  assert(!(await has('No hay lecturas en el rango elegido.')), 'history is not empty for the default (backend-anchored) range')
  await shot('05-historial')

  // 6. Recommendations -> approve flow
  await open('/recomendaciones')
  const approveBtn = page.getByRole('button', { name: 'Aprobar y enviar al sistema de riego' }).first()
  await approveBtn.waitFor({ timeout: 15000 })
  await shot('06-recomendaciones')

  await approveBtn.click()
  const dialog = page.getByRole('dialog')
  await dialog.waitFor({ timeout: 5000 })
  assert(await dialog.getByText('Aprobar y enviar al sistema de riego').isVisible(), 'confirmation dialog appears before any external call')
  await shot('07-aprobar-dialog')

  await dialog.getByPlaceholder('Nombre y cargo').fill('Ing. Agr. Demo Pérez')
  await dialog.getByRole('button', { name: 'Confirmar y enviar' }).click()

  await page.getByText('Entregada al sistema de riego externo').waitFor({ timeout: 10000 })
  const body = (await page.locator('body').innerText()).replace(/\s+/g, ' ')
  assert(/se[nñ]al recibida por el sistema externo/i.test(body), 'acuse: signal received by the external system')
  assert(/riego disparado = false/i.test(body), 'acuse: riego disparado = false (nothing executed)')
  assert(/acci[oó]n ejecutada = false/i.test(body), 'acuse: accion ejecutada = false')
  await shot('08-aprobacion-confirmada')

  // 7. Prediction & irrigation
  await open('/prediccion')
  await shot('09-prediccion')

  // 8. Automation
  await open('/automatizacion')
  assert(await has('tabaco'), 'automation lists the tabaco crop thresholds')
  await shot('10-automatizacion')

  // 9. Configuration
  await open('/configuracion')
  assert(await has('84.0 ha') || await has('tabaco') || await has('ESP32'), 'configuration shows the predio / fleet')
  await shot('11-configuracion')

  // deep-link refresh must not 404 (SPA fallback)
  await page.goto(base + '/configuracion', { waitUntil: 'domcontentloaded' })
  await page.waitForTimeout(800)
  assert(!(await has('Not Found')), 'deep-link refresh of /configuracion does not 404')

  if (errors.length) throw new Error(`console/page errors:\n  - ${errors.join('\n  - ')}`)

  console.log(`\nPASS - ${shots.length} screens captured to docs/screenshots/`)
  await browser.close()
  process.exit(0)
} catch (err) {
  console.error(`\nFAIL - ${err.message}`)
  await page.screenshot({ path: `${OUT}/_failure.png`, fullPage: true }).catch(() => {})
  await browser.close()
  process.exit(1)
}
