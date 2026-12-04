/** Content integrity is separate from source authentication and explanation truth. */
export async function verifyEvidenceProof(data: any): Promise<boolean> {
  if (data?.schema_version !== 'major-evidence-agent-v1' || data?.proof?.algorithm !== 'SHA-256'
      || typeof data.proof.canonical_payload !== 'string' || !/^[a-f0-9]{64}$/.test(data.proof.sha256 ?? '')
      || !['verified','partial'].includes(data.status) || data?.recommendation?.requires_human_review !== true) return false
  const canonical = data.proof.canonical_payload
  const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(canonical))
  const actual = [...new Uint8Array(hash)].map(byte => byte.toString(16).padStart(2,'0')).join('')
  if (actual !== data.proof.sha256) return false
  const fields=['schema_version','status','engine','recommendation','reasoning','evidence','trace','verification','budget','limitations']
  const payload=Object.fromEntries(fields.map(key=>[key,data[key]]))
  try { return stableJson(JSON.parse(canonical)) === stableJson(payload) } catch { return false }
}
function stableJson(value: any): string {
  if (value === null || typeof value !== 'object') return JSON.stringify(value)
  if (Array.isArray(value)) return '[' + value.map(stableJson).join(',') + ']'
  return '{' + Object.keys(value).sort().map(key => JSON.stringify(key)+':'+stableJson(value[key])).join(',') + '}'
}
