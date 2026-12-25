# 기출이음 — 자격증 기출 CBT 사이트

**라이브 주소: <https://eum-studio.github.io/Prize/>**

| 항목 | 내용 |
| --- | --- |
| 서비스 | 자격증을 고르면 그 자격증 기출 화면으로 이동하고, **연도 → 차수 → 교시·과목** 순서로 골라 실제 CBT 화면에서 푸는 무료 기출문제 사이트 |
| 수록 자격 | 공인중개사 **880문항**(제34·35·36회 각 200문항, 제37회 1차 1교시 80·2차 1교시 80·2차 2교시 40, 제33회 1차 1교시 80) · 감정평가사 **200문항**(2026년 제37회 1차 1교시 민법 40·경제학원론 40·부동산학원론 40, 1차 2교시 감정평가관계법규 40·회계학 40) · 주택관리사 **560문항**(2022년 제25회·2023년 제26회·2024년 제27회·2025년 제28회·2026년 제29회 1차 1교시 80, 제26~29회 1차 2교시 40) · 세무사 **80문항**(2026년 제63회 1차 1교시 재정학 40·세법학개론 40) = **1720문항** |
| 학습 기능 | 실전 모의고사(교시별 시험 시간 타이머·OMR·채점) · 과목별 학습 모드 · 문항별 해설(핵심 이유·근거 법령/판례·선지별 쟁점) · 오답노트 · 단원별 정답률 |
| 정답 검증 | 문항마다 정답을 한국산업인력공단 Q-Net **최종정답** 전사본과 전수 대조(`verify/official_answers.json`) |
| 운영 방식 | 서버·DB·회원가입 없이 GitHub Pages 정적 파일로 동작. 기록은 브라우저 `localStorage`에만 저장 |

자격증을 먼저 고르면 그 자격증 **기출 화면으로 이동**하고, 거기서 **연도 → 차수**를 차례로 골라 기출문제를 실제 CBT 화면으로 푸는 **정적 웹사이트**입니다. 처음에는 연도 선택지만 보이고, 연도를 고르면 차수 선택지가, 차수까지 고르면 그 차수의 교시·과목이 **1교시부터 오름차순**으로 **‘시작하기’ 버튼**과 함께 열립니다. 현재 공인중개사 **880문항**(제34회 1차 1교시 80 + 2차 1교시 80 + 2차 2교시 40 = 200문항, 제35회·제36회 같은 구성 각 200문항, 제37회 1차 1교시 80 + 2차 1교시 80 + 2차 2교시 40 = 200문항, 제33회 1차 1교시 80), 감정평가사 **200문항**(2026년 제37회 1차 1교시: 민법 40·경제학원론 40·부동산학원론 40, 120문항 120분 / 1차 2교시: 감정평가관계법규 40·회계학 40, 80문항 80분), 주택관리사 **560문항**(2022년 제25회·2023년 제26회·2024년 제27회·2025년 제28회·제29회 1차 1교시 회계원리 40·공동주택시설개론 40, 제26~29회 1차 2교시 민법 40), 세무사 **80문항**(2026년 제63회 1차 1교시 재정학 40·세법학개론 40)을 수록했고, 문항마다 **핵심 이유 · 근거 법령/판례 · 선지별 쟁점** 형식의 해설과 오답노트·단원별 정답률을 제공합니다. 서버·DB 없이 GitHub Pages에 그대로 올릴 수 있습니다.

- 배포 주소: https://eum-studio.github.io/Prize/ (자격증 4종 · 1720문항 수록)
- 구조: `/Prize/`(**자격증 선택만** — 분류 탭(전문자격·기술자격)과 타일, 연도·차수 선택기 없음) → 자격증 전용 페이지 `/Prize/<자격>/`(국가전문자격은 연도 → 차수 → 교시·과목 + **시작하기**, 미수록 자격은 기출 자료 현황·이용 조건) → `/Prize/past/<회차>/`(정답표·과목별 해설) · `/Prize/cbt.html`(응시 화면) · `/Prize/wrong/`(오답노트)
- 자격증 32종: 국가전문자격 28종(Q-Net 기출·최종정답 공개 + 공공누리 제1유형 확인) · 국가기술자격 4종. 목록·분류는 `build.py`의 `CERTS`, 확인한 기출 게시글은 `sources.json`.
- 상단 메뉴: `전문자격`·`기술자격`(누르면 하위 메뉴가 가나다 오름차순으로 펼쳐짐) · `오답노트`(/wrong/) · `소개`. 모바일에서는 ☰ 버튼이 같은 메뉴를 연다(`assets/js/nav.js`).
- 검증: `python3 verify.py` → 문항 1720개, 정답 일치 1720/1720, 내부 링크 깨짐 0, 자격증 페이지 32개·분류 탭·메뉴 정렬·JSON-LD 주소 구조 대조
- 정답 근거: Q-Net 최종정답 PDF 전사본 `verify/official_answers.json`

