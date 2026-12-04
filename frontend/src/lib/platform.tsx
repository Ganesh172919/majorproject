import { apiFetch as fetch } from "./api"
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'

export interface InputWarning {
  field: string; code: string; value_inr?: number; min_inr?: number; max_inr?: number;
  value?: number | string; min?: number | string; max?: number | string
}
export interface PlatformConfig {
  currency: 'INR'; inr_per_model_unit: number; portal_url: string; timezone: string;
  default_locale: string; supported_locales: string[]; demo_login_available: boolean;
  training_ranges: Record<string, { min_inr?: number; max_inr?: number; min?: number | string; max?: number | string }>
}
const Context = createContext<PlatformConfig | null>(null)
let cached: { at: number; value: PlatformConfig } | undefined
let pending: Promise<PlatformConfig> | undefined
export async function loadPlatformConfig(): Promise<PlatformConfig> {
  if (cached && Date.now() - cached.at < 300000) return cached.value
  if (!pending) pending = (async () => {
    const response = await fetch('/api/config', { credentials: 'same-origin', signal: AbortSignal.timeout(20000) })
    if (!response.ok) throw new Error('Service configuration is unavailable')
    const value = await response.json() as PlatformConfig
    if (value.currency !== 'INR' || !Number.isFinite(value.inr_per_model_unit) || value.inr_per_model_unit <= 0) throw new Error('Invalid service currency configuration')
    cached = { at: Date.now(), value }
    return value
  })().finally(() => { pending = undefined })
  return pending
}
export function PlatformProvider({ children }: { children: ReactNode }) {
  const [config, setConfig] = useState<PlatformConfig | null>(null)
  const [failed, setFailed] = useState(false)
  const retry = () => { setFailed(false); void loadPlatformConfig().then(setConfig).catch(() => setFailed(true)) }
  useEffect(retry, [])
  if (!config) return <main className="page-content" role="status"><p>{failed ? 'The service configuration is temporarily unavailable.' : 'Loading the research platform…'}</p>{failed && <button onClick={retry}>Retry</button>}</main>
  return <Context.Provider value={config}>{children}</Context.Provider>
}
export function usePlatformConfig() {
  const value = useContext(Context)
  if (!value) throw new Error('PlatformProvider is required')
  return value
}
