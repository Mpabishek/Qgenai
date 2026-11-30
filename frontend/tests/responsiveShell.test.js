import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import postcss from 'postcss'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

const frontendRoot = fileURLToPath(new URL('..', import.meta.url))
const appStyles = postcss.parse(
  readFileSync(path.join(frontendRoot, 'src/App.css'), 'utf8'),
)
const globalStyles = readFileSync(path.join(frontendRoot, 'src/index.css'), 'utf8')

function mediaMatches(params, width) {
  const maxWidth = params.match(/max-width:\s*(\d+(?:\.\d+)?)px/i)
  const minWidth = params.match(/min-width:\s*(\d+(?:\.\d+)?)px/i)
  return (!maxWidth || width <= Number(maxWidth[1])) &&
    (!minWidth || width >= Number(minWidth[1]))
}

function declarationsAt(selector, width) {
  const declarations = new Map()

  appStyles.walkRules((rule) => {
    if (!rule.selectors.includes(selector)) return

    let parent = rule.parent
    while (parent && parent.type !== 'root') {
      if (parent.type === 'atrule' && parent.name === 'media' && !mediaMatches(parent.params, width)) {
        return
      }
      parent = parent.parent
    }

    rule.walkDecls((declaration) => declarations.set(declaration.prop, declaration.value))
  })

  return declarations
}

test('mobile navigation is a fixed, labeled bottom bar with safe-area space', () => {
  const sidebar = declarationsAt('.dashboard-sidebar', 360)
  const nav = declarationsAt('.dashboard-nav', 360)
  const item = declarationsAt('.nav-item', 360)
  const content = declarationsAt('.dashboard-content', 360)

  assert.equal(sidebar.get('position'), 'fixed')
  assert.equal(sidebar.get('width'), '100%')
  assert.match(sidebar.get('inset'), /0/)
  assert.match(sidebar.get('padding'), /safe-area-inset-bottom/)
  assert.equal(nav.get('flex-direction'), 'row')
  assert.equal(item.get('flex-direction'), 'column')
  assert.ok(Number.parseInt(item.get('min-height'), 10) >= 44)
  assert.match(content.get('padding'), /safe-area-inset-bottom/)
})

test('desktop and tablet retain predictable sidebar offsets and a non-overlay header', () => {
  const desktopSidebar = declarationsAt('.dashboard-sidebar', 1440)
  const desktopMain = declarationsAt('.dashboard-main', 1440)
  const tabletSidebar = declarationsAt('.dashboard-sidebar', 1024)
  const tabletMain = declarationsAt('.dashboard-main', 1024)
  const topbar = declarationsAt('.dashboard-topbar', 1440)

  assert.equal(desktopSidebar.get('position'), 'fixed')
  assert.equal(desktopSidebar.get('width'), '250px')
  assert.equal(desktopMain.get('margin-left'), '250px')
  assert.equal(tabletSidebar.get('width'), '220px')
  assert.equal(tabletMain.get('margin-left'), '220px')
  assert.notEqual(topbar.get('position'), 'sticky')
})

test('the mobile breakpoint remains active at both review widths', () => {
  for (const width of [390, 720]) {
    const sidebar = declarationsAt('.dashboard-sidebar', width)
    const main = declarationsAt('.dashboard-main', width)
    const item = declarationsAt('.nav-item', width)

    assert.equal(sidebar.get('position'), 'fixed', `${width}px sidebar should be fixed`)
    assert.equal(sidebar.get('width'), '100%', `${width}px sidebar should span the screen`)
    assert.equal(main.get('margin-left'), '0', `${width}px main content should not be offset`)
    assert.ok(Number.parseInt(item.get('min-height'), 10) >= 44)
  }
})

test('global focus and reduced-motion styles are defined', () => {
  assert.match(globalStyles, /:focus-visible\s*\{/)
  assert.match(globalStyles, /prefers-reduced-motion:\s*reduce/)
  assert.match(globalStyles, /--qgenai-canvas:/)
  assert.match(globalStyles, /--qgenai-accent:/)
  assert.match(globalStyles, /--qgenai-radius-md:/)
})

test('analytics panels and session history adapt without forcing page overflow', () => {
  const desktopGrid = declarationsAt('.analytics-grid', 1440)
  const mobileGrid = declarationsAt('.analytics-grid', 390)
  const panel = declarationsAt('.analytics-panel', 390)
  const history = declarationsAt('.analytics-table-wrap', 390)
  const chart = declarationsAt('.activity-chart', 390)

  assert.match(desktopGrid.get('grid-template-columns'), /repeat\(2/)
  assert.equal(mobileGrid.get('grid-template-columns'), '1fr')
  assert.equal(panel.get('min-width'), '0')
  assert.match(history.get('overflow-x'), /auto/)
  assert.match(chart.get('grid-template-columns'), /repeat\(7/)
})

test('practice choices, question content, and results remain usable on phones', () => {
  const practiceContent = declarationsAt('.practice-content', 390)
  const setupSection = declarationsAt('.setup-section', 390)
  const examOption = declarationsAt('.exam-option', 390)
  const selectedOption = declarationsAt('.question-option.selected', 390)
  const questionCard = declarationsAt('.question-card', 390)
  const questionNavigation = declarationsAt('.question-navigation', 390)
  const reviewCard = declarationsAt('.review-card', 390)

  assert.equal(practiceContent.get('min-width'), '0')
  assert.equal(setupSection.get('min-width'), '0')
  assert.ok(Number.parseInt(examOption.get('min-height'), 10) >= 44)
  assert.ok(selectedOption.has('background'))
  assert.match(questionCard.get('overflow-wrap'), /anywhere/)
  assert.match(questionNavigation.get('grid-template-columns'), /minmax\(0, 1fr\).*minmax\(0, 1fr\)/)
  assert.equal(reviewCard.get('min-width'), '0')
})

test('tutor transcript stays scrollable and topic cards reflow', () => {
  const transcript = declarationsAt('.tutor-chat-transcript', 390)
  const workspace = declarationsAt('.tutor-chat-workspace', 390)
  const topicGrid = declarationsAt('.tutor-topic-list', 1440)
  const mobileTopicGrid = declarationsAt('.tutor-topic-list', 390)
  const markdown = declarationsAt('.tutor-chat-markdown', 390)

  assert.equal(transcript.get('overflow-y'), 'auto')
  assert.match(transcript.get('max-height'), /dvh/)
  assert.equal(workspace.get('min-width'), '0')
  assert.match(topicGrid.get('grid-template-columns'), /repeat\(3/)
  assert.equal(mobileTopicGrid.get('grid-template-columns'), '1fr')
  assert.equal(markdown.get('overflow-wrap'), 'anywhere')
})

test('authentication forms can scroll and expose comfortable focused controls', () => {
  const authPage = declarationsAt('.auth-page', 360)
  const authCard = declarationsAt('.auth-card', 360)
  const input = declarationsAt('.auth-field input', 360)
  const submit = declarationsAt('.auth-submit', 360)
  const inputFocus = declarationsAt('.auth-field input:focus-visible', 360)

  assert.equal(authPage.get('overflow-y'), 'auto')
  assert.equal(authCard.get('min-width'), '0')
  assert.ok(Number.parseInt(input.get('min-height'), 10) >= 44)
  assert.ok(Number.parseInt(submit.get('min-height'), 10) >= 44)
  assert.ok(inputFocus.has('outline'))
})
