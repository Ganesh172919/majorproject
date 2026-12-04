import { useEffect, useState } from 'react'

export function RateLimitNotice() {
  const [until, setUntil] = useState(0)
  const [now, setNow] = useState(Date.now())
  useEffect(() => {
    const update = (event: Event) => { setUntil((event as CustomEvent<number>).detail); setNow(Date.now()) }
    window.addEventListener('api-rate-limit', update)
    return () => window.removeEventListener('api-rate-limit', update)
  }, [])
  useEffect(() => {
    if (until <= Date.now()) return
    const timer = window.setInterval(() => { setNow(Date.now()); if (Date.now() >= until) window.clearInterval(timer) }, 1000)
    return () => window.clearInterval(timer)
  }, [until])
  const seconds = Math.max(0, Math.ceil((until - now) / 1000))
  return seconds > 0 ? <p className="notice notice-info" role="status">Request limit reached. You can retry in {seconds} seconds.</p> : null
}
