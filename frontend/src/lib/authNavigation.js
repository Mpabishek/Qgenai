export function resolveAuthenticatedPage(event, pathname) {
  if (event === 'PASSWORD_RECOVERY' || pathname === '/reset-password') {
    return 'reset-password'
  }

  return 'dashboard'
}
