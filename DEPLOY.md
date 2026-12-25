# 배포·검색등록 절차 (남은 단계)

작성 2026-12-13. 사이트 파일은 `sites/cert-cbt/`에 있고, 로컬 git 저장소에 커밋까지 끝나 있다(`main` 브랜치, 커밋 2개).

## 1. 막힌 지점 (사용자 조치 필요)

```
$ gh repo create cert-cbt --public
GraphQL: Resource not accessible by integration (createRepository)
$ gh api -X POST /user/repos -f name=cert-cbt
403 "Resource not accessible by integration"
```

- `gh auth status` → `Eum-Studio` 계정 인증은 정상(GH_TOKEN).
- 그러나 Pickle의 GitHub 연결에 **저장소 생성 권한이 없고**, 계정에 기존 저장소가 0개라 push할 대상도 없다.
- 해결(둘 중 하나):
  1. github.com에서 빈 **public** 저장소 `cert-cbt` 생성(README/라이선스 없이), 또는
  2. https://github.com/apps/pickle/installations/new 에서 **저장소 생성 권한** 허용.

## 2. 저장소가 생기면 (약 3분)

```bash
cd sites/cert-cbt
git remote add origin https://github.com/Eum-Studio/Prize.git   # 이미 있으면 생략
git push -u origin main

# GitHub Pages 켜기 (main 브랜치 루트)
gh api -X POST repos/Eum-Studio/Prize/pages \
  -f 'source[branch]=main' -f 'source[path]=/' 
# 또는
gh api -X POST repos/Eum-Studio/Prize/pages -f build_type=legacy -f 'source[branch]=main' -f 'source[path]=/'
```

- `.nojekyll` 포함되어 있어 Jekyll 처리 없이 그대로 배포된다.
- 1~2분 뒤 확인:

```bash
curl -sI https://eum-studio.github.io/Prize/ | head -1          # 200
curl -sI https://eum-studio.github.io/Prize/past/j36-1st/civil.html | head -1
curl -s  https://eum-studio.github.io/Prize/assets/js/data.js | head -c 200
curl -s  https://eum-studio.github.io/Prize/sitemap.xml | grep -c "<loc>"   # 14
```

## 3. 검색엔진 등록

### Google Search Console (로그인 상태 확인됨)
- 이 브라우저는 **이상만 / dltkdaks1008@gmail.com** 으로 이미 로그인되어 있다(2026-12-13 확인).
- `https://search.google.com/search-console` → **웹사이트 추가** → **URL 접두어** 방식으로 `https://eum-studio.github.io/Prize/` 입력
- 소유권 확인: **HTML 태그** 방식을 고르면 `<meta name="google-site-verification" content="...">`가 발급된다. 그 값을 `build.py`의 `index_page()` head에 넣거나 `index.html`에 직접 추가 → push → Search Console에서 **확인** 클릭.
  - 대안: GitHub Pages라면 **HTML 파일** 업로드 방식도 가능(발급 파일을 사이트 루트에 두고 push).
- 확인 후 **Sitemaps**에 `sitemap.xml` 제출.

### 네이버 서치어드바이저 (완료 · 2026-12-13)
- 네이버는 로그인 단계에서 “이 환경에서는 로그인할 수 없어요”로 차단되어, **사용자가 폰에서 직접** 등록·소유확인·사이트맵 제출을 마쳤다.
- 등록 단위는 **호스트** `https://eum-studio.github.io`(경로 입력은 호스트로 정규화됨). 루트 허브 저장소 `eum-studio.github.io`가 이 호스트를 담당한다.
- 소유확인: **HTML 태그** 방식, 토큰 `cbdb818aa2982820022f46deac7fc4cd27b72416` — 루트 `index.html`과 `/Prize/index.html`(이 저장소 `build.py`의 `VERIFY["naver"]`) 양쪽에 동일하게 반영됨.
- 사이트맵: **`sitemap.xml` 제출 완료**(루트 기준, 루트 1 + `/Prize/` 14 = 15 URL). 루트·`/Prize/` 두 주소 모두 200이라 어느 쪽으로 제출해도 같은 내용이다.
- 수집 요청: 주요 URL(홈·회차 3·과목 6) 안내 완료.
- 상세 기록: `sites/root-hub/DEPLOY.md`.

### 두 메타태그를 한 번에 반영하는 방법
`build.py`의 `index_page()`에서 `page(...)` 호출에 `extra_head=` 인자를 넘기면 된다.

```python
verification = """<meta name="google-site-verification" content="발급값">
<meta name="naver-site-verification" content="발급값">
"""
write("index.html", page(title, desc, body, jsonld=jsonld, canonical="", exams=exams, extra_head=verification))
```

`verify.py`는 두 태그가 없으면 경고만 내고, 있으면 경고가 사라진다.

## 4. 배포 후 확인 체크리스트

- [ ] `https://eum-studio.github.io/Prize/` 200
- [ ] 회차 3개 페이지·과목 6개 페이지 200, 각 페이지 문항 수 40
- [ ] `assets/js/data.js` 로드(문제 풀이 동작)
- [ ] `robots.txt` → `Sitemap: https://eum-studio.github.io/Prize/sitemap.xml`
- [x] Search Console 소유확인 + sitemap 제출
- [x] 네이버 소유확인 + sitemap 제출 (사용자 폰에서 완료)
- [ ] AdSense 신청(승인 후 `assets/js/ads.js` CONFIG 채우기)
- [ ] 애드핏·쿠팡 파트너스 단위/링크 발급 후 `ads.js` CONFIG 채우기

---

## 배포 기록 (2026-12-13)

| 항목 | 결과 |
|---|---|
| 저장소 | https://github.com/Eum-Studio/Prize (public, main) |
| 배포 URL | https://eum-studio.github.io/Prize/ |
| Pages | 사용자가 Settings → Pages에서 main / (root) 활성화 |
| 검증 | index·cbt·회차 3·과목 6·sitemap·robots·data.js·CSS·OG 이미지 모두 200 |
| Google Search Console | URL 접두어 속성 등록 + HTML 태그 소유권 확인 완료, `sitemap.xml` 제출, 홈 URL 색인 생성 요청 |
| 네이버 서치어드바이저 | 호스트 등록 · HTML 태그 소유확인 · `sitemap.xml` 제출 **완료**(사용자 폰에서 진행) |
| 브랜드 | **기출이음** 적용(헤더 워드마크·title·og:site_name·WebSite JSON-LD의 `name`/`alternateName`) |
| 광고 구조 | `ads.js`에 AdSense · 카카오 애드핏 · 쿠팡 파트너스(공정위 대가성 안내문 자동) 설정 골격 추가 |

`google-site-verification` 값은 `build.py`의 `VERIFY["google"]`에, 네이버 토큰은 발급 후 `VERIFY["naver"]`에 넣고 `python3 build.py && git push` 하면 된다.

## 배포 기록 (2026-12-14) — 쿠팡 파트너스 다이나믹 배너

| 항목 | 결과 |
|---|---|
| 커밋 | `9e33fda` — `feat(partners): 쿠팡 파트너스 다이나믹 배너(id 1066289) 적용 — .partner-slot (cbt.html 제외)` |
| 배너 | `.partner-slot`에 `ads-partners.coupang.com/widgets.html?id=1066289&template=carousel&trackingCode=AF4000158` iframe, `.partner-widget` 140px 예약 |
| 대가성 문구 | "이 페이지의 추천 상품·배너는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다." |
| 무광고 원칙 | `cbt.html`에는 `ads.js`·`adsbygoogle` 0건 유지 |
| 자산 버전 | `ASSET_VER` 20261214a → 20261214b |
| 검증 | 문항 240·정답 240/240·깨진 링크 0 (경고 1건은 기존 j37 선지별 검토 미비) / 라이브 회차 페이지·ads.js 200 |

## 배포 기록 (2026-12-14) — GA4 태그 + 포털 노출 SEO

| 항목 | 결과 |
|---|---|
| 커밋 | `2532cb9` — `feat(analytics,seo): GA4 태그(G-CE0N0MQ63E) 전 페이지 삽입 + cbt.html title 브랜드 접두·keywords 메타, 개인정보처리방침 GA4 고지` |
| GA4 | `HEAD_COMMON`에 `GTAG_HEAD`를 붙이는 `head_common()` 도입 → 홈·회차 3·과목 6·`cbt.html`·정적 페이지 4곳까지 전 페이지에 삽입 |
| title | `cbt.html`만 `문제 풀이 | 기출이음 …` 이던 것을 `기출이음 | 문제 풀이 — …` 로 바꿔 전 페이지 브랜드 접두 통일 |
| keywords | `<meta name="keywords">`에 브랜드·시험명 반영 (`공인중개사 CBT` 표기는 verify의 구 브랜드 검사에 걸려 `공인중개사 시험`으로 표기) |
| JSON-LD | 홈 `WebSite`+`Organization`+`FAQPage`, 과목 페이지 `Quiz`+`BreadcrumbList` 유지 확인 |
| 개인정보처리방침 | 3항 첫 문장 수정(자체 광고 쿠키 없음 → GA4는 4항), 4항에 GA4 수집 고지 추가 |
| 검증 | `build.py` → `verify.py` 문항 240·정답 240/240·깨진 링크 0 (경고 1건은 기존 j37 선지별 검토 미비) |
| 라이브 | 홈·`cbt.html`·회차/과목 페이지 200, gtag.js 로드 200 |
| Search Console | `/Prize/` 속성에서 색인 생성 요청 완료(2026-12-14) |

