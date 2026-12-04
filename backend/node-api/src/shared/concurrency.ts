export class BusyError extends Error {
  readonly status = 503
  readonly error_code = 'BUSY'
  constructor() { super('The local service is busy. Retry shortly.') }
}

type Waiter = { resolve: (release: () => void) => void; reject: (error: Error) => void; timer: ReturnType<typeof setTimeout> }

export class InflightGate {
  active = 0
  peak = 0
  private queue: Waiter[] = []
  constructor(readonly limit: number, readonly waitMs = 5000, readonly queueLimit = 200) {
    if (!Number.isInteger(limit) || limit < 1) throw new Error('In-flight limits must be positive integers')
  }
  get queued() { return this.queue.length }
  private lease(): () => void {
    this.active += 1
    this.peak = Math.max(this.peak, this.active)
    let released = false
    return () => {
      if (released) return
      released = true
      this.active -= 1
      const next = this.queue.shift()
      if (next) { clearTimeout(next.timer); next.resolve(this.lease()) }
    }
  }
  acquire(waitMs = this.waitMs): Promise<() => void> {
    if (this.active < this.limit) return Promise.resolve(this.lease())
    if (this.queue.length >= this.queueLimit || waitMs <= 0) return Promise.reject(new BusyError())
    return new Promise((resolve, reject) => {
      const waiter: Waiter = { resolve, reject, timer: setTimeout(() => {
        const index = this.queue.indexOf(waiter)
        if (index >= 0) this.queue.splice(index, 1)
        reject(new BusyError())
      }, Math.min(waitMs, this.waitMs)) }
      this.queue.push(waiter)
    })
  }
}
