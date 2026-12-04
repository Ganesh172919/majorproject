import { useEffect, useState } from 'react'
import { apiFetch } from './api'

export interface PrivacyNotice { version: string; retention_days: number; security_log_days: number; grievance_contact_email: string | null; notice_approved: boolean }
export interface ConsentValues { consent_account: boolean; consent_cloud: boolean; adult_confirmed: boolean; notice_version: string }
export const emptyConsent: ConsentValues = { consent_account: false, consent_cloud: false, adult_confirmed: false, notice_version: '' }
export function usePrivacyNotice() {
  const [notice, setNotice] = useState<PrivacyNotice | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    void apiFetch('/api/privacy/notice', { signal: controller.signal }).then(async response => {
      if (response.ok) setNotice(await response.json())
    }).catch(() => undefined)
    return () => controller.abort()
  }, [])
  return notice
}