## 배포 기록 (2026-12-16) — 상단 메뉴·자격증별 페이지·오답노트·자간 개편

| 항목 | 결과 |
|---|---|
| 커밋 | `9e651aa` — `feat(cbt): 상단 메뉴를 전문·기술자격 하위 메뉴로 개편 + 자격증별 페이지 8개 + 오답노트 전용 페이지(/wrong/) + 전 헤드라인 자간 미세 확대 + 결과 한 줄 복사` |
| 상단 메뉴 | `전문자격`·`기술자격`(하위 메뉴 가나다 오름차순, 버튼 클릭·바깥 클릭·ESC 닫힘, `aria-expanded`/`aria-controls`) · `오답노트`(/wrong/) · `소개`. 기존 `자격증`·`공인중개사`·`문제풀이` 삭제. 모바일은 ☰ 버튼(`assets/js/nav.js`) |
| 자격증 페이지 | `/broker/`(수록) · `/appraiser/`·`/housing/`·`/admin/`(국가전문자격) · `/arch/`·`/elec/`·`/eip/`·`/com1/`(국가기술자격). 각 페이지에 맞춤 헤드라인·시험 구성표(과목·문항·시간)·연도/회차 선택 영역 |
| 허브 타일 | 교시 나열 삭제, `4개 회차 · 560문항` 형식 + 준비 상태만. 타일 8개 모두 자격증 페이지 링크 |
| 오답노트 | `/wrong/` — `localStorage(cbt.wrong.v1)` 기록을 자격·회차·과목별로 묶고 전체/자격별/회차별/과목별 탭 + 자격·회차·과목 필터, `mode=wrong`·`mode=study`·문항 번호(`no=`) 진입. 빈 상태 안내. `robots.txt`에서 색인 제외 |
| 응시 화면 | 결과 버튼줄에 `결과 한 줄 복사`(`[기출이음 · 2024년 제35회 공인중개사 1차 1교시] 72.5점 · …/broker/` + `복사됨 ✓`·토스트) · `no`/`nos` 문항 필터 지원 |
| 자간 | 헤드라인 letter-spacing −0.03~−0.035em → −0.008~−0.018em로 미세 확대(본문·버튼은 그대로) |
| 시험 구성 출처 | 감정평가사·주택관리사·행정사 = Q-Net 시험정보/시행계획 공고, 건축기사·전기기사·정보처리기사 = Q-Net 종목정보·출제기준, 컴퓨터활용능력 1급 = 대한상공회의소 자격평가사업단. 국가기술자격은 시험문제 비공개(공단 2026-07-30 저작권 안내)라 ‘자체 문제 준비 중’으로 표기 |
| 검증 | `build.py` → `verify.py` 모두 통과(문항 560·정답 560/560·링크 0건·자격증 페이지 8개·메뉴 정렬·JSON-LD 72블록 주소 대조) |
| 브라우저 검증 | 1280×800·768×1024·390×844에서 드롭다운 열림/닫힘(바깥 클릭·ESC·다른 메뉴), 가나다 정렬, 하위 메뉴·타일 이동, 콘솔 오류 0건. 가짜 오답 기록으로 목록·필터·해설 진입(14번)·오답 모드 진입 확인. 모바일 가로 넘침 0px |
| 라이브 | `/`·`/broker/`·`/appraiser/`·`/housing/`·`/admin/`·`/arch/`·`/elec/`·`/eip/`·`/com1/`·`/wrong/`·`sitemap.xml`(35 URL)·`nav.js`·`wrong.js` 모두 200. 드롭다운·연도→차수 안내·결과 한 줄 복사 라이브 동작 확인 |
| 화면 | `downloads/cbt-before-*`(배포 전) / `downloads/cbt-after-*`·`cbt-nav-*`·`cbt-wrong-*`·`cbt-live-*`(배포 후) |

## 배포 기록 (2026-12-16) — 국가시험 전수조사 · 자격증 38종 · 공인자격 메뉴 · 허브 분류 탭

| 항목 | 결과 |
|---|---|
| 커밋 | `6547036` — `feat(cbt): 국가시험 저작권·기출 전수조사 후 자격증 38종(전문 28·기술 4·공인 6) 목록·전용 페이지 + 상단 메뉴 공인자격 + 허브 분류 탭(기본 전문자격)` |
| 조사 | Q-Net 국가전문자격 28종의 문제지·최종정답 게시글(첨부 PDF/ZIP/HWP)과 본문 이용조건(공공누리 “출처표시”=제1유형) 확인. 결과·차단 사유는 `CONTENT_VERIFICATION.md` 13장, 게시글 원본은 `sources.json` |
| 자격증 | 8 → 38종. 국가전문자격 28(Q-Net) · 국가기술자격 4 · 국가공인자격 6 |
| 상단 메뉴 | `전문자격`·`기술자격`·`공인자격`(세 분류 하위 메뉴, 가나다 오름차순) · `오답노트` · `소개` |
| 허브 | `자격증 선택` 아래 3분류 탭(기본 전문자격, `assets/js/hub.js`, JS 없으면 3분류 전부 펼침) |
| 전용 페이지 | 자격마다 기출 자료 현황(최근 5회차 문제지·최종정답 게시글)·이용 조건 문구·시험 구성·연도→차수 흐름 |
| 문항 | 560문항 그대로(오늘은 파싱·추가 없음 — 사용자 지시로 내일 이후) |
| 검증 | `build.py` → `verify.py` 문항 560·정답 560/560·링크 5,347개 깨짐 0·sitemap 65 URL·자격증 페이지 38·탭/메뉴 정렬 통과. `tools/hub_tabs_check.py` 신규(3해상도 탭 전환·하위 메뉴 28항목) `problems: []`, 기존 브라우저 점검 3종 `problems: []` |
| 라이브 | `/`·`/logistics/`·`/kacct/`·`/assets/js/hub.js`·`sitemap.xml` 200. 라이브 390·1280에서 기본 전문자격 28타일 → 기술자격 4 → 공인자격 6 전환, 콘솔 오류 0 |
| 화면 | `downloads/cbt-hub-tabs/`(default·tech·public·자격증 페이지 스크린샷, `report.json`) |

## 배포 기록 (2026-12-17) — 2025년 제36회 2차 1·2교시 120문항 추가 (누적 680문항)

| 항목 | 결과 |
|---|---|
| 커밋 | `2310264` — `feat(data): 2025년 제36회 공인중개사 2차 1교시 80·2차 2교시 40문항 추가 (누적 680문항, 정답 680/680)` |
| 문항 | `j36-2nd`(2차 1교시: 공인중개사법령 및 중개실무 1~40 · 부동산공법 41~80, 80문항, 100분) · `j36-2nd2`(2차 2교시: 부동산공시에 관한 법령 및 부동산 관련 세법 1~40, 40문항, 50분) = **120문항 신규**, 누적 680문항(10개 회차·교시, 4개 회차) |
| 출처 | Q-Net 공인중개사 문제지 artlSeq 5247125(2025.10.27 등록, `2025년 제36회 공인중개사 시험문제지.zip`) · 최종정답 artlSeq 5249925. 게시글 본문 공공누리 "출처표시"(제1유형) 확인. 이미지 PDF를 1.6배 렌더링해 판독·전사, 정답표는 3~4배 확대 판독해 `verify/official_answers.json`에 전사 |
| 해설 | 신규 120문항 전부 `core`·`basis`·`notes`(선지별 쟁점 5개)·`explain` 작성. `verify.py` `ref_ids`에 `j36-2nd`·`j36-2nd2` 추가 |
| 검증 | `build.py` → `verify.py`: 문항 680·정답 680/680·교시 오름차순(10개)·단계별 노출·교시별 문항 수 통과. 경고 3건은 기존(j37-1st·j34-1st·j34-2nd 선지별 쟁점 없음) |
| 브라우저 | `tools/browser_check.py` 38화면(390×844·1280×800, 신규 j36 페이지 8종 포함) `problems: []` — 콘솔 오류 0·겹침 0·가로 넘침 0·CBT 선지 5/5. `browser_stepflow_check.py` 30상태 `problems: []`(2025 → 2차에서 2-1·2-2 행 확인). `browser_flow_check.py` `problems: []`. 스크린샷 `/workspace/browser/cbt17/` |
| 허브 | 공인중개사 타일 `4개 회차 · 680문항` 자동 반영, `about.html` 680문항·제36회 2차 링크 갱신, `sitemap.xml` 신규 회차 페이지 포함 |
| 라이브 | `/`·`/broker/`·`/past/j36-2nd/`·`/past/j36-2nd/brokerage.html`·`/past/j36-2nd/publaw.html`·`/past/j36-2nd2/`·`/past/j36-2nd2/disclosure.html`·`sitemap.xml` 모두 200. `data.js` 누적 680문항 반영 확인 |

## 배포 기록 (2026-12-17) — 주택관리사 제29회 1차 120문항 수록 (누적 800문항) · 자격증 2종 체제

