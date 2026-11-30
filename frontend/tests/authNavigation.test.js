import assert from 'node:assert/strict'
import test from 'node:test'

test('password recovery returns the user to a password reset page', async () => {
  const module = await import('../src/lib/authNavigation.js').catch(() => null)
  assert.ok(module, 'the auth navigation helper should be available')
  assert.equal(typeof module.resolveAuthenticatedPage, 'function')
  assert.equal(
    module.resolveAuthenticatedPage('PASSWORD_RECOVERY', '/'),
    'reset-password',
  )
  assert.equal(
    module.resolveAuthenticatedPage('INITIAL_SESSION', '/reset-password'),
    'reset-password',
  )
})

test('ordinary authenticated sessions open the dashboard', async () => {
  const module = await import('../src/lib/authNavigation.js').catch(() => null)
  assert.ok(module, 'the auth navigation helper should be available')
  assert.equal(typeof module.resolveAuthenticatedPage, 'function')
  assert.equal(module.resolveAuthenticatedPage('SIGNED_IN', '/'), 'dashboard')
})