## 폴더 구조

```
cert-cbt/
├─ index.html                 상위 허브(자격증 타일 8개 — 타일을 누르면 자격증 페이지로 이동, 교시 나열 없이 ‘N개 회차 · M문항’)
├─ broker/index.html          공인중개사 — 단계별 노출(② 연도 → ③ 차수 → 1교시부터 교시·과목 + 시작하기) + 시험 구성표 + 전체 회차 목록
├─ housing/index.html        주택관리사 — 수록 자격증 페이지(② 연도 → ③ 차수 → 1교시부터 교시·과목 + 시작하기)
├─ appraiser/index.html       감정평가사 — 수록 자격증 페이지(② 연도 → ③ 차수 → 1교시부터 교시·과목 + 시작하기, 2차는 ‘준비 중’ 행)
├─ admin/ labor/…             아직 수록 전 국가전문자격 — 시험 구성표 + 연도/차수 선택(수록 준비 중) + 기출 자료 현황
├─ labor/ taxacct/ customs/ …  Q-Net 국가전문자격 24종 전용 페이지(기출 자료 현황·이용 조건·연도→차수 흐름)
├─ arch/ elec/ eip/ com1/      국가기술자격 4종(시험 구성·연도/회차 선택, 자체 문제 준비 중)
├─ wrong/index.html           오답노트 전용 화면(localStorage 기록 → 자격·회차·과목별 목록·필터·풀이 진입)
├─ cbt.html                   CBT 응시 화면(타이머·OMR·채점)
├─ about.html privacy.html
├─ terms.html contact.html 404.html
├─ past/j37-1st/
│   ├─ index.html             회차 개요 + 정답표
│   ├─ realestate.html        부동산학개론 40문항 + 해설
│   └─ civil.html             민법 및 민사특별법 40문항 + 해설
├─ assets/css/style.css       디자인 시스템(라이트/다크, 반응형)
├─ assets/js/app.js           CBT 엔진(localStorage 저장)
├─ assets/js/nav.js           상단 메뉴(전문·기술자격 하위 메뉴·모바일 ☰·바깥 클릭/ESC 닫기)
├─ assets/js/wrong.js         오답노트 화면(저장된 오답 → 자격·회차·과목별 묶음·필터·진입 링크)
├─ assets/js/flow.js          단계별 노출 컨트롤러(연도 → 차수 → 교시·과목 + 시작하기, 해시 공유)
├─ assets/js/hub.js           허브 분류 탭(전문자격 기본 · 기술자격)
├─ sources.json               Q-Net 종목별 기출 게시글(문제지·최종정답)·이용조건 확인 기록
├─ assets/js/data.js          문제 데이터(빌드 산출물, 직접 수정 금지)
├─ data/j33-1st.json          문제 원본(제33회 1차 1교시 80)
├─ data/j34-1st.json          문제 원본(제34회 1차 1교시 80)
├─ data/j34-2nd.json          문제 원본(제34회 2차 1교시 중개사법 40 + 부동산공법 40)
├─ data/j34-2nd2.json         문제 원본(제34회 2차 2교시 공시·세법 40)
├─ data/j35-1st.json          문제 원본(제35회 1차 1교시)
├─ data/j35-2nd.json          문제 원본(제35회 2차 1교시 중개사법 40 + 부동산공법 40)
├─ data/j35-2nd2.json         문제 원본(제35회 2차 2교시 공시·세법 40)
├─ data/j36-1st.json          문제 원본(제36회)
├─ data/j36-2nd.json          문제 원본(제36회 2차 1교시 중개사법 40 + 부동산공법 40)
├─ data/j36-2nd2.json         문제 원본(제36회 2차 2교시 공시·세법 40)
├─ data/j37-1st.json          문제 원본(제37회 1차 1교시)
├─ data/j37-2nd.json          문제 원본(제37회 2차 1교시 중개사법 40 + 부동산공법 40)
├─ data/h27-1st.json          문제 원본(2024년 제27회 주택관리사 1차 1교시 80)
├─ data/h27-1st2.json         문제 원본(2024년 제27회 주택관리사 1차 2교시 민법 40)
├─ data/h26-1st.json          문제 원본(2023년 제26회 주택관리사 1차 1교시 80)
├─ data/h26-1st2.json         문제 원본(2023년 제26회 주택관리사 1차 2교시 민법 40)
├─ data/h28-1st.json          문제 원본(2025년 제28회 주택관리사 1차 1교시 80)
├─ data/h28-1st2.json         문제 원본(2025년 제28회 주택관리사 1차 2교시 민법 40)
├─ data/h25-1st.json          문제 원본(2022년 제25회 주택관리사 1차 1교시 80)
├─ data/h29-1st.json          문제 원본(2026년 제29회 주택관리사 1차 1교시 80)
├─ data/h29-1st2.json         문제 원본(2026년 제29회 주택관리사 1차 2교시 민법 40)
├─ data/a37-1st.json          문제 원본(2026년 제37회 감정평가사 1차 1교시 민법·경제학원론·부동산학원론 120)
├─ data/a37-1st2.json         문제 원본(2026년 제37회 감정평가사 1차 2교시 감정평가관계법규 40·회계학 40)
├─ build.py                   data/*.json → index·cbt·past 페이지·data.js·sitemap 생성
├─ verify.py                  문항 수·정답 전수 대조·링크·sitemap 자동 검증
├─ verify/official_answers.json  공단 최종정답 전사본(대조 기준)
├─ assets/js/ads.js           AdSense 슬롯 로더(설정만 채우면 동작, cbt.html 제외)
├─ benchmark_notes.md         유사 CBT 사이트 조사
└─ CONTENT_VERIFICATION.md    저작권·정답 대조 기록
```

