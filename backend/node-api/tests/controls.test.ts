import test from 'node:test'
import assert from 'node:assert/strict'
import { InflightGate, BusyError } from '../src/shared/concurrency.js'
import { AuthCache } from '../src/shared/authCache.js'
import { mkdtemp, writeFile, utimes, rm } from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import { metricsJson } from '../src/shared/metricsFiles.js'

test('in-flight leases remain bounded, FIFO and idempotent', async () => {
  const gate = new InflightGate(1, 100, 2)
  const first = await gate.acquire()
  const order: number[] = []
  const second = gate.acquire().then(release => { order.push(2); return release })
  const third = gate.acquire().then(release => { order.push(3); return release })
  await assert.rejects(gate.acquire(), BusyError)
  assert.equal(gate.active, 1); assert.equal(gate.queued, 2)
  first(); first()
  const releaseSecond = await second; assert.deepEqual(order, [2]); releaseSecond()
  const releaseThird = await third; releaseThird()
  assert.deepEqual(order, [2, 3]); assert.equal(gate.active, 0); assert.equal(gate.peak, 1)
})
test('expired queued work is removed without leaking a permit', async () => {
  const gate = new InflightGate(1, 15)
  const release = await gate.acquire()
  await assert.rejects(gate.acquire(), BusyError)
  assert.equal(gate.queued, 0); release()
  const again = await gate.acquire(); again(); assert.equal(gate.active, 0)
})
test('auth cache coalesces, expires, evicts LRU and never caches failed authentication', async () => {
  let now = 0; let calls = 0
  const cache = new AuthCache<{ id: number }>(30, 2, () => now)
  const load = async () => { calls++; return { id: 1 } }
  await Promise.all(Array.from({ length: 50 }, () => cache.resolve('opaque-cookie-a', load)))
  assert.equal(calls, 1); assert.equal(cache.size, 1)
  await cache.resolve('b', load); await cache.resolve('a', load)
  assert.equal(cache.size, 2)
  now = 31; await cache.resolve('a', load); assert.equal(calls, 4)
  let failed = 0
  for (let n = 0; n < 2; n++) await cache.resolve('invalid', async () => { failed++; return null })
  assert.equal(failed, 2)
  for (let n = 0; n < 2; n++) await assert.rejects(cache.resolve('outage', async () => { throw Error('fixture outage') }))
})
test('logout eviction prevents an in-flight validation from repopulating the cache', async () => {
  const cache = new AuthCache<{ id: number }>()
  let complete!: (value: { id: number }) => void
  const pending = cache.resolve('cookie', () => new Promise(resolve => { complete = resolve }))
  cache.evict('cookie'); complete({ id: 1 }); await pending
  assert.equal(cache.size, 0)
  assert.equal(await cache.resolve('cookie', async () => null), null)
})
test('aggregate metrics are parsed/projected once and refreshed after the mtime polling interval', async () => {
  const directory = await mkdtemp(path.join(os.tmpdir(), 'hf-metrics-fixture-'))
  const file = path.join(directory, 'metrics.json')
  let now = 100_000; let projections = 0; const originalNow = Date.now
  Date.now = () => now
  try {
    await writeFile(file, JSON.stringify({ score: 1, records: ['private fixture row'] }))
    const project = (value: any) => { projections++; return { score: value.score } }
    assert.deepEqual(await metricsJson(file, project), { score: 1 })
    await writeFile(file, JSON.stringify({ score: 2, records: [] })); await utimes(file, new Date(1000), new Date(2000))
    assert.deepEqual(await metricsJson(file, project), { score: 1 }); assert.equal(projections, 1)
    now += 10_001
    assert.deepEqual(await metricsJson(file, project), { score: 2 }); assert.equal(projections, 2)
  } finally {
    Date.now = originalNow
    if (path.dirname(path.resolve(directory)) !== path.resolve(os.tmpdir()) || !path.basename(directory).startsWith('hf-metrics-fixture-')) throw Error('Unsafe fixture cleanup target')
    await rm(directory, { recursive: true })
  }
})
