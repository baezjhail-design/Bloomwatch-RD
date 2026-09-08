/**
 * Purpose: End-to-end check of the Phase 8.1 access flow + the crop map, against
 *          a running `python main.py`. Registers a fresh farmer, reads the code
 *          from the local SMTP sink's captured .eml, verifies, lands on the
 *          dashboard, opens the crop map, then logs out. Screenshots each step
 *          to docs/screenshots/.
 * Inputs:  argv[2] = base URL (default http://localhost:8000);
 *          argv[3] = sink mail dir (default ../../../<scratchpad>/mail is not
 *                    known here, so it must be passed).
 * Outputs: PNGs in docs/screenshots/; exit 0 on pass, 1 on failure.
 */
import { mkdirSync, readdirSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { chromium } from 'playwright'

const base = process.argv[2] ?? 'http://localhost:8000'
const mailDir = process.argv[3]
if (!mailDir) {
  console.error('uso: node e2e-access.mjs <baseUrl> <sinkMailDir>')
  process.exit(2)
}
const OUT = resolve(dirname(fileURLToPath(import.meta.url)), '../../docs/screenshots')
mkdirSync(OUT, { recursive: true })

const stamp = Date.now()
const email = `agri.${stamp}@fincademo.do`
const password = 'cibao-tabaco-2026'

function latestCodeFor(addr) {
  const files = readdirSync(mailDir)
    .filter((f) => f.endsWith('.eml'))
    .map((f) => join(mailDir, f))
    .sort()
  for (const f of files.reverse()) {
    const raw = readFileSync(f, 'latin1')
    if (!raw.includes(addr)) continue
    const m = raw.match(/es:\s*([0-9]{6})/)
    if (m) return m[1]
  }
  return null
}

const errors = []
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
page.on('console', (m) => {
  if (m.type() === 'error') errors.push(`console.error: ${m.text()}`)
})
page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`))

async function shot(name) {
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: true })
  console.log('  shot', name)
}
function assert(cond, msg) {
  if (!cond) throw new Error(`ASSERT FAILED: ${msg}`)
  console.log('  ok  ', msg)
}

try {
  // 1. Access screen shows before the dashboard
  await page.goto(base + '/', { waitUntil: 'domcontentloaded' })
  await page.getByText('Ingresá a tu panel').waitFor({ timeout: 15000 })
  assert(await page.getByText('BLOOM WATCH RD').first().isVisible(), 'blueprint panel renders')
  assert(!(await page.getByText('Salud general', { exact: false }).isVisible().catch(() => false)),
    'dashboard is NOT reachable before login')
  await shot('12-access-login')

  // 2. Register
  await page.getByRole('button', { name: 'Creá una' }).click()
  await page.getByText('Creá tu cuenta').waitFor()
  const L = (name) => page.getByLabel(name, { exact: true })
  await L('Nombre del empleado / empresario').fill('Agricultor E2E')
  await L('Teléfono').fill('+1 809 555 0100')
  await L('Correo electrónico').fill(email)
  await L('Rol en la empresa').selectOption('propietario')
  await L('Empresa').selectOption({ label: '+ Agregar empresa nueva' })
  await L('Nueva empresa').fill(`Finca E2E ${stamp}`)
  await L('Contraseña').fill(password)
  await L('Confirmar contraseña').fill(password)
  await shot('13-access-register')
  await page.getByRole('button', { name: 'Crear cuenta' }).click()

  // 3. Verify
  await page.getByText('Confirmá tu correo').waitFor({ timeout: 10000 })
  await shot('14-access-verify')
  let code = null
  for (let i = 0; i < 20 && !code; i++) {
    code = latestCodeFor(email)
    if (!code) await page.waitForTimeout(400)
  }
  assert(!!code, `verification code captured from e-mail (${code})`)
  await page.getByLabel('Código de verificación', { exact: true }).fill(code)
  await page.getByRole('button', { name: 'Verificar y entrar' }).click()

  // 4. Dashboard
  await page.getByText('SALUD GENERAL DEL PREDIO').waitFor({ timeout: 15000 })
  await page.getByText('84.0 ha').first().waitFor({ timeout: 20000 })
  assert(true, 'dashboard loads with data after verification')
  await shot('15-dashboard-after-login')

  // 5. Crop map
  await page.goto(base + '/mapa', { waitUntil: 'domcontentloaded' })
  await page.getByText('Mapa de cultivos').first().waitFor({ timeout: 10000 })
  await page.waitForTimeout(2500)
  assert(await page.getByText('Zona seleccionada').isVisible(), 'crop map side panel renders')
  await shot('16-mapa-cultivos')

  // 6. Log out
  await page.goto(base + '/', { waitUntil: 'domcontentloaded' })
  await page.waitForTimeout(1200)
  await page.getByRole('button', { name: 'Cuenta' }).click()
  await page.getByRole('button', { name: 'Cerrar sesión' }).click()
  await page.getByText('Ingresá a tu panel').waitFor({ timeout: 8000 })
  assert(true, 'logout returns to the access screen')

  if (errors.length) throw new Error(`console/page errors:\n  - ${errors.join('\n  - ')}`)
  console.log('\nPASS — access flow + crop map verified')
  await browser.close()
  process.exit(0)
} catch (err) {
  console.error(`\nFAIL — ${err.message}`)
  await page.screenshot({ path: `${OUT}/_access_failure.png`, fullPage: true }).catch(() => {})
  await browser.close()
  process.exit(1)
}