## 빌드와 검증

```bash
cd sites/cert-cbt
python3 build.py --base https://eum-studio.github.io/Prize
python3 verify.py  --base https://eum-studio.github.io/Prize
```

`build.py`는 `data/*.json`을 읽어 `index.html`, `cbt.html`, `past/<회차>/*.html`, `assets/js/data.js`, `sitemap.xml`, `robots.txt`를 다시 만든다. 손으로 고친 HTML은 다음 빌드에서 덮어써지므로, 내용 수정은 `data/`에서 한다.

허브는 `build.py`의 `cert_tiles()`가 **자격증 타일만** 만들고, 타일은 `/<자격증>/`(`broker/`·`housing/`)으로 이동한다. 연도·차수 선택(② 연도 → ③ 차수 → 1교시부터 오름차순 교시·과목 + ‘시작하기’)은 `select_flow()`가 자격증 페이지에만 만들고, `assets/js/flow.js`가 단계별로 열고 닫는다. 처음에는 연도 선택지만 보이고, 차수 줄과 교시·과목은 `is-on` 클래스로 나중에 열린다. JS가 없으면 연도 선택지만 보이므로 자격증 페이지의 `전체 회차·교시 목록`(접힘)으로 모든 회차에 닿는다. ‘최근 회차 바로 풀기’ 코너와 회차 바로가기 버튼은 2026-12-16에 없앴다.

헤드리스 점검(`LD_LIBRARY_PATH=<chromium libs>` 필요):

```bash
python3 tools/browser_stepflow_check.py --root . --out ../../downloads/cbt-step-reveal  # 허브=자격증만·타일 이동, 단계별 노출(연도만→차수→교시·시작하기→cbt 진입)
python3 tools/measure_compact.py        --out ../../downloads/cbt-compact/after.json    # 여백·문서 높이 실측
python3 tools/browser_check.py          --root . --out /tmp/bcheck                      # 레이아웃·넘침·겹침
python3 tools/browser_flow_check.py     --root . --out /tmp/bflow                       # 응시·채점·머리 식히기 카드
```

## 로컬에서 보기

```bash
cd sites/cert-cbt
python3 -m http.server 8000
# 브라우저에서 http://localhost:8000/
```

