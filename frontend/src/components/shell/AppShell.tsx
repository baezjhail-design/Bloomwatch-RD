/**
 * Purpose: App frame — fixed sidebar rail + main column (topbar over a scrolling
 *          content area). Every screen renders into the <Outlet> here.
 * Inputs:  Routed children via <Outlet>.
 * Outputs: The full-viewport layout grid.
 */
import { Outlet } from 'react-router-dom'

import { DemoBanner } from './DemoBanner'
import { Sidebar } from './Sidebar'
import { Topbar } from './Topbar'

export function AppShell() {
  return (
    <div className="grid h-full grid-cols-[240px_1fr] max-[900px]:grid-cols-1">
      <div className="max-[900px]:hidden">
        <Sidebar />
      </div>
      <div className="flex min-w-0 flex-col">
        <Topbar />
        <DemoBanner />
        <main className="min-h-0 flex-1 overflow-y-auto px-6 py-5 pb-16">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
