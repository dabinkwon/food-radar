// axios 오류에서 사용자에게 보여 줄 문장을 고른다. 서버가 준 안내(detail, 필드별 오류)가 있으면 우선한다.
export function apiErrorMessage(error, fallback) {
  const data = error?.response?.data
  if (typeof data?.detail === 'string') return data.detail
  if (data && typeof data === 'object') {
    const first = Object.values(data).flat()[0]
    if (typeof first === 'string') return first
  }
  if (error?.code === 'ECONNABORTED') return '응답이 늦어지고 있어요. 잠시 후 다시 시도해 주세요.'
  if (!error?.response) return '서버에 연결하지 못했어요. 네트워크를 확인해 주세요.'
  return fallback
}
