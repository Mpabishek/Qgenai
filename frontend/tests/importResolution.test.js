import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

const sourceRoot = fileURLToPath(new URL('../src/', import.meta.url))
const sourceExtensions = new Set(['.js', '.jsx'])
const importPattern = /\b(?:from\s*|import\s*)['"](\.[^'"]+)['"]/g
const supportedExtensions = ['.js', '.jsx', '.mjs', '.css']

function listSourceFiles(directory) {
  return readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const entryPath = path.join(directory, entry.name)
    if (entry.isDirectory()) return listSourceFiles(entryPath)
    return sourceExtensions.has(path.extname(entry.name)) ? [entryPath] : []
  })
}

function pathExistsWithExactCase(absolutePath) {
  const relativePath = path.relative(sourceRoot, absolutePath)
  if (relativePath.startsWith('..') || path.isAbsolute(relativePath)) return false

  let current = sourceRoot
  for (const part of relativePath.split(path.sep)) {
    const exactEntry = readdirSync(current).find((entry) => entry === part)
    if (!exactEntry) return false
    current = path.join(current, exactEntry)
  }
  return true
}

function candidatesFor(importer, specifier) {
  const target = path.resolve(path.dirname(importer), specifier)
  if (path.extname(target)) return [target]
  return [
    ...supportedExtensions.map((extension) => `${target}${extension}`),
    ...supportedExtensions.map((extension) => path.join(target, `index${extension}`)),
  ]
}

test('every relative source import resolves with exact on-disk casing', () => {
  const unresolved = []
  for (const sourceFile of listSourceFiles(sourceRoot)) {
    const source = readFileSync(sourceFile, 'utf8')
    for (const match of source.matchAll(importPattern)) {
      const specifier = match[1]
      if (!candidatesFor(sourceFile, specifier).some(pathExistsWithExactCase)) {
        unresolved.push(`${path.relative(sourceRoot, sourceFile)}: ${specifier}`)
      }
    }
  }

  assert.deepEqual(unresolved, [], `Incorrectly cased or missing relative imports:\n${unresolved.join('\n')}`)
})
