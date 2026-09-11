/**
 * Purpose: Application root — query provider, router, and the route table that
 *          binds every nav entry to its screen inside the app shell.
 * Inputs:  none.
 * Outputs: The <App> React element mounted by main.tsx.
 */
import { QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import { AccessGate } from '@/access/AccessGate'
import { AppShell } from '@/components/shell/AppShell'
import { AutomationPage } from '@/features/automation/AutomationPage'
import { DashboardPage } from '@/features/dashboard/DashboardPage'
import { HistoryPage } from '@/features/history/HistoryPage'
import { CropMapPage } from '@/features/cropmap/CropMapPage'
import { MonitoreoPage } from '@/features/monitoreo/MonitoreoPage'
import { PredictionPage } from '@/features/prediction/PredictionPage'
import { RecommendationsPage } from '@/features/recommendations/RecommendationsPage'
import { RiskPage } from '@/features/riesgo/RiskPage'
import { ScadaPage } from '@/features/scada/ScadaPage'
import { SettingsPage } from '@/features/settings/SettingsPage'

import { queryClient } from './queryClient'

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AccessGate>
        <BrowserRouter>
          <Routes>
            <Route element={<AppShell />}>
              <Route index element={<DashboardPage />} />
              <Route path="scada" element={<ScadaPage />} />
              <Route path="mapa" element={<CropMapPage />} />
              <Route path="satelital" element={<Navigate to="/mapa" replace />} />
              <Route path="historial" element={<HistoryPage />} />
              <Route path="recomendaciones" element={<RecommendationsPage />} />
              <Route path="prediccion" element={<PredictionPage />} />
              <Route path="riesgos" element={<RiskPage />} />
              <Route path="monitoreo" element={<MonitoreoPage />} />
              <Route path="automatizacion" element={<AutomationPage />} />
              <Route path="configuracion" element={<SettingsPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AccessGate>
    </QueryClientProvider>
  )
}