| 항목 | 결과 |
|---|---|
| 커밋 | `feat(data): 2026년 제29회 주택관리사 1차 1교시 80·2교시 40문항 추가 (누적 800문항, 정답 800/800)` |
| 문항 | `h29-1st`(1차 1교시: 회계원리 1~40·공동주택시설개론 41~80, 80문항, 100분) · `h29-1st2`(1차 2교시: 민법 1~40, 40문항, 50분) = **120문항 신규**, 누적 800문항(12개 회차·교시, 9개 회차) |
| 출처 | Q-Net 「기출문제 내려받기」 주택관리사(gId 59) 2026년 제29회 문제지(1교시 22면·2교시 12면 PDF, 1교시는 ZIP)와 최종정답(A형, 2면). 게시글 본문 공공누리 "출처표시"(제1유형) 확인 |
| 판독 | 문제지 PDF는 텍스트 층이 있으나 한글 띄어쓰기가 빠져 있어(글자 간격만 존재) 글자 위치 간격으로 복원하고, 줄바꿈이 낱말 중간에서 끊긴 지점만 Kiwi 띄어쓰기 모형으로 판단. 표 문항(7·9·10·11·12·15·16·21·24·26·28·34·36·39·40)은 표 구조에 맞게 `material`·`choices`를 다시 적음. 정답표는 300dpi로 확대 판독해 `verify/official_answers.json`에 전사 |
| 해설 | 신규 120문항 전부 `core`·`basis`·`notes`(선지별 쟁점 5개)·`explain` 작성. 근거는 회계기준(K-IFRS)·건축/설비 기준(KDS·KCS·NFTC)·민법 조문·대법원 판례로 표기 |
| 자격증 | `CERTS`의 `housing` 상태를 `open`으로 바꾸고, 수록 자격증 전용 페이지(연도 → 차수 → 교시·과목 + 시작하기, 교시별 학습 포인트·FAQ)를 `open_cert_page()`로 생성. `STAGE_ORDER`에 `1-2`(1차 2교시) 추가 |
| 검증 | `build.py` → `verify.py`: **문항 800 · 정답 800/800** · 교시 오름차순(12개) · 단계별 노출 · 교시별 문항 수(1차 1교시 80·1차 2교시 40) 통과. 경고 3건은 기존(j37-1st·j34-1st·j34-2nd 선지별 쟁점 없음) |
| 브라우저 | `tools/browser_check.py` **52화면**(390×844·1280×800, 신규 주택관리사 7화면 포함) `problems: []` — 콘솔 오류 0·겹침 0·가로 넘침 0. `browser_stepflow_check.py` 30상태 `problems: []`(허브 수록 타일 2개). `browser_flow_check.py` `problems: []` |
| 허브 | 공인중개사 `4개 회차 · 680문항` · 주택관리사 `1개 회차 · 120문항` 타일 자동 반영, `about.html` 800문항 안내로 갱신, `sitemap.xml`에 `housing/`·`past/h29-1st/`·`past/h29-1st/accounting.html`·`past/h29-1st/facility.html`·`past/h29-1st2/`·`past/h29-1st2/civil.html` 포함 |
| 상위 허브 | `sites/root-hub/build_hub.py` → 통합 `sitemap.xml` 117 URL(Prize 69·Blog 34·Games 13·루트 1) |
| 스크린샷 | `downloads/cbt-h29/`(자격증 페이지·순차 선택·과목 해설·CBT 화면, 390·1280) |
| 정정 | 민법 14번(불공정한 법률행위) 해설을 공단 정답(①)에 맞춰 다시 씀 — 절대적 무효라 법정추인 불가, 경솔·무경험은 대리인 기준. `fix(data): 민법 14번 해설 정정` |

## 배포 기록 (2026-12-18) — 2025년 제28회 주택관리사 1차 120문항 수록 (누적 920문항)

| 항목 | 결과 |
|---|---|
| 커밋 | `feat(data): 2025년 제28회 주택관리사 1차 1교시 80·2교시 40문항 추가 (누적 920문항, 정답 920/920)` 외 문서·표시 정정 |
| 문항 | `h28-1st`(1차 1교시: 회계원리 1~40·공동주택시설개론 41~80, 80문항, 100분) · `h28-1st2`(1차 2교시: 민법 1~40, 40문항, 50분) = **120문항 신규**, 누적 920문항(14개 회차·교시, 6개 회차·자격) |
| 출처 | Q-Net 「기출문제 내려받기」 주택관리사(gId 59) 2025년 제28회 1차 문제지(artlSeq 5238524, 1교시 21면·2교시 12면 PDF)와 최종정답(A형, artlSeq 5247124). 게시글 본문 공공누리 "출처표시"(제1유형) 확인 |
| 판독 | 문제지 PDF의 텍스트 층에서 글자 위치 간격으로 띄어쓰기를 복원하고, 줄바꿈이 낱말 중간에서 끊긴 지점은 Kiwi 띄어쓰기 모형으로 판단. 표·도해 문항 24개는 구조에 맞게 `material`·`choices`를 다시 적음. 정답표는 300dpi 이미지로 확대 판독해 `verify/official_answers.json`에 전사 |
| 해설 | 신규 120문항 전부 `core`·`basis`·`notes`(선지별 쟁점 5개)·`explain` 작성. 근거는 회계기준(K-IFRS)·감사기준서·건축/설비 기준(KDS·KCS·NFTC)·민법 조문·대법원 판례로 표기 |
| 표시 정정 | 회차·과목 정적 페이지의 title/h1·crumb·JSON-LD가 '공인중개사'로 고정돼 있던 문제를 자격명 기준으로 수정(주택관리사 제28·29회 페이지 포함). 허브 통계·설명을 전체 합산(2자격·920문항·6회차)으로 수정. `verify.py` `STAGE_ORDER`에 `1-2` 추가, `ref_ids`에 `h28-1st`·`h28-1st2` 추가 |
| 검증 | `build.py` → `verify.py`: **문항 920 · 정답 920/920** · 교시 오름차순(14개) · 단계별 노출 · 교시별 문항 수 통과. 경고 3건은 기존(j37-1st·j34-1st·j34-2nd 선지별 쟁점 없음) |
| 브라우저 | `tools/browser_check.py` **64화면**(390×844·1280×800, 신규 h28 6화면 포함) `problems: []` — 콘솔 오류 0·겹침 0·가로 넘침 0·CBT 선지 5/5. `browser_stepflow_check.py` 30상태 `problems: []`. `browser_flow_check.py` `problems: []`. 스크린샷 `/workspace/browser/cbt18/`·`cbt18-step/`·`cbt18-flow/` |
| 허브 | 주택관리사 타일 `2개 회차 · 240문항` 자동 반영, 허브 통계 `수록 자격 2 · 수록 문항 920 · 회차 6`, `about.html`·`README.md` 920문항 갱신, `sitemap.xml`에 h28 5개 URL 포함 |
| 라이브 | `/`·`/housing/`·`/past/h28-1st/`·`/past/h28-1st/accounting.html`·`/past/h28-1st/facility.html`·`/past/h28-1st2/`·`/past/h28-1st2/civil.html`·`/past/h29-1st/`·`sitemap.xml` 200 확인 |
| 배포 방식 | PC 응시 화면 첫 화면 선지 배치를 위해 문제 카드 여백을 조금 줄임(`ASSET_VER 20261218a`) |

## 배포 기록 (2026-12-19) — 2026년 제37회 공인중개사 2차 1교시 80문항 수록 (누적 1000문항)

| 항목 | 결과 |
|---|---|
| 커밋 | `feat(data): 2026년 제37회 공인중개사 2차 1교시 80문항 추가 (누적 1000문항, 정답 1000/1000)` |
| 문항 | `j37-2nd`(2차 1교시: 공인중개사법령 및 중개실무 1~40 · 부동산공법 41~80, 80문항, 100분) = **80문항 신규**, 누적 1000문항(15개 회차·교시, 6개 회차·자격) |
| 출처 | Q-Net 「기출문제 내려받기」 공인중개사(gId 08) 2026년 제37회 시험문제지(artlSeq 5281124, 2026.11.02 등록, zip 안 2차 1교시 PDF 12면)와 최종정답(artlSeq 5283337, 2026.12.02 등록, 2차 1교시 1~80번). 두 게시글 본문 공공누리 "출처표시"(제1유형) 확인 |
| 판독 | 문제지 PDF가 글자 외곽선 벡터(VML) PDF여서 텍스트 층이 없다 — 200dpi 렌더링 12면을 판독해 전사하고, 외부 전사본은 공식 문제지 이미지와 문항별 대조. 정답표는 300dpi 이미지로 확대 판독해 `verify/official_answers.json`에 전사 |
| 해설 | 신규 80문항 전부 `unit`·`core`·`basis`(법령·판례)·`notes`(선지별 쟁점 5개)·`explain` 작성. 근거는 공인중개사법·부동산 거래신고법·국토계획법·도시개발법·도시정비법·주택법·건축법·농지법 조문과 대법원 판례 |
| 교시 선택 | 2026년 2차 패널에 2차 1교시 행과 함께 '2차 2교시는 준비 중입니다' 행(`data-missing="1"`)을 표시하도록 `build.py` 보완 |
| 검증 | `build.py` → `verify.py`: **모두 통과 · 문항 1000개 · 정답 일치 1000/1000** · 교시 오름차순(15개) · 단계별 노출 · 교시별 문항 수·표기 통과. 경고 3건은 기존(j37-1st·j34-1st·j34-2nd 선지별 쟁점 없음) |
| 허브 | 공인중개사 타일 `4개 회차 · 760문항`·주택관리사 `2개 회차 · 240문항` 자동 반영, 허브 통계 `수록 자격 2 · 수록 문항 1000 · 회차 6`, `about.html`·`README.md` 1000문항 갱신, `sitemap.xml`에 j37-2nd 3개 URL 포함 |

