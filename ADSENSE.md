# 수익화 준비 상태와 켜는 방법 (AdSense · 애드핏 · 쿠팡 파트너스)

이 사이트는 **어느 매체든 값이 비어 있으면 아무것도 보이지 않도록** 만들어져 있고, 발급값·제휴 링크만 넣으면 바로 켜진다. 세 매체를 동시에 켜도 되고, 하나만 켜도 된다.

## 1. 승인 전 이미 갖춘 것

| 요구사항 | 이 사이트의 상태 |
|---|---|
| 충분한 본문·독창적 콘텐츠 | 회차 3개 240문항. 각 문항마다 ①핵심 개념 ②근거 조문/판례 ③선지별 검토(①~⑤)가 붙어 과목 페이지가 60~79KB. 제35·36회 160문항은 선지별 검토까지 신규 작성 |
| 정책 페이지 | `about.html`, `privacy.html`(AdSense·애드핏·쿠팡 파트너스 쿠키·거부 방법 고지), `terms.html`, `contact.html` 모두 존재 |
| 문의 수단 | `contact.html`에 실제 동작하는 GitHub 이슈 링크(가짜 이메일 제거) |
| 탐색·구조 | `sitemap.xml`(14 URL), `robots.txt`, canonical, JSON-LD(WebSite·FAQPage·Quiz·BreadcrumbList) |
| 광고와 콘텐츠 구분 | `.ad-slot`·`.partner-slot`은 본문과 분리된 컨테이너, 버튼·OMR과 인접하지 않음 |
| 응시 화면 무광고 | `cbt.html`에는 슬롯도, `ads.js`도 없음(noindex) |
| CLS 방지 | `.ad-inner{min-height:96px}`, 광고 삽입 시 `min-height:120px` 예약 |
| `ads.txt` | `ads.txt` 파일 있음(AdSense 승인 후 한 줄 추가) |

## 2. 켜는 방법 (2분)

`assets/js/ads.js` 맨 위 `CONFIG`만 채운다. 필요한 매체만 채우면 되고, 빈 매체는 그리지 않는다.

```js
var CONFIG = {
  adsense: {
    client: "ca-pub-1234567890123456",   // AdSense 게시자 ID
    slot: "1234567890",                  // 기본 광고 단위 ID
    slots: { "home-mid": "1111111111", "top": "2222222222" }  // 슬롯별 단위(선택)
  },
  adfit: {
    // 카카오 애드핏 단위 ID(DAN-...). 크기는 기본 320×100, 필요하면 객체로 지정
    units: {
      "home-mid": "DAN-abcdefghij",
      "bottom": { unit: "DAN-klmnopqrst", width: 320, height: 100 }
    }
  },
  coupang: {
    limit: 3,
    items: [
      // 쿠팡 파트너스에서 만든 제휴 링크를 그대로 붙인다
      { title: "2027 공인중개사 1차 기본서 세트", desc: "부동산학개론 · 민법", price: "42,000원", url: "https://link.coupang.com/a/..." }
    ]
  }
};
```

- **슬롯 이름**: `home-mid`(랜딩), `top`·`bottom`·`foot`(과목 페이지), `mid`·`bottom`(회차 페이지). 같은 이름을 가진 `.ad-slot`이 모두 채워진다.
- **AdSense와 애드핏 우선순위**: 한 슬롯에 AdSense 단위가 있으면 AdSense를, 없으면 애드핏을 그린다. 같은 자리에 두 매체를 겹쳐 넣지 않는다.
- **쿠팡 파트너스**: `items`에 링크를 넣으면 `.partner-slot`(랜딩·회차·과목 페이지)에 상품 카드가 나타나고, **공정위 대가성 안내문**(“이 페이지의 추천 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.”)이 블록 안에 자동으로 붙는다. 링크에는 `rel="sponsored nofollow noopener"`, `target="_blank"`가 자동 적용된다.
- `ads.js`는 `cbt.html`에서 로드되지 않으므로 응시 화면은 그대로 무광고다.
- AdSense를 켰다면 `ads.txt`에 `google.com, pub-XXXXXXXXXXXXXXXX, DIRECT, f08c47fec0942fa0` 한 줄을 추가한다.

## 3. 광고 배치 원칙 (정책 준수)

- 본문과 명확히 구분되는 영역에만, 한 페이지 3개 이하.
- 제목·버튼·OMR 번호 바로 옆에 두지 않는다(오클릭 유발 금지).
- 학습 흐름을 끊는 응시 화면·채점 화면에는 넣지 않는다.
- 제휴(쿠팡 파트너스) 링크는 상품 추천 블록 안에만 두고, 대가성 안내문을 같은 블록에 표시한다.
- 광고 위에 “광고” 표기를 넣거나, 광고 사업자 기본 라벨을 그대로 둔다.

## 4. 수익 외 성장 포인트

- 회차를 추가할수록 검색 유입 상승(현재 3회차 6개 과목 페이지 + 3개 회차 페이지).
- 문항 단위 앵커(`#q37`)로 검색 결과에서 특정 문항으로 바로 진입 가능.
- 오답노트·단원 통계는 재방문을 만드는 기능이라 PV 상승에 직접 기여한다.
- 브랜드명 **기출이음**으로 포털 브랜드 검색을 노린다(제목·og:site_name·WebSite JSON-LD의 `name`/`alternateName`에 반영).
