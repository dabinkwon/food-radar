// 식자재 이름으로 사진을 찾는다. DB를 다시 적재해 ID가 달라져도 같은 사진을 사용한다.
const photos = import.meta.glob('../assets/ingredients/*.webp', { eager: true, query: '?url', import: 'default' })

const filenames = {
  '쌀': 'rice',
  '찹쌀': 'glutinous-rice',
  '콩': 'soybeans',
  '팥': 'adzuki-beans',
  '녹두': 'mung-beans',
  '고구마': 'sweet-potato',
  '감자': 'potato',
  '현미': 'brown-rice',
  '보리쌀': 'barley',
  '혼식곡': 'mixed-grains',
  '시금치': 'spinach',
  '상추': 'lettuce',
  '토마토': 'tomato',
  '딸기': 'strawberry',
  '당근': 'carrot',
  '풋고추': 'green-chili',
  '붉은고추': 'red-chili',
  '양파': 'onion',
  '파': 'green-onion',
  '생강': 'ginger',
  '미나리': 'water-dropwort',
  '깻잎': 'perilla-leaf',
  '피망': 'bell-pepper',
  '깐마늘(국산)': 'peeled-garlic',
  '방울토마토': 'cherry-tomato',
  '고춧가루': 'chili-flakes',
  '갓': 'mustard-greens',
  '부추': 'garlic-chives',
  '땅콩': 'peanut',
  '느타리버섯': 'oyster-mushroom',
  '팽이버섯': 'enoki-mushroom',
  '새송이버섯': 'king-oyster-mushroom',
  '마른미역': 'dried-wakame',
  '굴': 'oyster',
  '마른멸치': 'dried-anchovy',
  '건다시마': 'dried-kelp',
  '가리비': 'scallop',
}

export function ingredientPhoto(name) {
  const filename = filenames[name?.trim()]
  return filename ? photos[`../assets/ingredients/${filename}.webp`] : undefined
}

// 흰 배경을 지운 사진(assets/ingredients-cutout). 일부 식자재는 자동으로 지우기 어려워 없을 수 있다.
const cutouts = import.meta.glob('../assets/ingredients-cutout/*.webp', { eager: true, query: '?url', import: 'default' })

export function ingredientCutout(name) {
  const filename = filenames[name?.trim()]
  return filename ? cutouts[`../assets/ingredients-cutout/${filename}.webp`] : undefined
}
