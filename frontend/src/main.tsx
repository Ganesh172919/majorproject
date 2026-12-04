import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource/noto-sans/latin-400.css'
import '@fontsource/noto-sans/latin-600.css'
import '@fontsource/noto-sans/latin-700.css'
import './styles.css'
import { App } from './App'
import { PlatformProvider } from './lib/platform'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <PlatformProvider><App /></PlatformProvider>
  </StrictMode>,
)
