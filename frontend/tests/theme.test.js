import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'

const theme = await readFile(new URL('../src/index.css', import.meta.url), 'utf8')
const dashboardStyles = await readFile(new URL('../src/App.css', import.meta.url), 'utf8')

test('QGenAI uses the approved midnight study studio theme tokens', () => {
  assert.match(theme, /color-scheme:\s*dark\s*;/)
  assert.match(theme, /--qgenai-canvas:\s*#111319\s*;/i)
  assert.match(theme, /--qgenai-surface:\s*#1a1d25\s*;/i)
  assert.match(theme, /--qgenai-accent:\s*#c1f970\s*;/i)
  assert.match(dashboardStyles, /\.qgenai-dashboard\s*\{[^}]*background:\s*var\(--qgenai-canvas\)/s)
})

test('generic dashboard section headings use the active theme text color', () => {
  const sectionHeading = dashboardStyles.match(/\.section-header h2\s*\{([^}]*)\}/s)
  assert.ok(sectionHeading, 'dashboard section headings should have a style rule')
  assert.match(sectionHeading[1], /color:\s*var\(--qgenai-ink\)\s*;/)
})
