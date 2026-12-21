import { post } from './client'

// 시장 추천. 로그인 없이 호출할 수 있다. (types/recommendation.js 참고)
export const postRecommendation = (body, signal) => post('recommendations/', body, { signal })
