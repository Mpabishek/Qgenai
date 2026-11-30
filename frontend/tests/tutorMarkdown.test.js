import assert from 'node:assert/strict'
import test from 'node:test'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'

const markdownModule = await import('../src/lib/tutorMarkdown.js').catch(() => null)
const renderTutorMarkdown = markdownModule?.renderTutorMarkdown

test('tutor Markdown displays structure, readable math, and no executable HTML', () => {
  assert.equal(typeof renderTutorMarkdown, 'function')

  const markup = renderToStaticMarkup(createElement(
    'div',
    null,
    renderTutorMarkdown([
      '### Core idea',
      '',
      'The **nucleus** contains $Z$ protons.',
      '',
      '1. First step',
      '2. Second step',
      '   - A detail',
      '   - Another detail',
      '',
      '<img src=x onerror=alert(1)>',
    ].join('\n')),
  ))

  assert.match(markup, /<h3>Core idea<\/h3>/)
  assert.match(markup, /<strong>nucleus<\/strong>/)
  assert.match(markup, /contains Z protons/)
  assert.match(markup, /<ol>[\s\S]*<li>First step<\/li>[\s\S]*<li>Second step[\s\S]*<ul>/)
  assert.match(markup, /&lt;img src=x onerror=alert\(1\)&gt;/)
  assert.doesNotMatch(markup, /<img\b/i)
})
