import { dotted, won } from './format'

// 영수증 사진이 이보다 작으면 글씨가 뭉개져 AI가 숫자를 잘못 읽기 쉽다.
export const MIN_SHORT_SIDE = 400

// 사진의 짧은 변 길이(px). 읽을 수 없는 파일이면 null.
export async function shortSide(file) {
  try {
    const bitmap = await createImageBitmap(file)
    const side = Math.min(bitmap.width, bitmap.height)
    bitmap.close?.()
    return side
  } catch {
    return null
  }
}

// AI가 읽은 값이 의심스러우면 확인을 권하는 문구를 돌려준다. 막지는 않는다.
// date·total은 지금 입력칸의 값이라, 사용자가 고치면 문구도 사라진다.
export function receiptWarnings({ date, total, dateRead }, plan) {
  const warnings = []
  if (!dateRead) {
    warnings.push('구매일을 읽지 못했어요. 구매일을 직접 확인해 주세요.')
  } else if (date && plan?.createdAt && date < plan.createdAt) {
    warnings.push(`구매일(${dotted(date)})이 계획을 저장한 날(${dotted(plan.createdAt)})보다 이전이에요. 날짜가 맞는지 확인해 주세요.`)
  }
  const estimated = plan?.estimatedTotal
  if (total > 0 && estimated > 0 && (total < estimated * 0.5 || total > estimated * 2)) {
    warnings.push(`총지출 ${won(total)}이 예상 총비용 ${won(estimated)}과 많이 달라요. 영수증 금액을 다시 확인해 주세요.`)
  }
  return warnings
}
