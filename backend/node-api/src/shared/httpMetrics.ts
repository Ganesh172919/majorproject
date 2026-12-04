const counts: Record<string, number> = {}
const routes = new Map<string, { count: number; samples: number[] }>()
let inflight = 0
let busy = 0
export function beginRequest() { inflight += 1 }
export function endRequest(route: string, status: number, latency: number, isBusy: boolean) {
  inflight -= 1
  counts[status] = (counts[status] ?? 0) + 1
  if (isBusy) busy += 1
  if (!routes.has(route) && routes.size >= 256) route = '[other]'
  let entry = routes.get(route)
  if (!entry) { entry = { count: 0, samples: [] }; routes.set(route, entry) }
  entry.count += 1
  if (entry.samples.length < 512) entry.samples.push(latency)
  else { const slot = Math.floor(Math.random() * entry.count); if (slot < 512) entry.samples[slot] = latency }
}
export function httpMetrics() {
  return { http_status_counts: { ...counts }, requests_inflight: inflight, rate_limited: counts[429] ?? 0, busy,
    routes: Object.fromEntries([...routes].map(([route, entry]) => {
      const samples = [...entry.samples].sort((a, b) => a - b)
      const percentile = (q: number) => samples.length ? Number(samples[Math.floor((samples.length - 1) * q)].toFixed(2)) : null
      return [route, { requests: entry.count, sample_count: samples.length, p50_ms: percentile(.5), p95_ms: percentile(.95), p99_ms: percentile(.99) }]
    })),
  }
}
