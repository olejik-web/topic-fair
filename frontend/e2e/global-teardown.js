import fs from 'node:fs'
import path from 'node:path'

const STATE_FILE = path.resolve('test-results', 'e2e-state.json')

export default async function globalTeardown() {
  fs.rmSync(STATE_FILE, { force: true })
}