`file://`로 열면 `data.js`는 동작하지만 일부 브라우저에서 경로가 어긋날 수 있으므로 로컬 서버 사용을 권합니다.

## 문제 추가·수정

1. `data/` 에 회차 JSON을 추가하거나 기존 JSON을 고칩니다.
2. `python3 build.py` 를 실행합니다.

```json
{
  "id": "j38-1st",
  "round": 38, "year": 2027, "label": "2027년 제38회",
  "title": "2027년 제38회 공인중개사 1차 1교시",
  "shortTitle": "제38회 공인중개사 1차",
  "date": "2027-10-30", "durationMin": 100, "questionCount": 80,
  "source": { "provider": "한국산업인력공단 Q-Net", "license": "공공누리 제1유형(출처표시)" },
  "subjects": [
    { "id": "realestate", "name": "부동산학개론", "count": 40, "passScore": 40,
      "questions": [
        { "no": 1, "unit": "부동산학 총론", "stem": "…발문…",
          "material": ["○ …","○ …"], "choices": ["①내용","②내용","③내용","④내용","⑤내용"],
          "answer": 2, "explain": "…해설…", "refs": ["민법 제187조"] }
      ] }
  ]
}
```

- `material`은 생략 가능. `answer`는 1부터 시작하는 보기 번호이고, 복수정답은 `answers: [2,5]`로 적습니다.
- `unit`은 단원별 정답률 집계에 쓰입니다.
- `cert`(자격증 id), `stageKey`(`1-1`·`2-1`·`2-2`)를 넣으면 허브·자격증 페이지의 순차 선택(연도·차수)과 교시 목록에 자동으로 분류됩니다.
- 해설 필드: `core`(핵심 이유 1~2줄, 없으면 explain 첫 문장 사용), `basis`(`[{"kind":"law","label":"민법 제103조"}]` 또는 `"case"`), `notes`(선지별 쟁점), `explain`(자세히 보기, 접힘), `refs`(basis가 없을 때 근거 칩으로 사용).
- 문항 수가 달라도 화면이 자동으로 맞춥니다.

## 배포 (GitHub Pages)

1. 도메인을 정한 뒤 `python3 build.py --base https://내도메인` 으로 canonical·sitemap을 갱신합니다.
2. 저장소 루트에 이 폴더를 올리거나, `cert-cbt`를 루트로 하는 저장소를 만들어 Pages를 켭니다.
3. `cbt.html`은 `robots.txt`에서 제외하고(중복 콘텐츠 방지), 기출·해설 정적 페이지로 검색 유입을 받습니다.

## 광고(AdSense)

`assets/js/ads.js`의 `CONFIG`에 `client`(ca-pub-…)와 `slot`을 넣으면 `.ad-slot` 슬롯이 켜지고 광고가 삽입된다. 슬롯은 랜딩 상단·중간, 회차 페이지 중간, 과목 페이지 상·하단에 있고, 모두 본문과 구분된 컨테이너이며 버튼과 떨어져 있다. **응시 화면(`cbt.html`)에는 광고를 넣지 않으며 `ads.js`도 로드하지 않는다.** `ads.txt`는 승인 후 한 줄 추가.

## 광고(AdSense) 붙이는 예전 방식

`.ad-slot` 컨테이너가 3곳에 있습니다(랜딩 상단, 회차 페이지 중간, 과목 해설 하단). 기본은 `display:none`이라 승인 전에는 아무것도 보이지 않습니다.

```html
<!-- 승인 후: 해당 페이지 </body> 앞에 1회 -->
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-XXXXXXXX" crossorigin="anonymous"></script>
```

```js
// assets/js/app.js 또는 각 페이지 하단: 슬롯을 켜고 광고를 삽입
document.querySelectorAll('.ad-slot').forEach(function (slot) {
  slot.classList.add('show');
  // <ins class="adsbygoogle" data-ad-client="ca-pub-…" data-ad-slot="…"></ins> 삽입 후
  // (adsbygoogle = window.adsbygoogle || []).push({});
});
```

문제 풀이 화면(`cbt.html`)에는 광고를 넣지 않았습니다. 학습 흐름을 끊지 않고, 오클릭 유도로 보일 여지를 없애기 위한 선택입니다.

## 개인정보

서버로 보내는 개인정보가 없습니다. 오답노트·북마크·정답률·테마는 브라우저 `localStorage`에만 저장됩니다.