## 배포 기록 (2026-12-20) — 2026년 제37회 감정평가사 1차 2교시 80문항 + 공인중개사 2차 2교시 40문항 수록 (누적 1120문항)

| 항목 | 결과 |
|---|---|
| 커밋 | `feat(data): 2026년 제37회 감정평가사 1차 2교시 80·공인중개사 2차 2교시 40문항 추가 (누적 1120문항, 정답 1120/1120)` (`67bbc8b`, `16a502f..67bbc8b`) |
| 문항 | `j37-2nd2`(2차 2교시: 부동산공시에 관한 법령 및 부동산 관련 세법 40문항, 50분) · `a37-1st2`(감정평가사 1차 2교시: 감정평가관계법규 40·회계학 40, 80문항, 80분) = **120문항 신규**, 누적 **1120문항**(17개 회차·교시, 7개 회차·자격) |
| 출처 | Q-Net 공인중개사(gId 08) 제37회 문제지 artlSeq 5281124·최종정답 5283337(2차 2교시 1~40번) / 감정평가사(gId 60) 제37회 1차 문제지 artlSeq 5258924(2026.08.10 등록)·최종정답 5262739(`[붙임] 감정평가사 1차 최종 정답.hwp`). 게시글 본문 공공누리 "출처표시"(제1유형) 확인 |
| 판독 | 공인중개사 2차 2교시: 2차 1교시와 같은 벡터 PDF 200dpi 판독 + 정답표 300dpi 확대 판독. 감정평가사 1차 2교시: 텍스트 PDF 28면을 문항 번호 기준으로 나눠 전사하고 외부 전사본(q-test.kr)과 대조, 최종정답 HWP의 정답표 이미지 판독(공식 최종정답과 달랐던 12번은 공식 ③을 따름) |
| 해설 | 신규 120문항 전부 `unit`·`core`·`basis`·`notes`(선지별 쟁점 5개)·`explain` 작성. 감정평가관계법규는 국토계획법·부동산 가격공시법·감정평가법·국유재산법·건축법·공간정보법·부동산등기법·도시정비법·동산채권담보법 조문, 회계학은 K-IFRS 기준서를 근거로 표기 |
| 함께 고친 것 | `appraiser`를 `status: open`으로 바꿔 `/appraiser/` 전용 페이지 생성, `select_flow`의 ‘준비 중’ 행을 `STAGE_ORDER` 위치에 맞춰 일반화(2026년 1차 1교시 행), 허브·about·README 합산(3자격·7회차·1120문항), footer ‘제37회 민법’ 링크를 공인중개사 1차 1교시 기준으로 고정, `verify.py`(`ref_ids`·허브 첫 타일 가나다순·자격증별 `check_flow_order`·CERTS 기준 `check_stage_totals`) |
| 검증 | `build.py` → `verify.py`: **모두 통과 · 문항 1120개 · 정답 일치 1120/1120** · 내부 링크 7027개 깨짐 0 · sitemap 82 URL · 교시 오름차순(17개) · 단계별 노출(12개) · JSON-LD 190블록 주소 대조 통과. 경고 3건은 기존(j37-1st·j34-1st·j34-2nd 선지별 쟁점 없음) |
| 브라우저 | `tools/browser_check.py` **94화면**(390×844·1280×800, 신규 a37-1st2·j37-2nd2 12화면 포함): `{"checked":94,"problems":[]}` — 콘솔 오류 0·겹침 0·가로 넘침 0. 참고: 390px에서 감정평가사 관계법규 1번처럼 긴 5지선다 문항은 첫 화면에 선지 3/5만 노출(가독성 유지, `notes`로 기록). `browser_stepflow_check.py` 39상태 `problems: []`(허브 타일 클릭→appraiser, `/appraiser/` 2026·1차 1·2교시 행, 2026·2차 준비 중, `/broker/` 2026·2차 두 교시). `browser_flow_check.py` `problems: []`. 스크린샷 `/workspace/browser/cbt20/`·`cbt20-step/`·`cbt20-flow/` |
| 허브(루트) | `sites/root-hub`: 통합 `sitemap.xml` **147 URL**(루트1·Prize82·Blog44·Games20, 142→147), 루트 `index.html` 기출이음 카드·바로가기를 1120문항·신규 회차로 갱신 — `48652b4 chore(hub): 기출이음 12/20 감정평가사 1차 2교시·공인중개사 2차 2교시 5개 URL 반영, 허브 카드 1120문항 갱신 (142→147 URL)` |
| 라이브 | 모두 **200**: `/Prize/`(수록 자격 3·1120문항), `/Prize/appraiser/`, `/Prize/past/a37-1st2/`·`apprlaw.html`·`accounting.html`, `/Prize/past/j37-2nd2/`·`disclosure.html`, `/Prize/broker/`(j37-2nd2 시작하기 50분), `/Prize/sitemap.xml`, 루트 `sitemap.xml`(147 URL) |
| IndexNow | 키 `73ba1530b4b331a1c4fd6fd880718d37`로 변경·신규 12개 URL 통보 → HTTP **200** |

## 배포 기록 (2026-12-21) — 2024년 제27회 주택관리사 1차 1교시 80문항 수록 (누적 1200문항)

| 항목 | 결과 |
|---|---|
| 커밋 | `feat(data): 2024년 제27회 주택관리사 1차 1교시 80문항 추가 (누적 1200문항, 정답 1200/1200)` (`29bf628`) |
| 문항 | `h27-1st`(1차 1교시: 회계원리 1~40 · 공동주택시설개론 41~80, 80문항, 100분) = **80문항 신규**, 누적 **1200문항**(18개 회차·교시, 8개 회차·자격) |
| 출처 | Q-Net 「기출문제 내려받기」 주택관리사(gId 59) 2024년 제27회 1차 문제지(artlSeq 5213488, 1교시 PDF 20면)와 최종정답내역(artlSeq 5213518, A형 1교시 1~80번). 두 게시글 본문 공공누리 "출처표시"(제1유형) 확인 |
| 판독 | 텍스트 층 글자 간격(3pt 초과)으로 띄어쓰기를 복원하고, 표·도해 문항 17개(2·4·5·6·8·13·17·19·21·24·30·31·32·35·36·37·40)는 구조에 맞게 `stem`·`material`·`choices`를 다시 적음. 정답표는 최종정답 PDF를 300dpi 이미지로 확대 판독해 `verify/official_answers.json`의 `h27-1st`에 전사 |
| 해설 | 신규 80문항 전부 `unit`·`core`·`basis`·`notes`(선지별 쟁점 5개)·`explain` 작성. 회계원리는 K-IFRS 기준서·개념체계·감사기준서를, 시설개론은 KDS·KCS·KS·소방청 고시(NFPC 608)·수도법 시행규칙·도시가스사업법 시행규칙·건축물방화구조규칙을 근거로 표기 |
| 표시 | `build.py` 주택관리사 note를 3개 회차(320문항)로 갱신, `about.html`·`README.md` 합산(3자격·8회차·1200문항) 갱신, `verify.py` `ref_ids`에 `h27-1st` 추가, `tools/browser_check.py`에 h27 4화면 추가 |
| 검증 | `build.py` → `verify.py`: **모두 통과 · 문항 1200개 · 정답 일치 1200/1200** · 내부 링크 7370개 깨짐 0 · sitemap 85 URL · 교시 오름차순(cbt 선택기 18개) · 단계별 노출(시작하기 12개) · JSON-LD 196블록 주소 대조 통과. 경고 3건은 기존(j37-1st·j34-1st·j34-2nd 선지별 쟁점 없음) |
| 브라우저 | `tools/browser_check.py` **102화면**(390×844·1280×800, 신규 h27 4화면 포함): `{"checked":102,"problems":[]}` — 콘솔 오류 0·겹침 0·가로 넘침 0. `browser_stepflow_check.py` 39상태 `problems: []`. `browser_flow_check.py` `problems: []`. 주택관리사 2024년 흐름 별도 점검(390·1280): 2024 선택 → 1차 패널(1교시 시작하기→`cbt.html?exam=h27-1st`, 2교시는 '준비 중' 행) → 응시 첫 화면 5지선다·콘솔 오류 0·가로 넘침 0. 스크린샷 `/workspace/browser/cbt21/`·`cbt21-step/`·`cbt21-flow/` |
| 허브 | 주택관리사 타일 `3개 회차 · 320문항`, 허브 통계 `3자격 · 8회차 · 1200문항`, 자격증 페이지 2024년 제27회 1차 1교시 시작하기(100분)·2교시 '준비 중' 행 자동 반영, `sitemap.xml`에 h27 3개 URL 포함 |
| 라이브 | 모두 **200**: `/Prize/`(1200문항), `/Prize/housing/`, `/Prize/past/h27-1st/`·`accounting.html`·`facility.html`, `/Prize/sitemap.xml`(85 URL), `/Prize/assets/js/data.js`(h27-1st), `/Prize/about.html` |
| 루트 허브 | `sites/root-hub`: 통합 `sitemap.xml` **152 URL**(루트1·Prize85·Blog46·Games20)에 h27 3개 URL 포함 확인, 루트 `index.html` 기출이음 카드를 1200문항·제27~29회로 갱신 — `2950e7b chore(hub): 기출이음 12/21 주택관리사 제27회 1차 1교시 반영 — 허브 카드 1200문항·제27~29회 갱신 (통합 sitemap 152 URL)` |
| IndexNow | 키 `73ba1530b4b331a1c4fd6fd880718d37`로 변경·신규 9개 URL 통보(허브·housing·h27 3페이지·about·양쪽 sitemap·루트) → HTTP **200** |

