import { createHash } from 'node:crypto'
import { BusyError } from './concurrency.js'

export class AuthCache<T> {
  private entries = new Map<string, { value: T; expires: number }>()
  private pending = new Map<string, Promise<T | null>>()
  hits = 0
  misses = 0
  private generation = 0
  constructor(readonly ttlMs = 30_000, readonly maximum = 5000, private now = Date.now) {}
  key(cookie: string) { return createHash('sha256').update(cookie).digest('hex') }
  get size() { return this.entries.size }
  evict(cookie: string) { this.generation += 1; const key = this.key(cookie); this.entries.delete(key); this.pending.delete(key) }
  clear() { this.generation += 1; this.entries.clear(); this.pending.clear() }
  async resolve(cookie: string, loader: () => Promise<T | null>): Promise<T | null> {
    if (!cookie) return null
    const key = this.key(cookie)
    const entry = this.entries.get(key)
    if (entry && entry.expires > this.now()) {
      this.entries.delete(key); this.entries.set(key, entry); this.hits += 1
      return entry.value
    }
    this.entries.delete(key)
    const pending = this.pending.get(key)
    if (pending) { this.hits += 1; return pending }
    if (this.pending.size >= this.maximum) throw new BusyError()
    this.misses += 1
    const generation = this.generation
    const promise = loader().then(value => {
      if (value !== null && this.generation === generation) {
        this.entries.set(key, { value, expires: this.now() + this.ttlMs })
        while (this.entries.size > this.maximum) this.entries.delete(this.entries.keys().next().value!)
      }
      return value
    }).finally(() => { if (this.pending.get(key) === promise) this.pending.delete(key) })
    this.pending.set(key, promise)
    return promise
  }
}
