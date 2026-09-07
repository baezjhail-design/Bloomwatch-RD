/**
 * Purpose: Dev-only screenshot helper for reviewing the dashboard build. Not
 *          part of the app bundle.
 * Inputs:  argv[2] = base URL (default http://localhost:5173), argv[3] = out dir.
 * Outputs: PNG captures of key routes at desktop and mobile widths.
 */
import { mkdirSync } from 'node:fs'

import { chromium } from 'playwright'

const base = process.argv[2] ?? 'http://localhost:5173'
const outDir = process.argv[3] ?? '.impeccable/review'
mkdirSync(outDir, { recursive: true })

// argv[4], comma-separated "name:path" pairs, overrides the default route set.
const routes = (process.argv[4]?.split(',').map((pair) => pair.split(':')) ?? [
  ['dashboard', '/'],
  ['scada', '/scada'],
]).map(([name, ...rest]) => [name, rest.join(':')])
const viewports = [
  ['desktop', 1440, 900],
  ['mobile', 390, 844],
]

const browser = await chromium.launch(
  process.env.PW_CHROME ? { executablePath: process.env.PW_CHROME } : {},
)
for (const [name, path] of routes) {
  for (const [vp, width, height] of viewports) {
    const page = await browser.newPage({ viewport: { width, height } })
    await page.goto(base + path, { waitUntil: 'domcontentloaded' })
    await page.waitForTimeout(1600)
    const file = `${outDir}/${name}-${vp}.png`
    await page.screenshot({ path: file, fullPage: vp === 'desktop' })
    console.log('wrote', file)
    await page.close()
  }
}
await browser.close()
