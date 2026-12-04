import test from 'node:test'
import assert from 'node:assert/strict'
import { createServer } from 'node:http'
import { gzipSync } from 'node:zlib'
import { mkdtemp, access, rm, mkdir, writeFile } from 'node:fs/promises'
import path from 'node:path'
import os from 'node:os'

test('production boundary: static hosting, headers, limits, outage handling, queue cap and no fallback writes', async () => {
  const directory = await mkdtemp(path.join(os.tmpdir(), 'hf-gateway-fixture-'))
  const store = path.join(directory, 'must-not-be-written.json')
  const dist = path.join(directory, 'dist')
  await mkdir(path.join(dist, 'assets'), { recursive: true })
  await writeFile(path.join(dist, 'index.html'), '<html><script src="/assets/fixture.js"></script></html>')
  await writeFile(path.join(dist, 'assets/fixture.js'), 'console.log("fixture")')
  let accountDown = false; let held = false; let releaseModel: undefined | (() => void)
  let modelArrived: undefined | (() => void); let seenForwarded = ''; let seenRequestId = ''
  const revoked = new Set<string>()
  const stub = createServer(async (req, res) => {
    let raw = ''; for await (const data of req) raw += data
    res.setHeader('content-type', 'application/json')
    const cookie = String(req.headers.cookie ?? '')
    if (req.url === '/api/auth/me') {
      if (accountDown) { res.writeHead(503).end('{}'); return }
      const authenticated = cookie.includes('hf_session=fixture-') && !revoked.has(cookie)
      res.end(JSON.stringify({ authenticated, user: authenticated ? { id: cookie, username: cookie, full_name: 'Fixture', email: 'fixture@example.invalid', role: 'Test' } : null })); return
    }
    if (req.url === '/api/auth/logout') { revoked.add(cookie); res.end('{"success":true}'); return }
    if (req.url?.startsWith('/predict/')) {
      seenForwarded = String(req.headers['x-forwarded-for']); seenRequestId = String(req.headers['x-request-id'])
      if (held) { modelArrived?.(); await new Promise<void>(resolve => { releaseModel = resolve }) }
      res.end('{"model_name":"Fixture","fraud_score":0.1,"prediction":"Legitimate","feature_count":29}'); return
    }
    if (req.url === '/health/ready') { res.end('{"status":"ready"}'); return }
    if (req.url === '/api/health') { res.end('{"status":"online","database_connected":true}'); return }
    if (req.url === '/health') { res.end('{"status":"healthy"}'); return }
    if (req.url === '/api/chat') { res.end('{"responses":{"fixture":{"answer":"Local fixture"}},"saved_for_user":"fixture"}'); return }
    if (req.url === '/api/auth/login') { res.writeHead(401).end('{"detail":"Fixture rejection"}'); return }
    res.end('{}')
  })
  await new Promise<void>(resolve => stub.listen(0, '127.0.0.1', resolve))
  const origin = `http://127.0.0.1:${(stub.address() as { port: number }).port}`
  Object.assign(process.env, { NODE_ENV: 'production', FRONTEND_DIST_DIR: dist, SESSION_SECRET: 'fixture-only-secret-for-local-tests-000000000000', AUTH_FALLBACK_MODE: 'off', AUTH_FALLBACK_STORE_PATH: store,
    ML_SERVICE_URL: origin, UNIFIED_WEBAPP_URL: origin, AGENTIC_SERVICE_URL: origin,
    ML_SERVICE_URLS: origin, UNIFIED_WEBAPP_URLS: origin, AGENTIC_SERVICE_URLS: origin,
    UPSTREAM_MAX_INFLIGHT_ML: '1', RATE_LIMIT_GLOBAL_PER_MINUTE: '1000', RATE_LIMIT_INFERENCE_PER_MINUTE: '3', RATE_LIMIT_LOGIN_PER_MINUTE: '2', RATE_LIMIT_DECISION_PER_MINUTE: '2', ENABLE_DEMO_LOGIN: 'false' })
  for (const provider of ['OPENROUTER', 'GROQ', 'GEMINI', 'FIREWORKS', 'GOOGLE', 'OPENAI']) for (const suffix of ['API_KEY','FALLBACK_KEY','KEY_POOL','API_KEYS']) process.env[`${provider}_${suffix}`] = ''
  const { createApp } = await import('../src/server.js')
  const server = createServer(createApp())
  await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve))
  const base = `http://127.0.0.1:${(server.address() as { port: number }).port}`
  const jsonHeaders = (id: string) => ({ 'content-type': 'application/json', cookie: `hf_session=fixture-${id}` })
  const predict = (id: string, headers = {}) => fetch(base + '/api/ml/predict', { method: 'POST', headers: { ...jsonHeaders(id), ...headers }, body: '{}' })
  try {
    let response = await fetch(base + '/', { headers: { accept: 'text/html' } })
    const html = await response.text(); assert.equal(response.status, 200); assert.match(response.headers.get('cache-control')!, /no-cache/)
    assert.match(response.headers.get('content-security-policy')!, /script-src 'self'/)
    const asset = html.match(/src="(\/assets\/[^\"]+\.js)"/)![1]
    response = await fetch(base + asset); assert.match(response.headers.get('cache-control')!, /immutable/)
    assert.equal((await fetch(base + '/deep/link', { headers: { accept: 'text/html' } })).status, 200)
    response = await fetch(base + '/api/unknown', { headers: { accept: 'text/html' } }); assert.equal(response.status, 404); assert.equal((await response.json()).error_code, 'NOT_FOUND')
    assert.equal((await fetch(base + '/api/health/ready')).status, 200)
    response = await predict('limits', { 'x-request-id': 'fixture-check-1', 'x-forwarded-for': '203.0.113.99' })
    assert.equal(response.status, 200); assert.equal(seenForwarded, '127.0.0.1'); assert.equal(seenRequestId, 'fixture-check-1')
    assert.equal((await predict('limits')).status, 200); assert.equal((await predict('limits')).status, 200)
    response = await predict('limits'); assert.equal(response.status, 429); assert.ok(Number(response.headers.get('retry-after')) > 0); assert.equal((await response.json()).error_code, 'RATE_LIMITED')
    for (let i = 0; i < 2; i++) assert.equal((await fetch(base + '/api/auth/login', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{"identifier":"fixture","password":"fixture"}' })).status, 401)
    assert.equal((await fetch(base + '/api/auth/login', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' })).status, 429)
    accountDown = true
    response = await fetch(base + '/api/auth/me'); assert.equal(response.status, 503); assert.equal((await response.json()).error_code, 'ACCOUNT_SERVICE_UNAVAILABLE'); accountDown = false
    const compressed = Buffer.concat([gzipSync('{}'), Buffer.from('trailing-fixture-bytes')])
    response = await fetch(base + '/api/auth/login', { method: 'POST', headers: { 'content-type': 'application/json', 'content-encoding': 'gzip' }, body: compressed })
    assert.equal(response.status, 415); assert.equal((await fetch(base + '/api/health/live')).status, 200)
    response = await fetch(base + '/api/chat', { method: 'POST', headers: jsonHeaders('chat'), body: '{"message":"Fixture","target":"approach1"}' }); assert.equal(response.status, 200)
    await assert.rejects(access(store))
    response = await predict('revocation'); assert.equal(response.status, 200)
    assert.equal((await fetch(base + '/api/auth/logout', { method: 'POST', headers: jsonHeaders('revocation'), body: '{}' })).status, 200)
    assert.equal((await predict('revocation')).status, 401)
    held = true
    const arrived = new Promise<void>(resolve => { modelArrived = resolve })
    const first = predict('busy'); await arrived
    response = await predict('busy'); assert.equal(response.status, 503); assert.equal((await response.json()).error_code, 'BUSY')
    held = false; releaseModel!(); assert.equal((await first).status, 200)
    response = await fetch(base + '/api/metrics'); const metrics = await response.json()
    assert.ok(metrics.busy >= 1); assert.ok(metrics.rate_limited >= 1); assert.equal(metrics.upstreams.ml.peak, 1); assert.ok(metrics.auth_cache.hits > 0)
  } finally {
    held = false; releaseModel?.()
    server.closeAllConnections(); stub.closeAllConnections()
    await Promise.all([new Promise<void>(resolve => server.close(() => resolve())), new Promise<void>(resolve => stub.close(() => resolve()))])
    if (path.dirname(path.resolve(directory)) !== path.resolve(os.tmpdir()) || !path.basename(directory).startsWith('hf-gateway-fixture-')) throw Error('Unsafe fixture cleanup target')
    await rm(directory, { recursive: true })
  }
})
