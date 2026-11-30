import { createElement, Fragment } from 'react'

import { formatTutorText } from './lessonFormatting.js'

const INLINE_MARKDOWN = /(`[^`]+`|\*\*[^*]+\*\*|__[^_]+__|\*[^*]+\*|_[^_]+_)/g
const LIST_ITEM = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/

function renderInline(text, keyPrefix) {
  const formatted = formatTutorText(text)
  const nodes = []
  let cursor = 0
  let match
  let key = 0

  INLINE_MARKDOWN.lastIndex = 0
  while ((match = INLINE_MARKDOWN.exec(formatted)) !== null) {
    if (match.index > cursor) {
      nodes.push(formatted.slice(cursor, match.index))
    }

    const token = match[0]
    const inner = token.slice(token.startsWith('**') || token.startsWith('__') ? 2 : 1,
      token.startsWith('**') || token.startsWith('__') ? -2 : -1)
    const element = token.startsWith('`')
      ? 'code'
      : token.startsWith('**') || token.startsWith('__')
        ? 'strong'
        : 'em'

    nodes.push(createElement(element, { key: `${keyPrefix}-inline-${key++}` }, inner))
    cursor = match.index + token.length
  }

  if (cursor < formatted.length) nodes.push(formatted.slice(cursor))
  return nodes
}

function isOrderedMarker(marker) {
  return /^\d/.test(marker)
}

function parseList(lines, start, baseIndent) {
  const firstMatch = LIST_ITEM.exec(lines[start])
  const ordered = isOrderedMarker(firstMatch[2])
  const listTag = ordered ? 'ol' : 'ul'
  const items = []
  let index = start

  while (index < lines.length) {
    const match = LIST_ITEM.exec(lines[index])
    if (!match) break

    const indent = match[1].replaceAll('\t', '  ').length
    if (indent < baseIndent) break

    if (indent > baseIndent) {
      const current = items.at(-1)
      if (!current) break
      const nested = parseList(lines, index, indent)
      current.children.push(...nested.nodes)
      index = nested.nextIndex
      continue
    }

    if (isOrderedMarker(match[2]) !== ordered) break

    items.push({ text: match[3], children: [] })
    index += 1

    while (index < lines.length && lines[index].trim() === '') {
      const following = LIST_ITEM.exec(lines[index + 1] ?? '')
      if (!following) break
      const followingIndent = following[1].replaceAll('\t', '  ').length
      if (followingIndent < baseIndent) break
      index += 1
    }
  }

  const nodes = [createElement(
    listTag,
    { key: `list-${start}` },
    items.map((item, itemIndex) => createElement(
      'li',
      { key: `list-${start}-item-${itemIndex}` },
      ...renderInline(item.text, `list-${start}-item-${itemIndex}`),
      ...item.children,
    )),
  )]

  return { nodes, nextIndex: index }
}

function isBlockStart(line) {
  return /^\s{0,3}(?:#{1,6}\s+|```|~~~|(?:[-*_]\s*){3,}$)/.test(line)
    || LIST_ITEM.test(line)
}

function parseBlocks(lines) {
  const nodes = []
  let index = 0

  while (index < lines.length) {
    const line = lines[index]
    if (!line.trim()) {
      index += 1
      continue
    }

    const heading = /^\s{0,3}(#{1,6})\s+(.*?)(?:\s+#+\s*)?$/.exec(line)
    if (heading) {
      const tag = `h${heading[1].length}`
      nodes.push(createElement(tag, { key: `heading-${index}` }, ...renderInline(heading[2], `heading-${index}`)))
      index += 1
      continue
    }

    const fence = /^\s{0,3}(```|~~~)/.exec(line)
    if (fence) {
      const closing = new RegExp(`^\\s{0,3}${fence[1]}`)
      const codeLines = []
      index += 1
      while (index < lines.length && !closing.test(lines[index])) {
        codeLines.push(lines[index])
        index += 1
      }
      if (index < lines.length) index += 1
      nodes.push(createElement(
        'pre',
        { key: `code-${index}` },
        createElement('code', null, codeLines.join('\n')),
      ))
      continue
    }

    if (/^\s{0,3}(?:(?:[-*_])\s*){3,}$/.test(line)) {
      nodes.push(createElement('hr', { key: `rule-${index}` }))
      index += 1
      continue
    }

    const listMatch = LIST_ITEM.exec(line)
    if (listMatch) {
      const indent = listMatch[1].replaceAll('\t', '  ').length
      const list = parseList(lines, index, indent)
      nodes.push(...list.nodes)
      index = list.nextIndex
      continue
    }

    const paragraphLines = [line]
    index += 1
    while (index < lines.length && lines[index].trim() && !isBlockStart(lines[index])) {
      paragraphLines.push(lines[index])
      index += 1
    }

    const paragraphChildren = []
    paragraphLines.forEach((paragraphLine, lineIndex) => {
      if (lineIndex > 0) paragraphChildren.push(createElement('br', { key: `paragraph-${index}-break-${lineIndex}` }))
      paragraphChildren.push(...renderInline(paragraphLine, `paragraph-${index}-line-${lineIndex}`))
    })
    nodes.push(createElement('p', { key: `paragraph-${index}` }, ...paragraphChildren))
  }

  return nodes
}

export function renderTutorMarkdown(text) {
  if (typeof text !== 'string') return null
  const lines = text.replace(/\r\n?/g, '\n').split('\n')
  return createElement(Fragment, null, ...parseBlocks(lines))
}
