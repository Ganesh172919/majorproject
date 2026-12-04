import { readFile, stat } from 'node:fs/promises'

const files = new Map<string, { checked: number; modified: number; data: any; pending?: Promise<any> }>()
export async function metricsJson(file: string, project: (value: any) => any = value => value) {
  let entry = files.get(file)
  if (entry?.pending) return entry.pending
  if (entry && Date.now() - entry.checked < 10_000) return entry.data
  if (!entry) { entry = { checked: 0, modified: -1, data: null }; files.set(file, entry) }
  const target = entry
  target.pending = (async () => {
    try {
      const info = await stat(file)
      if (info.mtimeMs !== target.modified) {
        target.data = project(JSON.parse(await readFile(file, 'utf8')))
        target.modified = info.mtimeMs
      }
      target.checked = Date.now()
      return target.data
    } catch (error) { files.delete(file); throw error }
    finally { target.pending = undefined }
  })()
  return target.pending
}
