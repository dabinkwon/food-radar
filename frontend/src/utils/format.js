// 화면 여러 곳에서 쓰는 표시용 함수 모음.

export const won = (n) => `${n.toLocaleString('ko-KR')}원`

// 시세 API의 Decimal 문자열과 결측값을 처리한다.
export function kgPrice(value) {
  if (value == null || !Number.isFinite(Number(value))) return '—'
  return won(Number(value))
}

// '2026-12-10' → '2026.12.10'
export const dotted = (iso) => iso.replaceAll('-', '.')

// '2026-12-10' → '12.10'
export const monthDay = (iso) => iso.slice(5).replace('-', '.')

// 오늘 날짜(YYYY-MM-DD). toISOString()은 UTC 기준이라 한국 오전에 어제가 나오므로 로컬 날짜로 만든다.
export function todayISO(now = new Date()) {
  const pad = (n) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

// 예상 대비 실제 지출 문구와 방향. over가 true면 예상보다 더 쓴 것.
export function spendGap(actual, estimated) {
  const diff = actual - estimated
  if (diff === 0) return { text: '예상과 같아요', over: false }
  return { text: `${won(Math.abs(diff))} ${diff < 0 ? '덜 썼어요' : '더 썼어요'}`, over: diff > 0 }
}

// 익명 업체는 API가 "B-유통"처럼 이름을 가려서 준다. 화면에는 "소매점 B"로 보여 준다.
export const marketLabel = (name) => (name ?? '').replace(/^([A-Za-z])-유통$/, '소매점 $1')

const dateTimeFormatter = new Intl.DateTimeFormat('ko-KR', {
  timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
})

export const dateTime = (iso) => dateTimeFormatter.format(new Date(iso))

// 받침 여부에 따라 은/는을 붙인다. 예: topic('바나나') → '바나나는', topic('쌀') → '쌀은'
export function topic(word) {
  const code = word.charCodeAt(word.length - 1) - 0xac00
  return word + (code >= 0 && code <= 11171 && code % 28 !== 0 ? '은' : '는')
}