## 배포 기록 (2026-12-22) — 2024년 제27회 주택관리사 1차 2교시 40문항 수록 (누적 1240문항)

| 항목 | 결과 |
|---|---|
| 커밋 | `feat(data): 2024년 제27회 주택관리사 1차 2교시 40문항 추가 (누적 1240문항, 정답 1240/1240)` (`3c4f14c`) |
| 문항 | `h27-1st2`(1차 2교시: 민법 1~40, 40문항, 50분) = **40문항 신규**, 누적 **1240문항**(19개 회차·교시, 9개 회차·자격) |
| 출처 | Q-Net 「기출문제 내려받기」 주택관리사(gId 59) 2024년 제27회 1차 문제지(artlSeq 5213488, 2교시 PDF 13면)와 최종정답내역(artlSeq 5213518, A형 2교시 1~40번). 두 게시글 본문 공공누리 "출처표시"(제1유형) 확인 |
| 판독 | 텍스트 층 글자 간격(3pt 초과)으로 띄어쓰기를 복원(`work/qnet/h27/l2.json`→`q2.json`). 표·도해 문항 없이 40문항 모두 텍스트로 전사. 정답표는 최종정답 PDF를 300dpi 이미지로 확대 판독해 `verify/official_answers.json`의 `h27-1st2`에 전사(40/40 일치, 공개 해설 정답과도 교차 확인) |
| 해설 | 신규 40문항 전부 `unit`·`core`·`basis`(민법·헌법·민사소송법·부동산등기법·상법·광업법 조문, 대법원·헌법재판소 판례)·`notes`(선지별 쟁점 5개)·`explain` 작성. 논쟁적 지문은 판례 원문으로 확인(예: 대전제·가등기 2000다51285, 소수지분권자 2018다287522, 공유 특정부분 처분 91다1596, 지상권 분리처분 2006다6126, 대물변제예약 65다610, 착오 2006다41457) |
| 표시 | `build.py` 주택관리사 note를 제27~29회 1차 2교시 120문항으로 갱신, `about.html`·`README.md` 합산(3자격·9회차·1240문항) 갱신, `verify.py` `ref_ids`에 `h27-1st2` 추가, `tools/browser_check.py`에 h27-1st2 3화면 추가 |
| 검증 | `build.py` → `verify.py`: **모두 통과 · 문항 1240개 · 정답 일치 1240/1240** · 내부 링크 7638개 깨짐 0 · sitemap 87 URL · 교시 오름차순(cbt 선택기 19개) · 단계별 노출(시작하기 12개) · JSON-LD 200블록 주소 대조 통과. 경고 3건은 기존(j37-1st·j34-1st·j34-2nd 선지별 쟁점 없음) |
| 브라우저 | `tools/browser_check.py` **108화면**(390×844·1280×800, 신규 h27-1st2 3화면 포함): `{"checked":108,"problems":[]}` — 콘솔 오류 0·겹침 0·가로 넘침 0. `browser_stepflow_check.py` 39상태 `problems: []`. `browser_flow_check.py` `problems: []`. 주택관리사 2024년 흐름 별도 점검(390·1280): 2024 선택 → 1차 패널(1교시·2교시 모두 시작하기, 2교시→`cbt.html?exam=h27-1st2`) → 응시 첫 화면 5지선다·콘솔 오류 0·가로 넘침 0 |
| 허브 | 주택관리사 타일 `3개 회차 · 360문항`, 허브 통계 `3자격 · 9회차 · 1240문항`, 자격증 페이지 2024년 제27회 1차 1·2교시 시작하기 자동 반영, `sitemap.xml`에 h27-1st2 2개 URL 포함 |
| 라이브 | `/Prize/`(1240문항), `/Prize/housing/`(360문항), `/Prize/past/h27-1st2/`·`civil.html`, `/Prize/sitemap.xml`(87 URL), `/Prize/assets/js/data.js`(h27-1st2), `/Prize/about.html` — 200 확인 |
| 루트 허브 | `sites/root-hub`: 통합 `sitemap.xml` **157 URL**(루트1·Prize87·Blog48·Games21)로 갱신(Prize h27-1st2 2개 URL 포함), 루트 `index.html` 기출이음 카드를 1240문항·제27~29회 1차 1·2교시로 갱신 — `5d7765a chore(hub): 기출이음 12/22 주택관리사 제27회 1차 2교시 반영 … (통합 sitemap 157 URL)` |
| IndexNow | 키 `73ba1530b4b331a1c4fd6fd880718d37`로 변경·신규 9개 URL(루트·통합 sitemap·Prize 허브·sitemap·housing·h27-1st2 2페이지·about·cbt) 통보 → HTTP **200** |


## 배포 기록 (2026-12-22) — 2023년 제26회 주택관리사 1차 1·2교시 120문항 수록 (누적 1360문항) + 자격 소개·하단 안내 전체 자격 포괄

| 항목 | 결과 |
|---|---|
| 커밋 | `feat(data): 2023년 제26회 주택관리사 1차 1·2교시 120문항 추가 (누적 1360문항, 정답 1360/1360)` (`7121dac`) |
| 문항 | `h26-1st`(1차 1교시: 회계원리 1~40·공동주택시설개론 41~80, 80문항, 100분) + `h26-1st2`(1차 2교시: 민법 1~40, 40문항, 50분) = **120문항 신규**(2개 교시), 누적 **1360문항**(21개 회차·교시, 허브 기준 9개 회차) |
| 출처 | Q-Net 「기출문제 내려받기」 주택관리사(gId 59) 2023년 제26회 1차 문제지(artlSeq 5212140, 1교시 PDF 22면·2교시 PDF 13면, A형)와 최종정답내역(artlSeq 5212246, A형 1교시 1~80·2교시 1~40). 두 게시글 본문 공공누리 "출처표시"(제1유형) 확인. 시행일 2023-07-08 |
| 판독 | 텍스트 층 글자 간격(3pt 초과)으로 띄어쓰기를 복원(`work/qnet/h26/l1.json`→`q1.json`, `l2.json`→`q2.json`). 표·도해 문항 21개(1교시 3·7·9·10·11·13·17·23·26·28·29·32·33·34·35·36·40·54·72·80, 2교시 13)는 원문 구조에 맞게 `stem`·`material`·`choices`를 다시 적었다(`work/qnet/h26/make_data_h26.py`의 `OVERRIDE_1`·`OVERRIDE_2`). 정답표는 최종정답 PDF를 300dpi로 확대 판독해 `verify/official_answers.json`의 `h26-1st`(80)·`h26-1st2`(40)에 전사, 공개 정답표(기추리 2023 정답표)와 120/120 일치 확인 |
| 해설 | 신규 120문항 전부 `unit`·`core`·`basis`(K-IFRS 기준서·개념체계·민법 조문·판례·KCS/KDS·소방시설법령·수도법 시행규칙 등)·`notes`(선지별 쟁점 5개)·`explain` 작성. 정답표 대조 중 해설 문구가 다른 선지를 가리킨 회계원리 2·18·19·28번은 원문·공식 정답을 다시 확인해 고쳤다 |
| 표시 | `build.py` 주택관리사 note(제26~29회 1차 1교시 320문항·제26~29회 1차 2교시 160문항), `about.html`·`README.md` 합산(주택관리사 480문항, 누적 1360문항), `verify.py` `ref_ids`에 `h26-1st`·`h26-1st2` 추가, `tools/browser_check.py`에 h26 7화면 추가 |
| 지시 반영 | 메인 자격 목록 타일 `desc` 32종과 자격증 상세페이지 `headline` 32종을 자격증 공식 소개·시험 시행 목적 한 줄로 정리(수록 3종: 감정평가사 "부동산 가치평가를 위한 자격" / "부동산 가치평가를 위한 감정평가사 기출", 공인중개사 "부동산 중개업을 위한 자격" / "부동산 중개업을 위한 공인중개사 기출", 주택관리사 "공동주택 관리를 위한 자격" / "공동주택 관리를 위한 주택관리사 기출"). 허브 하단 안내를 '공인중개사 교시 구성'에서 '수록 자격 시험 구성'으로 바꾸어 감정평가사·공인중개사·주택관리사 전 교시 표로 확대, FAQ·본문 문단·푸터 브랜드 문구(공공누리 문구 오타 '제 #1유형' → '제1유형(출처표시)')·푸터 회차 링크(자격명 표시)·`cbt.html` 안내 문구를 전체 수록 자격 포괄로 수정, `assets/css/site.css` 푸터 열 너비 조정 |
| 검증 | `build.py` → `verify.py`: **모두 통과 · 문항 1360개 · 정답 일치 1360/1360** · 내부 링크 8283개 깨짐 0 · sitemap 92 URL · 교시 오름차순(cbt 선택기 21개) · 단계별 노출(시작하기 12개) 통과. 경고 3건은 기존(j37-1st·j34-1st·j34-2nd 선지별 쟁점 없음) |
| 브라우저 | `tools/browser_check.py` **122화면**(390×844·1280×800, 신규 h26 7화면 포함): `{"checked":122,"problems":[]}` — 콘솔 오류 0·겹침 0·가로 넘침 0. `browser_stepflow_check.py` 39상태 `problems: []`. `browser_flow_check.py` `problems: []`. |
| 스크린샷 | `browser/cbt26-shots/` — `hub_m_tiles.png`·`hub_pc_tiles.png`(메인 자격 목록 박스), `hub_m_stage_section.png`·`hub_pc_stage_section.png`(하단 '수록 자격 시험 구성'), `hub_pc_bottom.png`(푸터), `housing_m_top.png`·`housing_pc_top.png`(주택관리사 상세 헤드라인), `broker_*.png`·`appraiser_*.png`, `h26-1st_*_top.png` |
| 허브 | 감정평가사 타일 `1개 회차 · 80문항`, 공인중개사 `4개 회차 · 800문항`, 주택관리사 `4개 회차 · 480문항`, 허브 통계 `3자격 · 9회차 · 1360문항`, `sitemap.xml` 92 URL(h26-1st 3 + h26-1st2 2 추가) |
| 라이브 | 모두 **200**: `/Prize/`(1360문항), `/Prize/housing/`, `/Prize/past/h26-1st/`·`accounting.html`·`facility.html`, `/Prize/past/h26-1st2/`·`civil.html`, `/Prize/assets/js/data.js`(h26-1st2), `/Prize/about.html`, `/Prize/sitemap.xml`(92 URL, h26 5 URL), `/Prize/cbt.html` |
| 루트 허브 | `sites/root-hub`: 통합 `sitemap.xml` **162 URL**(루트1·Prize92·Blog48·Games21)로 갱신, 루트 `index.html` 기출이음 카드를 1360문항·제26~29회 1차 1·2교시로 갱신 — `d883ea3 chore(hub): 기출이음 12/22 주택관리사 제26회(2023) 1차 1·2교시 반영 … (통합 sitemap 162 URL)` |
| IndexNow | 키 `73ba1530b4b331a1c4fd6fd880718d37`로 변경·신규 14개 URL(루트·통합 sitemap·Prize 허브·sitemap·broker·appraiser·housing·h26 5페이지·about·cbt) 통보 → HTTP **200** |
| 스튜디오 | `mini-app call 37b02b63-def3-4f91-bf42-23e14ee67f41 GET api/load` → `cbt_questions` **1360**·`cbt_verified` **1360**·`rounds` 21·`links` 8283·`verify_ok` true, 목록에 `h26-1st`(80)·`h26-1st2`(40) 자동 반영 확인 |

