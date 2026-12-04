import test from 'node:test'
import assert from 'node:assert/strict'
import { createServer, type Server } from 'node:http'
import { createHmac } from 'node:crypto'
import { mkdtemp, readFile, writeFile, readdir, rm } from 'node:fs/promises'
import path from 'node:path'
import os from 'node:os'

test('isolated development fallback: account boundaries, atomic writes, per-user caps and malformed cookies', async t => {
  const directory = await mkdtemp(path.join(os.tmpdir(), 'hf-fallback-fixture-'))
  const store = path.join(directory, 'store.json')
  const secret = 'fixture-only-development-secret-000000000000000000'
  let accountDown = true
  let server: Server | undefined
  const portal = createServer((req, res) => {
    req.resume()
    res.setHeader('content-type', 'application/json')
    if (accountDown) { res.writeHead(503).end('{}'); return }
    if (req.url === '/api/auth/me') { res.end('{"authenticated":false,"user":null}'); return }
    res.writeHead(401).end('{"detail":"Fixture portal rejection"}')
  })
  t.after(async () => {
    for (const service of [server, portal]) if (service) {
      service.closeAllConnections()
      await new Promise<void>(resolve => service.close(() => resolve()))
    }
    const resolved = path.resolve(directory)
    assert.ok(resolved.startsWith(path.resolve(os.tmpdir()) + path.sep))
    assert.ok(path.basename(resolved).startsWith('hf-fallback-fixture-'))
    await rm(resolved, { recursive: true, force: true })
  })
  await new Promise<void>(resolve => portal.listen(0, '127.0.0.1', resolve))
  const origin = `http://127.0.0.1:${(portal.address() as { port: number }).port}`
  Object.assign(process.env, { NODE_ENV: 'development', SESSION_SECRET: secret, AUTH_FALLBACK_MODE: 'on',
    AUTH_FALLBACK_STORE_PATH: store, FRONTEND_DIST_DIR: path.join(directory, 'absent-dist'),
    ML_SERVICE_URLS: origin, UNIFIED_WEBAPP_URLS: origin, AGENTIC_SERVICE_URLS: origin,
    RATE_LIMIT_GLOBAL_PER_MINUTE: '10000', RATE_LIMIT_REGISTER_PER_HOUR: '1000', RATE_LIMIT_LOGIN_PER_MINUTE: '1000' })
  for (const provider of ['OPENROUTER', 'GROQ', 'GEMINI', 'FIREWORKS', 'GOOGLE', 'OPENAI']) {
    for (const suffix of ['API_KEY', 'FALLBACK_KEY', 'KEY_POOL', 'API_KEYS']) process.env[`${provider}_${suffix}`] = ''
  }
  const { createApp } = await import('../src/server.js')
  const auth = await import('../src/routes/auth.js')
  server = createServer(createApp())
  await new Promise<void>(resolve => server!.listen(0, '127.0.0.1', resolve))
  const base = `http://127.0.0.1:${(server.address() as { port: number }).port}`
  const post = (route: string, body: unknown, cookie?: string) => fetch(base + route, {
    method: 'POST', headers: { 'content-type': 'application/json', ...(cookie ? { cookie } : {}) }, body: JSON.stringify(body),
  })
  const body = (username: string) => ({ username, full_name: 'Synthetic Fixture', email: `${username}@example.invalid`, password: 'FixtureOnlyPassword123!', sign_in: false })
  for (const username of ['fixture_a', 'fixture_b']) {
    const response = await post('/api/auth/register', body(username))
    assert.equal(response.status, 200)
    assert.equal(response.headers.get('set-cookie'), null)
    assert.equal((await response.json()).store, 'node-fallback')
  }
  const duplicates = await Promise.all(Array.from({ length: 8 }, () => post('/api/auth/register', body('duplicate_fixture'))))
  assert.equal(duplicates.filter(r => r.status === 200).length, 1)
  assert.equal(duplicates.filter(r => r.status === 400).length, 7)
  assert.equal((await post('/api/auth/register', { ...body('short_password'), password: 'short' })).status, 400)
  const login = async (username: string) => {
    const response = await post('/api/auth/login', { identifier: username, password: body(username).password })
    assert.equal(response.status, 200)
    const cookie = response.headers.getSetCookie()[0]
    assert.match(cookie, /HttpOnly/i)
    assert.equal((await response.json()).user.password_hash, undefined)
    return cookie.split(';')[0]
  }
  const a = await login('fixture_a'), b = await login('fixture_b')
  const snapshot = JSON.parse(await readFile(store, 'utf8'))
  assert.equal(snapshot.users.length, 3)
  assert.ok(snapshot.users.every((user: { password_hash: string }) => user.password_hash !== body('fixture_a').password))
  snapshot.evaluations = ['fixture_a', 'fixture_b'].flatMap(username => Array.from({ length: 201 }, (_, n) => ({ id: `${username}_${n}`, username })))
  snapshot.chats = ['fixture_a', 'fixture_b'].flatMap(username => Array.from({ length: 101 }, (_, n) => ({ id: `${username}_${n}`, username })))
  await writeFile(store, JSON.stringify(snapshot))
  const preview = { fraud_score: .2, claim_amount: 500, model_name: 'Unverified fixture' }
  assert.equal((await post('/api/auth/save-evaluation', preview, a)).status, 200)
  let saved = JSON.parse(await readFile(store, 'utf8'))
  assert.equal(saved.evaluations.filter((r: { username: string }) => r.username === 'fixture_a').length, 200)
  assert.equal(saved.evaluations.filter((r: { username: string }) => r.username === 'fixture_b').length, 201)
  assert.equal((await post('/api/auth/save-evaluation', preview, b)).status, 200)
  for (const username of ['fixture_a', 'fixture_b']) await auth.recordNodeChatExchange(username, 'fixture', 'Synthetic message', { fixture: { answer: 'Synthetic answer' } })
  saved = JSON.parse(await readFile(store, 'utf8'))
  for (const username of ['fixture_a', 'fixture_b']) {
    assert.equal(saved.evaluations.filter((r: { username: string }) => r.username === username).length, 200)
    assert.equal(saved.chats.filter((r: { username: string }) => r.username === username).length, 100)
  }
  for (const [cookie, username] of [[a, 'fixture_a'], [b, 'fixture_b']]) {
    const response = await fetch(base + '/api/claims/my-history?limit=200', { headers: { cookie } })
    assert.equal(response.status, 200)
    const history = await response.json()
    assert.ok(history.node_evaluations.every((r: { username: string }) => r.username === username))
    assert.ok(history.chat_answers.every((r: { username: string }) => r.username === username))
  }
  assert.deepEqual(await readdir(directory), ['store.json'])
  accountDown = false
  // A live portal's rejection is authoritative, even if a fallback account exists.
  assert.equal((await post('/api/auth/login', { identifier: 'fixture_a', password: body('fixture_a').password })).status, 401)
  const expired = Buffer.from(JSON.stringify({ u: 'fixture_a', ts: Date.now() - 13 * 3600000 })).toString('base64url')
  const expiredToken = `node.${expired}.${createHmac('sha256', secret).update(expired).digest('base64url')}`
  const invalid = ['node.e30.' + 'é'.repeat(43), expiredToken, 'node.e30.invalid']
  for (const token of invalid) {
    const response = await fetch(base + '/api/auth/me', { headers: { cookie: `node_hf_session=${encodeURIComponent(token)}` } })
    assert.equal(response.status, 200, 'Malformed fallback cookies must fail closed as unauthenticated')
    assert.equal((await response.json()).authenticated, false)
  }
})
