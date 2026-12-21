// 로그인 후에는 실제 등록된 내부 경로로 돌아간다.
export function loginDestination(router, redirect) {
  if (typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//') && !redirect.includes('\\')) {
    const target = router.resolve(redirect)
    if (target.name && target.name !== 'not-found' && !target.meta.guestOnly) return target.fullPath
  }
  return { name: 'home' }
}

// DRF의 필드별 검증 오류와 폼 전체 오류를 표시한다.
export function accountFormErrors(error, fieldNames, fallback) {
  const fields = {}
  const general = []
  const data = error.response?.data

  if (error.response?.status === 400 && data && typeof data === 'object' && !Array.isArray(data)) {
    for (const [key, value] of Object.entries(data)) {
      const message = Array.isArray(value)
        ? value.filter(item => typeof item === 'string').join(' ')
        : typeof value === 'string' ? value : ''
      if (!message) continue
      if (fieldNames.includes(key)) fields[key] = message
      else general.push(message)
    }
  }

  return {
    fields,
    message: general.join(' ') || (Object.keys(fields).length ? '' : fallback),
  }
}