## 배포 기록 (2026-12-22) — 공통 OG 썸네일 전 자격증 포괄 교체 + 하단 푸터 '기출·해설' 자격증별 선택

| 항목 | 결과 |
|---|---|
| 커밋 | `7a38a89` `feat(cert-cbt): OG 썸네일 전 자격증 포괄 교체 + 푸터 '기출·해설' 자격증별 선택 링크 개편` |
| OG 이미지 | `assets/img/og.png`(1200×630, 65,660B) 새로 제작 — `기출이음` / `국가자격 기출문제 CBT` / `공인중개사 · 주택관리사 · 감정평가사 외 다수` / `전문자격 28종 · 기술자격 4종` / `문제·정답·문항별 해설·선지별 검토` / `실전 CBT·자동 채점·오답노트·무료` / `eum-studio.github.io/Prize`. 기존 '공인중개사 1차 기출문제 · 제35·36·37회 240문항' 문구 제거. `tools/make_og.py`를 Pretendard(ExtraBold/Bold/Medium, `tools/fonts/`) 기반으로 갱신 |
| 캐시 버스팅 | 전 페이지 `og:image`·`twitter:image` → `…/assets/img/og.png?v=2` (`build.py` `OG_VER="2"`), `twitter:title`/`twitter:description`/`twitter:image` 추가, `cbt.html` 공유 메타 추가 |
| 푸터 | 하단 '기출·해설' 열: 연도·회차 23개 나열 → `감정평가사`/`공인중개사`/`주택관리사` 자격증별 선택 링크(`appraiser/`·`broker/`·`housing/`). '자격증' 열의 중복 자격 링크 정리, 정적 페이지(about/privacy/terms/contact) 푸터·에셋 버전 동기화, `footer-grid` 열 비율 조정(1.5/.85/.75/.8/.95fr), `ASSET_VER="20261222a"` |
| 검증 | `build.py` → `verify.py`: **모두 통과 · 문항 1360개 · 정답 일치 1360/1360** · 푸터 '기출·해설' 자격증별 링크 93페이지 확인 · OG 썸네일 1200×630·?v=2 메타 확인. `tools/browser_check.py` **122화면**: `{"checked":122,"problems":[]}` (콘솔 오류·가로 넘침·겹침 0) |
| 라이브 | **200**: `/Prize/`, `about.html`, `cbt.html`, `housing/`, `broker/`, `appraiser/`, `past/h26-1st/`, `assets/img/og.png?v=2`(65,660B, SHA-256 로컬과 일치), `assets/css/site.css`. 라이브 HTML의 `og:image ?v=2`·푸터 자격증별 링크 반영 확인 |
| 스크린샷 | `browser/og_all_certs_1200x630.png`(새 OG 원본), `browser/og_all_certs_render.png`, `browser/og_preview_chat_m.png`(채팅 미리보기), `browser/footer_by_cert_m.png`·`footer_by_cert_pc.png`(푸터), `footer_by_cert_m_about.png`·`_housing.png`·`_past.png`, `browser/footer_check/`(전후 비교) |


## 배포 기록 (2026-12-23) — 2026년 제37회 감정평가사 1차 1교시 120문항 수록 (누적 1480문항)

| 항목 | 결과 |
|---|---|
| 커밋 | `feat(data): 2026년 제37회 감정평가사 1차 1교시 120문항 추가 (누적 1480문항, 정답 1480/1480)` (`ddf7cc3`) |
| 문항 | `a37-1st`(1차 1교시: 민법 1~40·경제학원론 41~80·부동산학원론 81~120, 120문항, 120분) = **120문항 신규**, 누적 **1480문항**(22개 회차·교시, 허브 기준 9개 회차) |
| 출처 | Q-Net 「기출문제 내려받기」 감정평가사(gId 60) 2026년 제37회 1차 1교시 문제지(artlSeq 5258924, PDF 38면, fileSeq 2253620)와 최종정답(artlSeq 5262739, HWP fileSeq 2256457). 두 게시글 본문 공공누리 "출처표시"(제1유형) 확인. 시행일 2026-04-04 |
| 판독 | 문제지 PDF 텍스트 층을 공개 문제지 HTML과 정규화 대조해 전사(Q46 보수행렬·Q47 표는 `material`로 수록). 정답표는 최종정답 HWP에 든 과목별 정답 이미지(민법·경제학원론·부동산학원론)를 2배 확대 판독해 `verify/official_answers.json`의 `a37-1st`에 전사(120/120). 공개 문제지 표기 정답과 다른 1문항(1번 — 공개 ④, 공식 ②, 헌법 제76조 긴급명령은 법원이 될 수 없음)은 공식 최종정답 ②를 채택. 52번은 공단이 1~5번 모두를 정답으로 처리한 복수정답(`answers: [1,2,3,4,5]`) |
| 해설 | 신규 120문항 전부 `unit`·`core`·`basis`(민법 조문·대법원 판례, 경제학원론 이론·수식, 부동산학원론 관계법령·감정평가 규칙·실무기준·계산)·`notes`(선지별 쟁점 5개)·`explain` 작성 |
| 표시 | `build.py` 감정평가사 note를 1차 1·2교시 200문항으로, `about.html`·`README.md` 합산(감정평가사 200문항, 누적 1480문항), `verify.py` `ref_ids`에 `a37-1st` 추가, `tools/browser_check.py`에 a37-1st 6화면 추가, `tools/browser_stepflow_check.py` 감정평가사 2026년 1차 기대값을 1·2교시 수록 상태로 갱신 |
| 검증 | `build.py` → `verify.py`: **모두 통과 · 문항 1480개 · 정답 일치 1480/1480** · 내부 링크 6591개 깨짐 0 · sitemap 96 URL · 교시 오름차순(cbt 선택기 22개) · 단계별 노출 통과. 경고 3건은 기존(j37-1st·j34-1st·j34-2nd 선지별 쟁점 없음) |
| 브라우저 | `tools/browser_check.py` **134화면**(390×844·1280×800, 신규 a37-1st 6화면 포함): `{"checked":134,"problems":[]}` — 콘솔 오류 0·겹침 0·가로 넘침 0. `browser_stepflow_check.py` 39상태 `problems: []`(appraiser 2026·1차 1·2교시 시작하기 → `cbt.html?exam=a37-1st`·`a37-1st2`). `browser_flow_check.py` `problems: []`. 스크린샷 `/workspace/browser/cbt23/`·`cbt23-step/`·`cbt23-flow/` |
| 허브 | 감정평가사 타일 `1개 회차 · 200문항`, 허브 통계 `3자격 · 9회차 · 1480문항`, `sitemap.xml` 96 URL(a37-1st 4 URL 추가) |
| 라이브 | `/Prize/`(1480문항), `/Prize/appraiser/`(200문항), `/Prize/past/a37-1st/`·`civil.html`·`economics.html`·`realestate.html`, `/Prize/sitemap.xml`(96 URL), `/Prize/assets/js/data.js`(a37-1st), `/Prize/about.html` — 200 확인 |
| 루트 허브 | `sites/root-hub`: 통합 `sitemap.xml` **168 URL**(루트1·Prize96·Blog50·Games21)로 갱신(Prize a37-1st 4 URL 포함), 루트 `index.html` 기출이음 카드를 `1480문항·감정평가사(제37회 1차 1·2교시)`로 갱신·바로 가기에 `/Prize/past/a37-1st/` 추가 — `4dba987 chore(hub): 기출이음 12/23 감정평가사 제37회 1차 1교시 반영 — 허브 카드 1480문항·1차 1·2교시 갱신 (통합 sitemap 168 URL)` |
| IndexNow | 키 `73ba1530b4b331a1c4fd6fd880718d37`로 변경·신규 11개 URL(루트·통합 sitemap·Prize 허브·sitemap·appraiser·a37-1st 4페이지·about·cbt) 통보 → HTTP **200** |


