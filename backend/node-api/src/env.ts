/**
 * Load .env files before any route module reads process.env.
 *
 * ES module imports are evaluated before the body of server.ts, so loading the
 * environment inside server.ts was too late for module-level constants such as
 * UNIFIED_WEBAPP_URL or SESSION_SECRET. server.ts imports this file first.
 * Paths are resolved from this file, not the shell's working directory.
 * Variables already set in the shell win over file values.
 */
import path from "path"
import { fileURLToPath } from "url"

const here = path.dirname(fileURLToPath(import.meta.url))
const nodeApiRoot = path.resolve(here, "..")
const candidates = [
  path.join(nodeApiRoot, ".env"),
  path.resolve(nodeApiRoot, "../../Approch-1/.env"),
  path.resolve(nodeApiRoot, "../../.env"),
]

export const loadedEnvFiles: string[] = []
for (const envPath of candidates) {
  try {
    process.loadEnvFile(envPath)
    loadedEnvFiles.push(envPath)
  } catch {
    // Optional file; missing files are normal.
  }
}
