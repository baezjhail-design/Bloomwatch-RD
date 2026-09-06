/**
 * Purpose: Browser entry point. Mounts <App> into #root.
 * Inputs:  index.html (#root); ./index.css design-token layer.
 * Outputs: The running React tree.
 */
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { App } from './app/App'
import './index.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