## 배포 기록 (2026-12-23) — SEO·CTR 교차 내부링크: 기출이음 허브·자격 페이지 → 기준이음·하루이음

| 항목 | 결과 |
|---|---|
| 커밋 | `62ca82d` (`feat(seo,links): 기출이음 허브·자격 페이지에서 기준이음 글·하루이음으로 가는 교차 내부링크 4곳 추가`) |
| 추가 링크 | `/Prize/` '기출이음에서 하는 일' 4번 카드 → 하루이음(`https://eum-studio.github.io/Games/`, 앵커 `공부 사이 쉬어 가기: 하루이음 미니게임`) · `/Prize/broker/` 하단 '시험 준비' → 기준이음 `공인중개사 1차 시험, 과목·합격기준과 2027년 준비 순서` 글 · `/Prize/housing/` 하단 → `/Blog/category/realestate.html` · `/Prize/appraiser/` 하단 → `/Blog/posts/망각곡선-복습-간격-공부법.html` |
| 코드 | `build.py`: `blog_post_url()`(한글 슬러그 퍼센트 인코딩)·`CERT_PREP_BLOCKS` 신설, `hub_page`·`broker_page`·`open_cert_page`에 블록 삽입(재빌드 시 유지). 수록 전 자격 페이지에는 링크를 넣지 않음(noindex 정책 유지) |
| 검증 | `build.py --base https://eum-studio.github.io/Prize` → `verify.py`: **모두 통과 · 문항 1480개 · 정답 일치 1480/1480** (경고 3건 기존) · 내부 링크 깨짐 0 · FAQPage/JSON-LD 유지. Playwright 390·1280px: `index`·`broker`·`housing`·`appraiser` 콘솔 0·가로 넘침 0·JSON-LD(FAQPage 포함) 정상 |
| 라이브 | `/Prize/`·`/Prize/broker/`·`/Prize/housing/`·`/Prize/appraiser/` HTTP 200, 4곳 링크 반영 확인 · 링크 대상 Blog 글·카테고리·Games 200 |
| IndexNow | 변경 4 URL 포함 72 URL + Blog 홈 2 URL 통보 → HTTP **200** |


## 배포 기록 (2026-12-24) — 2026년 제63회 세무사 1차 1교시 80문항 수록 (누적 1560문항)

| 항목 | 결과 |
|---|---|
| 커밋 | `304e927` `feat(data): 2026년 제63회 세무사 1차 1교시 80문항 추가 (누적 1560문항, 정답 1560/1560)` |
| 문항 | `t63-1st`(1차 1교시: 재정학 1~40·세법학개론 41~80, 80문항, 80분) = **80문항 신규**, 누적 **1560문항**(23개 회차·교시, 허브 기준 10개 회차) |
| 자격증 | **세무사**(`taxacct`, Q-Net gId 22) 첫 수록 — `build.py` `CERTS`에서 `soon`→`open`(1차 1교시·1차 2교시 구성, 2차 논술 안내), 전용 페이지 `/Prize/taxacct/` 신규(연도→차수→교시 선택, 1차 2교시·2차는 ‘준비 중’ 행), 허브 타일 `1개 회차 · 80문항`, 상단 메뉴 ‘세무사’ `수록 중`으로 전환, `sitemap.xml`에 `/taxacct/` 추가 |
| 출처 | Q-Net 「기출문제 내려받기」 세무사(gId 22) 2026년 제63회 세무사 1차시험 문제지(artlSeq 5261524, zip fileSeq 2255815 — 1교시 PDF 32면 포함)와 최종정답(artlSeq 5272129, PDF fileSeq 2264618, A형 정답표 이미지 2면). 두 게시글 본문 공공누리 "출처표시"(제1유형) 확인. 시행일 2026-04-25 |
| 판독 | 문제지 PDF 텍스트 층에서 글자 좌표 간격으로 띄어쓰기를 복원해 전사하고, 수식·기호 문항(2·6·22·23·26·28·30번)은 공개 문항 이미지로 확인했다. 표 문항(52·53·61~64·76~78)은 원문 구조에 맞게 `material`로 구조화했다. 정답표는 최종정답 PDF의 A형 정답표 이미지(재정학 1~40·세법학개론 41~80)를 2배 확대 판독해 `verify/official_answers.json`의 `t63-1st`에 전사(80/80). 14번은 공단이 ③·⑤를, 53번은 ①~⑤ 모두를 정답으로 인정한 복수정답 문항이라 그대로 반영(`answers`) |
| 해설 | 신규 80문항 전부 `unit`·`core`·`basis`(재정학 이론·계산, 국세기본법·국세징수법·조세범처벌법·소득세법·법인세법·부가가치세법·국제조세조정에 관한 법률 조문·시행령)·`notes`(선지별 쟁점 5개)·`explain` 작성 |
| 표시 | `build.py` 세무사 전용 항목(stages·rounds·pass·study_points·faq) 신설, `about.html`·`contact.html`·`README.md` 합산(세무사 80문항, 누적 1560문항, 자격증 4종), `verify.py` `ref_ids`에 `t63-1st` 추가, `tools/browser_check.py`에 t63-1st 6화면 추가, `tools/browser_stepflow_check.py`에 세무사 2026년 흐름(1차 1교시 수록·1차 2교시 준비 중·2차 준비 중) 추가·허브 수록 타일 4개로 갱신 |
| 검증 | `build.py --base https://eum-studio.github.io/Prize` → `verify.py`: **모두 통과 · 문항 1560개 · 정답 일치 1560/1560** · 내부 링크 6872개 깨짐 0 · sitemap 71 URL · 교시 오름차순(cbt 선택기 23개) · 단계별 노출 통과. 경고 3건은 기존(j37-1st·j34-1st·j34-2nd 선지별 쟁점 없음) |
| 브라우저 | `tools/browser_check.py` **146화면**(390×844·1280×800, 신규 taxacct·t63-1st 6화면 포함): `{"checked":146,"problems":[]}` — 콘솔 오류 0·겹침 0·가로 넘침 0. `browser_stepflow_check.py` **48상태** `problems: []`(세무사 2026 → 1차 1교시 시작하기 → `cbt.html?exam=t63-1st&mode=exam`, 1차 2교시·2차 ‘준비 중’). 스크린샷 `/workspace/browser/cbt24/`·`cbt24-step/` |
| 라이브 | `/Prize/`(1560문항·세무사 1개 회차 80문항), `/Prize/taxacct/`(2026년 제63회 1차 1교시), `/Prize/past/t63-1st/`·`publicfinance.html`·`taxlaw.html`(문항 40개), `/Prize/sitemap.xml`(71 URL·t63-1st 3 URL), `/Prize/assets/js/data.js`(t63-1st), `/Prize/about.html`(1560문항), `/Prize/cbt.html?exam=t63-1st&mode=exam` — 200 확인 |
| 루트 허브 | 이번 작업에서는 `sites/root-hub/`를 건드리지 않음(계획대로 main이 통합 sitemap·IndexNow 일괄 갱신) |


## 배포 기록 (2026-12-25) — 2022년 제25회 주택관리사 1차 1교시 80문항 추가 (누적 1640문항)

