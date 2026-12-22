# components/market — 시장 가격표 테마 공통 컴포넌트

"시장 가격표" 디자인(크림색 종이, 빨간 매직 가격, 도장, 영수증 쪽지)을 만드는 공통 부품입니다.
기본 색·글꼴·종이 배경은 `src/assets/market-theme.css`에 있으며, 현재 서비스의 차분하고 따뜻한 테마는 `src/assets/market-calm.css`에서 적용합니다.

## 쓰는 법
현재 화면 전체를 `<MarketPage calm>`으로 감싸고, 아래 컴포넌트를 가져다 씁니다.
`MarketPage`가 열려 있는 동안 body에 `is-market` 클래스가 붙으며, `calm`이 설정된 경우 `is-calm` 클래스와 차분한 테마가 함께 적용됩니다. 화면을 벗어나면 꺼집니다.
테마를 쓰지 않는 화면에는 영향이 없습니다.

```vue
<MarketPage calm>
  <MarketHeading level="h1" title="제목" note="손글씨 설명">
    <StickerButton to="/somewhere">오른쪽 버튼</StickerButton>
  </MarketHeading>
  <PaperNote>… 입력창이나 안내 …</PaperNote>
</MarketPage>
```

| 컴포넌트 | 역할 |
|---|---|
| `MarketPage` | 화면 바깥 틀. 종이 배경을 켠다. |
| `MarketHeading` | 형광펜 제목 + 손글씨 설명 + 오른쪽 버튼 자리. `level`은 화면 제목 `h1`, 구역 제목 `h2`. |
| `StickerButton` | 굵은 테두리·그림자 버튼. `to`가 있으면 링크, 없으면 button. `variant`는 primary(빨강)·ghost(종이색)·danger(삭제 같은 되돌리기 어려운 동작). |
| `PriceTag` / `TagRope` | 가격표 한 장 / 가격표를 걸어 두는 줄. `hang`이 false면 바닥에 놓인 가격표. |
| `PaperNote` | 점선 종이 쪽지. 검색·조건 입력, 안내와 오류 메시지를 담는다. |
| `ReceiptSlip` | 아랫면이 톱니인 영수증 쪽지. 숫자 하나를 크게 보여 주는 요약 카드. |
| `LedgerTable` | 장부 모양 표. `<thead>`, `<tbody>`를 슬롯으로 넣는다. |
| `Stamp` | 도장 모양 짧은 라벨(최저가, 추천 1위 등). |

## 지켜 주세요
- 컴포넌트의 클래스 이름은 `sticker-btn`, `price-tag`처럼 구체적으로 짓습니다.
  화면의 scoped CSS가 자식 컴포넌트의 루트 요소에도 적용되므로, `.sticker`처럼 흔한 이름을 화면에서 쓰면 컴포넌트 스타일과 충돌합니다.
- 간판 글꼴(Jua)은 쉼표가 작은 크기에서 점처럼 보입니다. 표 안의 작은 숫자에는 본문 글꼴을 쓰세요.
- 글꼴(Jua, Gaegu)은 구글 폰트에서 불러옵니다(`index.html`). 인터넷이 없으면 기본 글꼴로 바뀝니다.
