// 추천 API가 생기기 전까지 쓰는 예시 데이터. 가격은 kg당 원이다.
// API 연결 시 이 파일의 export만 서버 응답으로 바꾸면 된다.

export const SURVEY_DATE = '2026-12-10'

// image: 사용자가 이미지를 주면 경로만 채운다. 없으면 자리표시 타일을 보여 준다.
export const INGREDIENTS = [
  { id: 'onion', name: '양파', image: null, tone: 'amber', variants: [{ id: 'normal-high', label: '일반 · 상품', factor: 1 }, { id: 'normal-mid', label: '일반 · 중품', factor: 0.9 }] },
  { id: 'green-onion', name: '대파', image: null, tone: 'green', variants: [{ id: 'normal-high', label: '일반 · 상품', factor: 1 }, { id: 'normal-mid', label: '일반 · 중품', factor: 0.9 }] },
  { id: 'potato', name: '감자', image: null, tone: 'sand', variants: [{ id: 'sumi-high', label: '수미 · 상품', factor: 1 }, { id: 'normal-high', label: '일반 · 상품', factor: 0.92 }] },
  { id: 'garlic', name: '마늘', image: null, tone: 'neutral', variants: [{ id: 'normal-high', label: '일반 · 상품', factor: 1 }] },
  { id: 'carrot', name: '당근', image: null, tone: 'amber', variants: [{ id: 'normal-high', label: '일반 · 상품', factor: 1 }] },
  { id: 'radish', name: '무', image: null, tone: 'neutral', variants: [{ id: 'normal-high', label: '일반 · 상품', factor: 1 }] },
  { id: 'cabbage', name: '배추', image: null, tone: 'green', variants: [{ id: 'normal-high', label: '일반 · 상품', factor: 1 }] },
]

export const MARKETS = [
  { id: 'garak', name: '가락시장' },
  { id: 'gangseo', name: '강서시장' },
  { id: 'cheongnyangni', name: '청량리시장' },
  { id: 'guri', name: '구리시장' },
]

// 지역별 후보 시장과 처음 채워 둘 운송비
export const REGIONS = [
  { id: 'seongdong', name: '서울 성동구', fees: { garak: 4000, gangseo: 6500, cheongnyangni: 4500, guri: null } },
  { id: 'songpa', name: '서울 송파구', fees: { garak: 2500, gangseo: 7000, cheongnyangni: 5000, guri: 4500 } },
  { id: 'gangseo-gu', name: '서울 강서구', fees: { garak: 6500, gangseo: 2000, cheongnyangni: 6000, guri: null } },
]

export const CHANNELS = [
  { id: 'wholesale', label: '도매 · 최근 공통 조사일' },
  { id: 'retail', label: '소매 · 최근 공통 조사일' },
]

// 소매 가격은 도매 가격에 곱해 흉내 낸다.
export const RETAIL_FACTOR = 1.35

// 시장별 kg당 가격. null이면 그날 조사된 가격이 없다는 뜻이다.
export const KG_PRICES = {
  onion: { garak: 2400, gangseo: 2300, cheongnyangni: 2600, guri: 2450 },
  'green-onion': { garak: 3600, gangseo: 3800, cheongnyangni: 3500, guri: null },
  potato: { garak: 3000, gangseo: 2700, cheongnyangni: 3250, guri: 2900 },
  garlic: { garak: 9800, gangseo: 9500, cheongnyangni: 10200, guri: 9900 },
  carrot: { garak: 1900, gangseo: 1850, cheongnyangni: 2050, guri: 1950 },
  radish: { garak: 1100, gangseo: 1000, cheongnyangni: 1250, guri: 1150 },
  cabbage: { garak: 1300, gangseo: 1200, cheongnyangni: 1400, guri: 1350 },
}