| 항목 | 결과 |
|---|---|
| 커밋 | `7be1394` `feat(data): 2022년 제25회 주택관리사 1차 1교시 80문항 추가 (누적 1640문항, 정답 1640/1640)` (로컬 커밋 — GitHub 인증 만료로 push 보류) |
| 문항 | `h25-1st`(1차 1교시: 회계원리 1~40·공동주택시설개론 41~80, 80문항, 100분) = **80문항 신규**, 누적 **1640문항**(24개 회차·교시, 허브 기준 11개 회차) |
| 자격증 | 주택관리사 미수록 회차 **2022년 제25회** 추가 — 주택관리사 560문항(제25~29회 1차 1교시 400문항, 제26~29회 1차 2교시 160문항), 허브 타일 `5개 회차 · 560문항`, `sitemap.xml` 74 URL(h25-1st 3 URL 추가) |
| 출처 | Q-Net 「기출문제 내려받기」 주택관리사보(gId 59) 2022년 제25회 주택관리사보 1차 시험 문제지(artlSeq 5210636, PDF fileSeq 2203828 — 1교시 22면, A형)와 최종정답(artlSeq 5211110, PDF fileSeq 2205003 — A형 정답표 이미지 1면). 두 게시글 본문 공공누리 "출처표시"(제1유형) 확인. 시행일 2022-07-09 |
| 판독 | 문제지 PDF 텍스트 층에서 글자 좌표 간격(0.33배 초과)으로 띄어쓰기를 복원하고 줄 단위로 전사(`work/qnet/h25/dump.py` → `h25_q1_dump.txt`). 표·자료 문항(9·10·12·15·21·22·24·27·30·32·33·34·35·36·37·39·40·41·46·53·56·57·62·65·71·74번)은 원문 구조대로 `material`로 정리. 정답표는 최종정답 PDF의 A형 정답표 이미지를 2배 확대 판독해 `verify/official_answers.json`의 `h25-1st`에 전사(80/80). 복수정답·전항 정답 없음(단일 정답 80문항) |
| 해설 | 신규 80문항 전부 `unit`·`core`·`basis`(K-IFRS 기준서·개념체계, KDS/KCS, 건축물의 설비기준 등에 관한 규칙, 지능형 홈네트워크 설비 설치 및 기술기준, 소방시설법 시행규칙·화재안전기술기준, 층간소음 규칙, 도시가스사업법 시행규칙)·`notes`(선지별 쟁점 5개)·`explain` 작성 |
| 표시 | `build.py` 주택관리사 note를 제25~29회 1차 1교시 400문항으로 갱신, `about.html`·`contact.html`·`README.md` 합산(주택관리사 560문항, 누적 1640문항), `verify.py` `ref_ids`에 `h25-1st` 추가, `tools/browser_check.py`에 h25-1st 5화면 추가 |
| 검증 | `build.py --base https://eum-studio.github.io/Prize` → `verify.py`: **모두 통과 · 문항 1640개 · 정답 일치 1640/1640** · 내부 링크 7098개 깨짐 0 · sitemap 74 URL · 교시 오름차순(cbt 선택기 24개) · 단계별 노출 통과. 경고 3건은 기존(j37-1st·j34-1st·j34-2nd 선지별 쟁점 없음) |
| 브라우저 | `tools/browser_check.py` **156화면**(390×844·1280×800, 신규 h25-1st 5화면 포함): `{"checked":156,"problems":[]}` — 콘솔 오류 0·겹침 0·가로 넘침 0. `browser_stepflow_check.py` **48상태** `problems: []`. 스크린샷 `/workspace/browser/cbt25/`·`cbt25-step/` |
| 푸시 | `git push origin HEAD:main` 실패 — `403`(GitHub 재인증 필요). 로컬 커밋 `7be1394`까지 완료, 푸시·라이브 200 확인은 인증 복구 후 진행 |
| 루트 허브 | 이번 작업에서는 `sites/root-hub/`를 건드리지 않음(main이 통합 sitemap·IndexNow 일괄 갱신) |
## 배포 기록 (2026-12-26) — 2022년 제33회 공인중개사 1차 1교시 80문항 추가 (누적 1720문항)

| 항목 | 결과 |
|---|---|
| 커밋 | `a548e50` `feat(data): 2022년 제33회 공인중개사 1차 1교시 80문항 추가 (누적 1720문항, 정답 1720/1720)` |
| 문항 | `j33-1st`(1차 1교시: 부동산학개론 1~40·민법 및 민사특별법 41~80, 80문항, 100분) = **80문항 신규**, 누적 **1720문항**(25개 회차·교시, 허브 기준 12개 회차) |
| 자격증 | 공인중개사 미수록 회차 **2022년 제33회** 추가 — 직전 수록(제34~37회)보다 앞선 회차로 `j` 계열 연도를 2022년까지 확장. 공인중개사 880문항(제33회 1차 1교시 80 + 제34~37회 각 200문항), 허브 타일 `5개 회차 · 880문항`, `sitemap.xml` 77 URL(j33-1st 3 URL 추가) |
| 순환 | 직전 작업일 12/25 주택관리사(h25-1st)·12/24 세무사(t63-1st)·12/23 감정평가사(a37-1st)와 겹치지 않는 공인중개사 회차로 선정. 브리프 우선순위(제36·37회 1차 1교시)는 이미 수록되어 있어, 같은 계열의 미수록 회차 중 가장 최근 연도인 제33회 1차 1교시를 골랐다 |
| 출처 | Q-Net 「기출문제 내려받기」 공인중개사(gId 08) 2022년 제33회 시험문제지(artlSeq 5211107, zip fileSeq 2205267 — 안의 `2022년 제33회 시험문제지_1차 1교시.pdf` 12면, A형)와 최종정답(artlSeq 5211208, PDF fileSeq 2205352 — 1차 1교시 정답표 이미지). 두 게시글 본문 공공누리 "출처표시"(제1유형) 확인. 시행일 2022-10-29 |
| 판독 | 문제지 PDF가 2단 편집이라 페이지를 좌·우 컬럼으로 나눠 y좌표 순으로 전사(`work/qnet/j33/dump2.py` → `j33_q_dump2.txt`). 자료·ㄱㄴㄷ 문항 35개(부동산학개론 4·8·10·11·12·13·14·15·16·17·19·20·25·26·29·30·34·35·37·39, 민법 44·51·53·55·59·60·62·65·66·68·71·74·75·76·77번)는 원문 구조대로 `material`로 정리. 정답표는 최종정답 PDF의 1차 1교시 정답표 이미지를 3배 확대 판독해 `verify/official_answers.json`의 `j33-1st`에 전사(80/80). **10번 ①~⑤ 전항 정답, 56번 ③·⑤ 복수정답** 반영 |
| 해설 | 신규 80문항 전부 `unit`·`explain`·`refs` 작성(j37-1st와 같은 형식, 선지별 `notes`는 기존 j37-1st·j34-1st·j34-2nd와 같이 미작성 — 경고 1건 추가). 부동산학개론은 부동산학 이론·국토계획법·부동산투자회사법·건축법 시행령 별표1·한국주택금융공사법·자산유동화법·공공주택 특별법·감정평가에 관한 규칙·부동산 가격공시에 관한 법률, 민법은 민법 조문·판례와 주택임대차보호법·상가건물 임대차보호법·집합건물법·가등기담보법·부동산실명법을 근거로 적었다 |
| 계산 확인 | 학개론 5번 소득탄력성 0.4, 8번 균형 (35,50)→(40,60), 12번 정보가치 10억−6.7억=3.3억, 14번 흡인력 2,000:8,000=2억:8억, 25번 순소득승수 20, 26번 7.5%·6.5%, 29번 54만×171.06=9,237만, 37번 3,850만÷7%=5.5억, 39번 8억×0.9×1.05×0.75×0.95=5억3,865만 — 모두 다시 계산해 확인했다 |
| 표시 | `about.html`(공인중개사 880문항·5개 회차, 2022년 제33회 추가, 누적 1720문항, 최종 수정 12월 26일)·`contact.html`(제33~37회·1,720문항)·`README.md`(880·1720문항, j33-1st 트리) 갱신, `tools/browser_check.py`에 j33-1st 5화면 추가, `tools/browser_stepflow_check.py` 연도 선택지 기대값을 하드코딩 4개에서 데이터 기준(`expect_years`)으로 바꿔 5개(2022~2026) 반영. `build.py` 자동 생성물(index·broker·cbt·past·sitemap·data.js)은 재빌드로 반영 |
| 검증 | `build.py --base https://eum-studio.github.io/Prize` → `verify.py`: **모두 통과 · 문항 1720개 · 정답 일치 1720/1720** · 내부 링크 7331개 깨짐 0 · sitemap 77 URL · 교시 오름차순(cbt 선택기 25개) · 단계별 노출 통과. 경고 4건은 기존 형식(j37-1st·j34-1st·j34-2nd·j33-1st 선지별 쟁점 없음) |
| 브라우저 | `tools/browser_check.py` **166화면**(390×844·1280×800, 신규 j33-1st 5화면 포함): `{"checked":166,"problems":[]}` — 콘솔 오류 0·겹침 0·가로 넘침 0. `browser_stepflow_check.py` **48상태** `problems: []`. 스크린샷 `/workspace/browser/cbt26/`·`cbt26-step/` |
| 푸시 | `git push origin HEAD:main` 성공(`5a5fb7d..a548e50`). Pages 반영 후 `/Prize/past/j33-1st/`·`realestate.html`·`civil.html`·`data/j33-1st.json`·`broker/`·`about.html`·`contact.html`·`sitemap.xml` 200 확인 |
| 루트 허브 | 이번 작업에서는 `sites/root-hub/`를 건드리지 않음(main이 통합 sitemap·IndexNow 일괄 갱신) |

