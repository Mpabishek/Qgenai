import assert from 'node:assert/strict'
import { readdirSync } from 'node:fs'
import path from 'node:path'

const assetsDirectory = path.resolve('dist/assets')
const assets = readdirSync(assetsDirectory)

for (const page of ['Analytics', 'Tutor', 'Login', 'Practice', 'PasswordReset', 'Signup']) {
  assert.ok(
    assets.some((asset) => asset.startsWith(`${page}-`) && asset.endsWith('.js')),
    `Expected ${page} to be emitted as a separate lazy-loaded JavaScript chunk.`,
  )
}
