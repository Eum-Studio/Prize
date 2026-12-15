#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
기출이음 — 공인중개사 CBT 정적 사이트 빌더 (제35·36·37회)
- data/*.json  ->  assets/js/data.js, index.html, cbt.html, past/<id>/*.html, sitemap.xml, robots.txt
사용법:  python3 build.py [--base https://도메인/경로]
BASE_URL 은 배포 도메인이 정해지면 --base 로 넘기거나 아래 기본값을 바꾼다.
"""
import json, os, sys, html, datetime, re

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE_URL = "https://eum-studio.github.io/Prize"
DATA_DIR = os.path.join(ROOT, "data")
CIRC = ["①", "②", "③", "④", "⑤"]
SITE = "기출이음"
BLOG_URL = "https://eum-studio.github.io/Blog/"
BLOG_NAME = "기준이음"
YOUTUBE_URL = "https://www.youtube.com/channel/UCwHVXyWldxmwQq6mH-HA8TQ"
YOUTUBE_NAME = "피치"
# 검색엔진·포털에서 함께 잡히도록 하는 보조 명칭
SITE_ALT = ["기출이음 CBT", "중개사 기출이음", "자격증 기출이음"]

# ── 자격증 레지스트리 ────────────────────────────────────────────────
# 상위 허브(/Prize/)가 자격증을 먼저 고르고, 자격증 페이지가 회차·교시를 고른다.
# 새 자격증을 실제로 수록할 때는 exams 에 data/*.json 을 넣고 status 를 "open" 으로 바꾼다.
CERTS = [
    {
        "id": "broker",
        "name": "공인중개사",
        "status": "open",
        "kind": "국가전문자격",
        "host": "한국산업인력공단 Q-Net",
        "desc": "1차 1교시(부동산학개론·민법)부터 2차 2교시(부동산공시·부동산세법)까지, 회차별 기출을 실제 CBT 화면으로 풀고 문항별 해설로 복습합니다.",
        "stages": [
            {"key": "1-1", "label": "1차 1교시", "subjects": "부동산학개론 40 · 민법 및 민사특별법 40", "names": "부동산학개론 · 민법 및 민사특별법", "count": 80, "minutes": 100},
            {"key": "2-1", "label": "2차 1교시", "subjects": "공인중개사법령 및 중개실무 40 · 부동산공법 40", "names": "공인중개사법령 및 중개실무 · 부동산공법", "count": 80, "minutes": 100},
            {"key": "2-2", "label": "2차 2교시", "subjects": "부동산공시에 관한 법령 및 부동산 관련 세법 40", "names": "부동산공시에 관한 법령 및 부동산 관련 세법", "count": 40, "minutes": 50},
        ],
    },
    {
        "id": "appraiser",
        "name": "감정평가사",
        "status": "soon",
        "kind": "국가전문자격",
        "host": "한국산업인력공단 Q-Net",
        "desc": "1차(민법·경제학·부동산학·감정평가론 등)와 2차 논술·실무 과목을 같은 화면 구조로 담을 예정입니다.",
        "note": "기출 수록 준비 중",
    },
    {
        "id": "housing",
        "name": "주택관리사",
        "status": "soon",
        "kind": "국가전문자격",
        "host": "한국산업인력공단 Q-Net",
        "desc": "1차(민법·회계원리·주택관리관계법규)와 2차(주택관리실무)를 교시·과목 단위로 풀 수 있게 준비하고 있습니다.",
        "note": "기출 수록 준비 중",
    },
    {
        "id": "admin",
        "name": "행정사",
        "status": "soon",
        "kind": "국가전문자격",
        "host": "한국산업인력공단 Q-Net",
        "desc": "1차(민법총칙·행정법·행정학)와 2차(행정사실무법 등)를 같은 CBT 형식으로 제공할 예정입니다.",
        "note": "기출 수록 준비 중",
    },
]
CERT_BY_ID = {c["id"]: c for c in CERTS}
STAGE_LABEL = {"1-1": "1차 1교시", "2-1": "2차 1교시", "2-2": "2차 2교시"}
STAGE_ORDER = ["1-1", "2-1", "2-2"]
# 차수(1차/2차) 안에서의 교시 번호 — 화면에는 이 번호가 오름차순으로 나온다.
STAGE_ROW = {"1-1": "1교시", "2-1": "1교시", "2-2": "2교시"}
STAGE_NUM = {"1-1": 1, "2-1": 2, "2-2": 2}

# 상위(GitHub) 허브 — 기출이음은 이 허브의 하위 사이트다.
HUB_URL = "https://eum-studio.github.io/"
HUB_NAME = "이음 허브"
GAMES_URL = "https://eum-studio.github.io/Games/"
# 워드마크: '기출'은 본문 잉크색, '이음'은 포인트 컬러 + 얇은 밑줄 액센트(.wm-b)
WORDMARK = '<span class="wm-a">기출</span><span class="wm-b">이음</span>'


def brand_title(t):
    """브랜드 검색 노출을 위해 제목 맨 앞에 사이트 이름을 둔다."""
    return f"{SITE} | {t}"
# Google Analytics 4 — 계정 '이음' · 속성 '이음 통합 웹' · 웹 스트림 '이음 통합' (2026-12-14 개설)
# 방문 통계 전용 태그라 응시 화면(cbt.html)에도 넣는다(광고와 무관).
GA_MEASUREMENT_ID = "G-CE0N0MQ63E"
GTAG_HEAD = ("<!-- Google tag (gtag.js) -->\n"
             f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>\n'
             "<script>\n"
             "  window.dataLayer = window.dataLayer || [];\n"
             "  function gtag(){dataLayer.push(arguments);}\n"
             "  gtag('js', new Date());\n"
             f"  gtag('config', '{GA_MEASUREMENT_ID}');\n"
             "</script>\n")

# 검색엔진·포털 노출용 기본 키워드 (사이트 정체성 우선, 특정 자격증명은 뒤에 둔다)
KEYWORDS = "기출이음, 자격증 기출문제, 기출문제 CBT, 국가자격 기출, 민간자격 기출, 무료 모의고사, 공인중개사 기출"

# 검색엔진 소유확인 토큰 (발급 후 여기에 넣고 build.py 재실행)
ASSET_VER = "20261216a"
VERIFY = {
    "google": "-vf8beqqq_z0qIx0wGO8GoXndQF-ZUNi3xJti7qgkY8",
    "naver": "cbdb818aa2982820022f46deac7fc4cd27b72416",
}

# Google AdSense 퍼블리셔 ID (2026-12-13 사이트 등록)
# 사이트 소유확인 메타와 AdSense 로더 스크립트를 모든 콘텐츠 페이지 <head>에 넣는다.
# 응시 화면(cbt.html)은 별도 함수가 HEAD_COMMON만으로 만들므로 이 스니펫이 들어가지 않는다(무광고 원칙).
ADSENSE_CLIENT = "ca-pub-4659740942773066"
ADSENSE_HEAD = (
    f'<meta name="google-adsense-account" content="{ADSENSE_CLIENT}">\n'
    f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>\n'
)


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def load_exams():
    exams = []
    for name in sorted(os.listdir(DATA_DIR)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(DATA_DIR, name), encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and d.get("id"):
            exams.append(d)
    exams.sort(key=lambda e: e.get("round", 0), reverse=True)
    return exams


def write(path, text):
    full = os.path.join(ROOT, path)
    d = os.path.dirname(full)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", path, len(text), "bytes")


def answer_label(q):
    if q.get("answers"):
        return " · ".join(CIRC[i - 1] for i in q["answers"])
    return CIRC[q["answer"] - 1]


def answer_text(q):
    ok = q.get("answers") or [q["answer"]]
    return " · ".join(CIRC[i - 1] for i in ok)


def core_of(q):
    """해설 첫머리의 핵심 이유 1~2줄. data에 core가 있으면 그것을 쓴다."""
    core = (q.get("core") or "").strip()
    if core:
        return core
    text = (q.get("explain") or "").strip()
    if not text:
        return ""
    # 첫 두 문장까지만 (너무 길면 한 문장에서 자른다)
    import re as _re
    parts = _re.split(r"(?<=[.?])\s+", text)
    out = parts[0]
    if len(parts) > 1 and len(out) < 60:
        out = out + " " + parts[1]
    if len(out) > 210:
        # 문장 경계에서 자른다(문장이 하나뿐이면 그대로 둔다)
        cut = out[:210]
        for mark in ("다. ", ". ", "? ", "! "):
            idx = cut.rfind(mark)
            if idx > 90:
                return cut[: idx + len(mark)].strip()
        out = cut[: cut.rfind(" ")].rstrip(".,") + "…" if " " in cut else cut
    return out


def basis_of(q):
    """근거 법조항·판례 목록. data의 basis가 없으면 refs를 그대로 노출한다."""
    basis = q.get("basis")
    if basis:
        out = []
        for b in basis:
            if isinstance(b, str):
                out.append({"kind": "law", "label": b, "text": ""})
            else:
                out.append({"kind": b.get("kind", "law"), "label": b.get("label", ""), "text": b.get("text", "")})
        return out
    return [{"kind": "law", "label": r, "text": ""} for r in (q.get("refs") or [])]


def explanation_html(q, *, heading=True):
    """해설 보기 — 핵심 한 줄 · 근거 조항/판례 · 오답 쟁점 · 자세히 보기(접힘)."""
    ok = set(q.get("answers") or [q["answer"]])
    parts = ['<div class="exp">']
    core = core_of(q)
    if heading:
        parts.append(f'<div class="exp-core"><span class="ans-tag">정답 {answer_text(q)}</span>'
                     f'<p>{esc(core)}</p></div>')
    elif core:
        parts.append(f'<div class="exp-core"><p>{esc(core)}</p></div>')
    basis = basis_of(q)
    if basis:
        chips = "".join(
            f'<span class="ref"><b class="ref-k">{"판례" if b["kind"] == "case" else "법령"}</b>'
            f'{esc(b["label"])}</span>' for b in basis)
        parts.append(f'<div class="exp-refs"><span class="exp-refs-k">근거</span>{chips}</div>')
    notes = q.get("notes") or []
    if notes:
        numbered = len(notes) == len(q["choices"])
        rows = ""
        if numbered:
            for i, n in enumerate(notes):
                cls = "ok" if (i + 1) in ok else ""
                rows += f'<li class="{cls}"><span class="nm">{i + 1}</span>{esc(n)}</li>'
            title = "선지별 쟁점"
        else:
            for n in notes:
                rows += f'<li><span class="nm">·</span>{esc(n)}</li>'
            title = "구성 지문"
        parts.append(f'<div class="exp-picks"><div class="exp-picks-t">{title}</div><ul>{rows}</ul></div>')
    if q.get("explain"):
        parts.append(f'<details class="exp-more"><summary>해설 자세히 보기</summary>'
                     f'<p>{esc(q["explain"])}</p></details>')
    parts.append("</div>")
    return "".join(parts)


def units_of(subject):
    """과목의 출제 단원. data에 없으면 문항별 unit을 등장 순서대로 모아 만든다."""
    u = (subject.get("units") or "").strip()
    if u:
        return u
    seen = []
    for q in subject.get("questions", []):
        x = (q.get("unit") or "").strip()
        if x and x not in seen:
            seen.append(x)
    return " · ".join(seen)


def units_brief(units, keep=2):
    """카드용 축약 표기. 단원이 많으면 앞의 몇 개와 '외 N개'로 줄인다."""
    parts = [p.strip() for p in re.split(r"\s+·\s+", units or "") if p.strip()]
    if not parts:
        return ""
    if len(parts) <= 4:
        return " · ".join(parts)
    return " · ".join(parts[:keep]) + f" 외 {len(parts) - keep}개"


def subject_desc(subject):
    return (subject.get("desc") or "").strip() or (
        f"{subject['name']} {subject['count']}문항의 출제 범위를 단원별로 정리합니다.")


def exam_track(e):
    """1차/2차 구분. data에 없으면 1차로 본다."""
    return e.get("track") or "1차"


def stage_key(e):
    """‘1-1’·‘2-1’·‘2-2’ — 교시 단위 식별자."""
    k = e.get("stageKey")
    if k:
        return k
    return "2-1" if exam_track(e) == "2차" else "1-1"


def cert_id(e):
    return e.get("cert") or "broker"


def stage_label(e):
    return e.get("stage") or STAGE_LABEL.get(stage_key(e), "1교시")


def group_rounds(exams):
    """회차(round) → {교시 key: exam} 로 묶는다. 교시가 비어 있으면 None."""
    rounds = {}
    for e in exams:
        r = e.get("round")
        rounds.setdefault(r, {})[stage_key(e)] = e
    return dict(sorted(rounds.items(), reverse=True))


def cert_exams(exams, cid="broker"):
    return [e for e in exams if cert_id(e) == cid]


def exam_stage(e):
    """‘1차 1교시’처럼 표시할 회차 단위 이름."""
    return e.get("stage") or f"{exam_track(e)} 1교시"


def subject_line(e):
    return " · ".join(f"{s['name']} {s['count']}" for s in e["subjects"])


def rounds_label(exams):
    rounds = []
    for e in exams:
        r = e.get("round")
        if r is not None and r not in rounds:
            rounds.append(r)
    return "제" + "·".join(str(r) for r in sorted(rounds)) + "회" if rounds else ""


HEAD_COMMON_T = """<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="{rel}assets/css/site.css?v={ASSET_VER}">
<link rel="icon" type="image/svg+xml" href="{rel}assets/favicon.svg">
<link rel="apple-touch-icon" href="{rel}assets/img/apple-touch-icon.png">
{extra}"""
HEAD_COMMON = HEAD_COMMON_T.replace("{ASSET_VER}", ASSET_VER)


def head_common(rel="", extra=""):
    """공통 <head> 조각 — 소유확인·광고 메타(extra) 뒤에 GA4 gtag 를 붙인다."""
    return HEAD_COMMON.format(rel=rel, extra=extra) + GTAG_HEAD

# 브랜드 로고(인라인 SVG) — 지붕/아치 라인 + OMR 체크를 결합한 미니멀 심볼
# 아치 안쪽 체크는 마스크로 파내어 타일 그라데이션이 그대로 비치게 한다.
LOGO_MARK = """<svg class="lm" viewBox="0 0 32 32" width="30" height="30" aria-hidden="true" focusable="false"><defs><linearGradient id="lmGrad" x1="4" y1="2" x2="28" y2="30" gradientUnits="userSpaceOnUse"><stop offset="0" class="lm-s1"/><stop offset="1" class="lm-s2"/></linearGradient><mask id="lmMask" maskUnits="userSpaceOnUse" x="0" y="0" width="32" height="32"><rect width="32" height="32" fill="#000"/><path d="M8.6 23.4V15A7.4 7.4 0 0 1 23.4 15v8.4z" fill="#fff"/><path d="M12.4 18.2 15 20.7l4.8-4.9" fill="none" stroke="#000" stroke-width="2.45" stroke-linecap="round" stroke-linejoin="round"/></mask></defs><rect width="32" height="32" rx="9" fill="url(#lmGrad)"/><rect width="32" height="32" rx="9" fill="#fff" mask="url(#lmMask)"/></svg>"""

THEME_SCRIPT = """<script>
(function(){
  var key="cbt.theme.v1";
  var saved=null; try{saved=JSON.parse(localStorage.getItem(key));}catch(e){}
  var t=saved||(window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");
  document.documentElement.setAttribute("data-theme",t);
  var b=document.getElementById("themeBtn");
  function paint(){
    b.innerHTML = t==="dark"
      ? '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
      : '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>';
  }
  paint();
  b.addEventListener("click",function(){
    t = t==="dark"?"light":"dark";
    document.documentElement.setAttribute("data-theme",t);
    try{localStorage.setItem(key,JSON.stringify(t));}catch(e){}
    paint();
  });
})();
</script>"""


def header(rel="", active="", exam=None):
    def cls(k):
        return ' aria-current="page"' if k == active else ""
    exam = exam or {"id": "j37-1st", "title": "공인중개사 기출"}
    return f"""<header class="site-header">
  <div class="wrap">
    <a class="logo" href="{rel}index.html" aria-label="{SITE} 자격증 기출 홈">{LOGO_MARK}<span class="logo-word">{WORDMARK}</span></a>
    <nav class="nav" aria-label="주요 메뉴">
      <a href="{rel}index.html"{cls('certs')}>자격증</a>
      <a href="{rel}broker/index.html"{cls('past')}>공인중개사</a>
      <a href="{rel}cbt.html?exam={exam['id']}&amp;mode=study"{cls('study')}>문제풀이</a>
      <a href="{rel}cbt.html?exam={exam['id']}&amp;mode=wrong">오답노트</a>
      <a href="{rel}about.html"{cls('about')}>소개</a>
    </nav>
    <div class="header-tools"><button class="icon-btn" id="themeBtn" aria-label="테마 전환"></button></div>
  </div>
</header>"""


def footer(rel="", exams=None):
    exams = exams or []
    rounds = "".join(
        f'      <a href="{rel}past/{e["id"]}/index.html">{esc(e["label"])} {esc(stage_label(e))}</a>\n'
        for e in exams)
    specials = "".join(
        f'      <a href="{rel}past/{e["id"]}/civil.html">제{e["round"]}회 민법</a>\n'
        for e in exams[:1])
    latest = exams[0]["id"] if exams else "j37-1st"
    return f"""<footer class="site-footer">
  <div class="wrap footer-grid">
    <div><div class="brandline">{WORDMARK}</div>
      <small>자격증 기출문제를 실제 CBT 화면으로 풀고, 문항별 해설과 오답노트로 복습하는 학습 사이트입니다. 시험문제지와 정답은 한국산업인력공단 Q-Net의 공공누리 제 #1유형 자료를 이용했습니다.</small></div>
    <div><h4>자격증</h4>
      <a href="{rel}index.html">자격증 선택</a>
      <a href="{rel}broker/index.html">공인중개사 1차·2차</a>
      <a href="{rel}broker/index.html#stage-1-1">1차 1교시 기출</a>
      <a href="{rel}broker/index.html#stage-2-1">2차 1교시 기출</a>
      <a href="{rel}broker/index.html#stage-2-2">2차 2교시 기출</a></div>
    <div><h4>문제 풀이</h4>
      <a href="{rel}cbt.html?exam={latest}&amp;mode=exam">실전 모의고사</a>
      <a href="{rel}cbt.html?exam={latest}&amp;mode=study">학습 모드</a>
      <a href="{rel}cbt.html?exam={latest}&amp;mode=wrong">오답노트</a>
      <a href="{rel}cbt.html?exam={latest}&amp;mode=bookmarks">북마크</a></div>
    <div><h4>기출·해설</h4>
{rounds}{specials}    </div>
    <div><h4>안내</h4>
      <a href="{rel}about.html">사이트 소개</a>
      <a href="{rel}privacy.html">개인정보처리방침</a>
      <a href="{rel}terms.html">이용약관</a>
      <a href="{rel}contact.html">문의</a>
      <a href="{BLOG_URL}" target="_blank" rel="noopener">{BLOG_NAME} 블로그</a>
      <a href="{HUB_URL}" target="_blank" rel="noopener">{HUB_NAME} — 루트 사이트</a>
      <a href="{YOUTUBE_URL}" target="_blank" rel="noopener">유튜브 ‘{YOUTUBE_NAME}’ 쇼츠</a></div>
  </div>
  <div class="wrap" style="margin-top:22px">
    <small>© 2026 {SITE}. 시험문제지·정답의 출처는 한국산업인력공단이며 공공누리 제1유형(출처표시) 조건에 따라 이용합니다. 해설은 이 사이트가 직접 작성했습니다.</small>
  </div>
</footer>
{THEME_SCRIPT}
<script src="{rel}assets/js/flow.js?v={ASSET_VER}" defer></script>
<script src="{rel}assets/js/ads.js?v={ASSET_VER}" defer></script>"""


def page(title, desc, body, rel="", active="", jsonld=None, canonical="", exams=None, extra_head="", ogtype="article"):
    can = f'<link rel="canonical" href="{BASE_URL}/{canonical}">\n' 
    ld = ""
    if jsonld:
        items = jsonld if isinstance(jsonld, list) else [jsonld]
        ld = "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False) + "</script>\n" for x in items)
    ogimg = f"{BASE_URL}/assets/img/og.png"
    return f"""<!DOCTYPE html>
<html lang="ko" data-theme="light">
<head>
{head_common(rel, extra_head)}<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="keywords" content="{KEYWORDS}">
<meta name="robots" content="index,follow">
<meta property="og:type" content="{ogtype}">
<meta property="og:site_name" content="{SITE}">
<meta property="og:url" content="{BASE_URL}/{canonical}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{ogimg}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
{ADSENSE_HEAD}{can}{ld}</head>
<body>
<a class="skip" href="#main">본문으로 바로 가기</a>
{header(rel, active)}
{body}
{footer(rel, exams)}
</body>
</html>
"""


def question_html(q):
    mat = ""
    if q.get("material"):
        mat = '<div class="material">' + "".join(f"<div>{esc(m)}</div>" for m in q["material"]) + "</div>"
    ok = set(q.get("answers") or [q["answer"]])
    ch = ""
    for i, c in enumerate(q["choices"]):
        cls = "choice correct" if (i + 1) in ok else "choice"
        ch += f'<button class="{cls}" type="button" disabled><span class="num">{i+1}</span><span>{esc(c)}</span></button>'
    return f"""<article class="qitem" id="q{q['no']}">
  <div class="top"><span class="n">{q['no']}번</span><span class="q-unit">{esc(q.get('unit',''))}</span></div>
  <p class="txt">{esc(q['stem'])}</p>
  {mat}
  <div class="choices" role="list">{ch}</div>
  {explanation_html(q)}
</article>"""


def subject_page(exam, subject, exams):
    qs = subject["questions"]
    toc = "".join(f'<a href="#q{q["no"]}">{q["no"]}</a>' for q in qs)
    items = "\n".join(question_html(q) for q in qs)
    round_no = exam["round"]
    has_review = any(q.get("notes") for q in qs)
    review_desc = "과 선지별 쟁점을" if has_review else "과 근거 법령을"
    review_hero = "선지별 쟁점을" if has_review else "근거 법령을"
    solution_phrase = "해설과 선지별 쟁점은" if has_review else "해설은"
    units = units_of(subject)
    title = brand_title(f"{exam['label']} 공인중개사 {stage_label(exam)} {subject['name']} 기출문제 정답·해설 ({len(qs)}문항)")
    desc = (f"{exam['label']} 공인중개사 {stage_label(exam)} {subject['name']} {len(qs)}문항의 문제와 공단 최종정답, 문항별 해설{review_desc} 한 페이지에 정리했습니다. "
            f"출제 단원: {units_brief(units, 3) or subject['name']}. 출처: 한국산업인력공단 Q-Net(공공누리 제1유형), 정답은 최종정답 PDF와 대조.")
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "홈", "item": BASE_URL + "/"},
                {"@type": "ListItem", "position": 2, "name": exam["shortTitle"], "item": f"{BASE_URL}/past/{exam['id']}/"},
                {"@type": "ListItem", "position": 3, "name": subject["name"], "item": f"{BASE_URL}/past/{exam['id']}/{subject['id']}.html"},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "Quiz",
            "name": title,
            "about": {"@type": "Thing", "name": f"공인중개사 {exam_track(exam)} {subject['name']}"},
            "educationalLevel": "국가전문자격",
            "learningResourceType": "기출문제",
            "inLanguage": "ko",
            "isAccessibleForFree": True,
            "numberOfQuestions": len(qs),
            "url": f"{BASE_URL}/past/{exam['id']}/{subject['id']}.html",
            "isBasedOn": exam["source"].get("examListUrl") or exam["source"].get("examUrl"),
        },
    ]
    units_lead = (f"이 페이지의 {len(qs)}문항은 {esc(units)} 순서로 구성되어 있습니다. "
                  if units else f"이 페이지에는 {len(qs)}문항이 실려 있습니다. ")
    other = [e for e in exams if e["id"] != exam["id"]
             and any(s2["id"] == subject["id"] for s2 in e["subjects"])]
    rel_links = "".join(
        f'<a class="btn btn-ghost btn-sm" href="../{e["id"]}/{subject["id"]}.html">{e["year"]}년 {esc(stage_label(e))}</a>'
        for e in other)
    sibs = [e for e in exams if e.get("round") == exam.get("round") and e["id"] != exam["id"]]
    sib_links = "".join(
        f'<a class="chip-stage" href="../{e["id"]}/index.html">{esc(stage_label(e))}</a>' for e in sibs)
    body = f"""<main id="main">
<section class="past-hero"><div class="wrap">
  <div class="crumbs"><a href="../../index.html">자격증</a> › <a href="../../broker/index.html">공인중개사</a> › <a href="index.html">{esc(exam['label'])} {esc(stage_label(exam))}</a> › {esc(subject['name'])}</div>
  <h1>{esc(exam['label'])} {esc(stage_label(exam))} {esc(subject['name'])} 기출문제</h1>
  <p style="color:var(--sub);margin:0 0 16px">{exam['date']} 시행 · {len(qs)}문항 · 정답은 공단 최종정답 PDF와 1:1 대조했습니다. 문항마다 핵심 이유와 {review_hero} 함께 정리했습니다.</p>
  <div class="actions" style="display:flex;gap:8px;flex-wrap:wrap">
    <a class="btn btn-primary btn-sm" href="../../cbt.html?exam={exam['id']}&amp;subject={subject['id']}&amp;mode=study">이 과목 CBT로 풀기</a>
    <a class="btn btn-ghost btn-sm" href="index.html">회차 전체 보기</a>
    {rel_links}
  </div>
  {f'<div class="stage-siblings"><span>같은 회차 다른 교시</span>{sib_links}</div>' if sib_links else ''}
  <div class="toc" aria-label="문항 바로가기">{toc}</div>
</div></section>
<section style="padding-top:26px"><div class="wrap">
  <div class="ad-slot" data-ad="top"><div class="ad-inner">광고 영역</div></div>
  <div class="qlist">{items}</div>
  <div class="ad-slot" data-ad="bottom"><div class="ad-inner">광고 영역</div></div>
  <div class="notice" style="margin-top:18px"><div class="ic">ⓘ</div><div>
    <b>출처</b> — 시험문제지와 최종정답: 한국산업인력공단 Q-Net, 공공누리 제1유형(출처표시). {solution_phrase} 이 사이트가 직접 작성했습니다.
    공단의 공식 서비스가 아니며, 공단이 보증하지 않습니다.
  </div></div>
  <div class="prose"><h2>{esc(subject['name'])} 학습 포인트</h2>
    <p>{units_lead}{"정답만 확인하기보다 각 문항의 ‘선지별 쟁점’을 읽으며 왜 다른 선지가 틀렸는지 함께 익힐 수 있습니다." if has_review else "정답만 확인하기보다 문항마다 붙은 핵심 이유와 근거 법령을 함께 읽으면 판단 기준이 남습니다."}</p>
    <p>같은 단원의 다른 회차 문제를 이어서 풀면 출제 경향이 반복되는 지점을 확인할 수 있습니다.</p></div>
  <div class="partner-slot" data-partner="books" data-title="{esc(subject['name'])} 수험서·용품 추천"><div class="ad-inner">광고 영역</div></div>
  <div class="ad-slot" data-ad="foot"><div class="ad-inner">광고 영역</div></div>
</div></section>
</main>"""
    write(f"past/{exam['id']}/{subject['id']}.html",
          page(title, desc, body, rel="../../", active="past", jsonld=jsonld,
               canonical=f"past/{exam['id']}/{subject['id']}.html", exams=exams))


def round_page(exam, exams):
    cards = ""
    for s in exam["subjects"]:
        units = units_of(s)
        unit_chip = (f'<span class="chip" title="{esc(units)}">단원: {esc(units_brief(units))}</span>'
                     if units else '<span class="chip">단원: 회차 전체</span>')
        cards += f"""<article class="card">
  <div class="row"><span class="chip">과목</span><span class="chip">{s['count']}문항</span></div>
  <h3>{esc(s['name'])}</h3>
  <p>{esc(subject_desc(s))}</p>
  <div class="meta"><span class="chip brand">정답·해설</span>{unit_chip}</div>
  <div class="actions">
    <a class="btn btn-primary btn-sm" href="{s['id']}.html">해설 보기</a>
    <a class="btn btn-ghost btn-sm" href="../../cbt.html?exam={exam['id']}&amp;subject={s['id']}&amp;mode=study">CBT 풀기</a>
  </div></article>"""

    def ans_table(s):
        rows = ""
        for i in range(0, len(s["questions"]), 5):
            chunk = s["questions"][i:i + 5]
            cells = "".join(f'<td class="q">{q["no"]}</td><td class="a">{answer_label(q)}</td>' for q in chunk)
            rows += f"<tr>{cells}</tr>"
        return f"""<h3 style="margin-top:22px">{esc(s['name'])}</h3>
<table class="answer-table"><thead><tr><th>문항</th><th>정답</th><th>문항</th><th>정답</th><th>문항</th><th>정답</th><th>문항</th><th>정답</th><th>문항</th><th>정답</th></tr></thead><tbody>{rows}</tbody></table>"""

    ans = "".join(ans_table(s) for s in exam["subjects"])
    track, stage = exam_track(exam), exam_stage(exam)
    title = brand_title(f"{exam['label']} 공인중개사 {track} 기출문제·정답·해설 ({exam['questionCount']}문항)")
    desc = (f"{exam['label']} 공인중개사 {stage} {exam['questionCount']}문항({subject_line(exam)})의 문제, 정답표, 문항별 해설과 CBT 풀이를 제공합니다. "
            f"공식 문제지·최종정답 대조, 공공누리 제1유형 출처표시. {SITE} 무료 기출문제.")
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": f"{exam['label']} 공인중개사 {track} 합격 기준은?",
                 "acceptedAnswer": {"@type": "Answer", "text": "과목별 100점 만점으로 환산해 각 과목 40점 이상, 평균 60점 이상이면 합격입니다. 한 과목이라도 40점 미만이면 불합격입니다."}},
                {"@type": "Question", "name": f"{exam['label']} 기출문제와 정답의 출처는?",
                 "acceptedAnswer": {"@type": "Answer", "text": "한국산업인력공단 Q-Net에 공개된 시험문제지와 최종정답이며, 공공누리 제1유형(출처표시) 조건으로 이용했습니다."}},
                {"@type": "Question", "name": f"{exam['label']} {stage}는 몇 문항이고 시간은 얼마인가요?",
                 "acceptedAnswer": {"@type": "Answer", "text": f"{subject_line(exam)}, 모두 {exam['questionCount']}문항이며 시험 시간은 {exam['durationMin']}분입니다."}},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "홈", "item": BASE_URL + "/"},
                {"@type": "ListItem", "position": 2, "name": exam["shortTitle"], "item": f"{BASE_URL}/past/{exam['id']}/"},
            ],
        },
    ]
    other = [e for e in exams if e["id"] != exam["id"]]
    rel_links = "".join(
        f'<a class="btn btn-ghost btn-sm" href="../{e["id"]}/index.html">{e["year"]}년 {esc(stage_label(e))}</a>' for e in other)
    sibs = [e for e in exams if e.get("round") == exam.get("round") and e["id"] != exam["id"]]
    sib_links = "".join(
        f'<a class="chip-stage" href="../{e["id"]}/index.html">{esc(stage_label(e))}</a>' for e in sibs)
    body = f"""<main id="main">
<section class="past-hero"><div class="wrap">
  <div class="crumbs"><a href="../../index.html">자격증</a> › <a href="../../broker/index.html">공인중개사</a> › {esc(exam['label'])} {esc(stage)}</div>
  <h1>{esc(exam['label'])} 공인중개사 {esc(stage)} 기출문제</h1>
  <p style="color:var(--sub);margin:0 0 6px">{exam['date']} 시행 · {exam['questionCount']}문항 · {exam['durationMin']}분 · {esc(subject_line(exam))}</p>
  <p style="color:var(--sub);margin:0 0 16px">정답은 공단 최종정답 PDF와 1:1 대조했고, 해설은 현행 법령·판례를 확인해 작성했습니다.</p>
  <div class="actions" style="display:flex;gap:8px;flex-wrap:wrap">
    <a class="btn btn-primary btn-sm" href="../../cbt.html?exam={exam['id']}&amp;mode=exam">실전 모의고사 ({exam['durationMin']}분)</a>
    <a class="btn btn-ghost btn-sm" href="../../cbt.html?exam={exam['id']}&amp;mode=study">학습 모드</a>
    {rel_links}
  </div>
  {f'<div class="stage-siblings"><span>같은 회차 다른 교시</span>{sib_links}</div>' if sib_links else ''}
</div></section>
<section style="padding-top:26px"><div class="wrap">
  <div class="cards">{cards}</div>
  <div class="ad-slot" data-ad="mid"><div class="ad-inner">광고 영역</div></div>
  <div class="prose" style="max-width:none">
    <h2>정답표</h2>
    <p>아래 정답은 한국산업인력공단이 공개한 최종정답입니다. 문항별 해설과 근거 조문은 과목 페이지에서 확인할 수 있습니다.</p>
    {ans}
    <h2>이 회차를 푸는 순서</h2>
    <ul>
      <li><b>실전 모의고사</b>: {exam['durationMin']}분 타이머를 켜고 OMR로 표시한 뒤 제출하면 과목별 점수와 과락 여부가 나옵니다.</li>
      <li><b>학습 모드</b>: 한 문항씩 답을 고를 때마다 정답과 해설이 바로 열립니다.</li>
      <li><b>오답노트</b>: 틀린 문항은 자동으로 저장되어 다음 복습 때 다시 풀 수 있습니다.</li>
    </ul>
    <h2>출제 경향과 학습 포인트</h2>
    <p>{exam['label']} {stage}는 {esc(subject_line(exam))}으로 구성됩니다. {exam.get('trend') or '최근 회차의 출제 경향과 반복되는 단원을 확인하며 학습하세요.'}</p>
    <h2>출처 및 이용 조건</h2>
    <p>시험문제지와 최종정답은 한국산업인력공단 Q-Net(공공누리 제1유형) 자료를 사용했습니다. 이 사이트는 공단의 공식 서비스가 아니며, 공단이 보증하거나 후원하지 않습니다.</p>
  </div>
  <div class="partner-slot" data-partner="books" data-title="공인중개사 수험서·용품 추천"><div class="ad-inner">광고 영역</div></div>
  <div class="ad-slot" data-ad="bottom"><div class="ad-inner">광고 영역</div></div>
</div></section>
</main>"""
    write(f"past/{exam['id']}/index.html",
          page(title, desc, body, rel="../../", active="past", jsonld=jsonld,
               canonical=f"past/{exam['id']}/", exams=exams))


def stage_no(key):
    """교시 키('1-1'·'2-1'·'2-2') → 차수 번호(1·2)."""
    return STAGE_NUM.get(key, 1)


def flow_years(exams, cid="broker"):
    """연도별로 묶은 선택 목록 — 연도 내림차순, 각 연도의 교시는 1교시부터 오름차순."""
    years = {}
    for e in exams:
        if cert_id(e) != cid:
            continue
        years.setdefault(e.get("year"), {})[stage_key(e)] = e
    out = []
    for y in sorted(years, reverse=True):
        st = years[y]
        first = st[sorted(st, key=lambda k: STAGE_ORDER.index(k))[0]]
        out.append({
            "year": y,
            "stages": st,
            "round": first.get("round"),
            "has1": any(stage_no(k) == 1 for k in st),
            "has2": any(stage_no(k) == 2 for k in st),
        })
    return out


def stage_row(e, rel=""):
    """차수 안의 한 교시 — 과목을 교시·과목 번호 오름차순으로 놓는다."""
    key = stage_key(e)
    cards = ""
    for i, s in enumerate(e["subjects"], 1):
        cards += (f'<div class="subj-card">'
                  f'<a class="sc-main" href="{rel}cbt.html?exam={e["id"]}&amp;subject={s["id"]}&amp;mode=study">'
                  f'<span class="sc-no">{i}</span><b>{esc(s["name"])}</b>'
                  f'<span class="sc-meta">{s["count"]}문항 · {STAGE_ROW[key]} {i}과목</span></a>'
                  f'<a class="sc-side" href="{rel}past/{e["id"]}/{s["id"]}.html">해설</a></div>')
    return f"""<div class="stage-row" id="stage-{key}-{e['year']}" data-stage-key="{key}">
    <div class="sr-head"><span class="sr-k">{STAGE_ROW[key]}</span><h3>{esc(stage_label(e))}</h3><span class="sr-meta">{e['questionCount']}문항 · {e['durationMin']}분</span></div>
    <p class="sr-sub">{esc(subject_line(e))}</p>
    <div class="sr-subj">{cards}</div>
    <div class="sr-actions">
      <a class="btn btn-primary btn-sm" href="{rel}cbt.html?exam={e['id']}&amp;mode=exam">실전 모의고사 · {e['durationMin']}분</a>
      <a class="btn btn-ghost btn-sm" href="{rel}past/{e['id']}/index.html">정답표·해설</a>
    </div>
  </div>"""


def select_flow(exams, cid="broker", rel="", include_cert=False, anchor="select",
                heading=None, lead=None):
    """순차 선택 — ① 자격증 → ② 연도 → ③ 차수 → (1교시부터 오름차순) 과목.

    선택 상태는 flow.js가 관리하고, JS가 없어도 기본값(최신 연도·1차)의 교시·과목이 보인다.
    """
    ys = flow_years(exams, cid)
    if not ys:
        return ""
    latest = ys[0]
    dyear = latest["year"]
    dstage = 1 if latest["has1"] else 2

    # 1단계 — 자격증 (수록이 끝난 자격증만 활성)
    cert_chips = ""
    for c in CERTS:
        if c["status"] == "open":
            on = c["id"] == cid
            cls = "fchip is-on" if on else "fchip"
            pressed = "true" if on else "false"
            cert_chips += (f'<button type="button" class="{cls}" data-cert-chip data-cert="{c["id"]}" '
                           f'aria-pressed="{pressed}"><b>{esc(c["name"])}</b>'
                           f'<span class="fc-sub">{esc(c["kind"])}</span></button>')
        else:
            cert_chips += (f'<button type="button" class="fchip is-off" data-cert-chip data-cert="{c["id"]}" '
                           f'data-off="1" aria-disabled="true"><b>{esc(c["name"])}</b>'
                           f'<span class="fc-sub">준비 중</span></button>')

    # 2단계 — 연도
    year_chips = ""
    for wy in ys:
        on = wy["year"] == dyear
        cls = "fchip is-on" if on else "fchip"
        pressed = "true" if on else "false"
        year_chips += (f'<button type="button" class="{cls}" data-year-chip data-year="{wy["year"]}" '
                       f'aria-pressed="{pressed}"><b>{wy["year"]}년</b>'
                       f'<span class="fc-sub">제{wy["round"]}회</span></button>')

    # 3단계 — 차수 (연도에 따라 수록 여부가 달라진다. 수록 전이면 '준비 중'으로 표시하고 안내를 보여 준다.)
    stage_chips = ""
    for s_no, label, sub in ((1, "1차", "1교시"), (2, "2차", "1·2교시")):
        avail = latest["has1"] if s_no == 1 else latest["has2"]
        on = s_no == dstage
        cls = "fchip is-on" if on else "fchip"
        pressed = "true" if on else "false"
        stage_chips += (f'<button type="button" class="{cls}" data-stage-chip data-stage="{s_no}" '
                        f'data-sub="{sub}" aria-pressed="{pressed}"'
                        f'><b>{label}</b><span class="fc-sub">{sub if avail else "준비 중"}</span></button>')

    # 결과 — (연도 × 차수) 패널. 고른 차수의 교시를 1교시부터 차례로 담는다.
    panels = ""
    for wy in ys:
        y = wy["year"]
        for s_no in (1, 2):
            present = [wy["stages"][k] for k in STAGE_ORDER
                       if k in wy["stages"] and stage_no(k) == s_no]
            cls = "flow-panel is-on" if (y == dyear and s_no == dstage) else "flow-panel"
            if present:
                rows = "".join(stage_row(e, rel) for e in present)
                order = " · ".join(f'{STAGE_ROW[stage_key(e)]} {e["questionCount"]}문항' for e in present)
                total = sum(e["questionCount"] for e in present)
                tail = f" · 모두 {total}문항" if len(present) > 1 else ""
                head = (f'<p class="flow-sum">{y}년 제{wy["round"]}회 {s_no}차 · {order}{tail}</p>')
                panels += (f'<div class="{cls}" data-cert="{cid}" data-year="{y}" data-stage="{s_no}">'
                           f'{head}{rows}</div>')
            else:
                alt = next((w for w in ys if (w["has1"] if s_no == 1 else w["has2"])), None)
                more = ""
                if alt:
                    more = (f' 지금은 {alt["year"]}년 {s_no}차 기출을 볼 수 있습니다.</p>'
                            f'<div class="sr-actions"><button type="button" class="btn btn-ghost btn-sm" '
                            f'data-pick="{alt["year"]}-{s_no}">{alt["year"]}년 {s_no}차 보기</button></div>')
                else:
                    more = "</p>"
                panels += (f'<div class="{cls}" data-cert="{cid}" data-year="{y}" data-stage="{s_no}" data-missing="1">'
                           f'<div class="flow-empty"><h3>{y}년 {s_no}차는 준비 중입니다</h3>'
                           f'<p>시험문제지 전사와 공단 최종정답 대조를 마친 회차부터 차례로 열립니다.{more}'
                           f'</div></div>')

    steps = (f'<li class="flow-step is-done"><span class="fs-n">1</span><span class="fs-t">'
             f'<span class="fs-l">자격증</span><b class="fs-v" data-val="cert">{esc(CERT_BY_ID[cid]["name"])}</b></span></li>'
             f'<li class="flow-step is-done"><span class="fs-n">2</span><span class="fs-t">'
             f'<span class="fs-l">연도</span><b class="fs-v" data-val="year">{dyear}년</b></span></li>'
             f'<li class="flow-step is-done"><span class="fs-n">3</span><span class="fs-t">'
             f'<span class="fs-l">차수</span><b class="fs-v" data-val="stage">{dstage}차</b></span></li>')
    cert_row = ""
    if include_cert:
        cert_row = (f'<div class="flow-row" data-row="cert">'
                    f'<div class="flow-label"><span class="fl-n">1</span>자격증</div>'
                    f'<div class="flow-chips">{cert_chips}</div></div>')
    head = ""
    if heading:
        head = f'<h2 class="sec-title">{esc(heading)}</h2>'
    lede = f'<p class="sec-sub">{lead}</p>' if lead else ""
    return f"""<section class="flow" id="{anchor}" data-flow data-cert="{cid}" data-cert-name="{esc(CERT_BY_ID[cid]["name"])}" data-year-default="{dyear}" data-stage-default="{dstage}">
  {head}{lede}
  <ol class="flow-steps">{steps}</ol>
  {cert_row}
  <div class="flow-row" data-row="year"><div class="flow-label"><span class="fl-n">2</span>연도</div>
    <div class="flow-chips">{year_chips}</div></div>
  <div class="flow-row" data-row="stage"><div class="flow-label"><span class="fl-n">3</span>차수</div>
    <div class="flow-chips" id="{anchor}-stage-chips">{stage_chips}</div>
    <p class="flow-hint" data-hint hidden></p></div>
  <p class="flow-live" data-live aria-live="polite"></p>
  <div class="flow-out">{panels}</div>
</section>"""


def all_rounds(exams, rel=""):
    """JS 없이도 모든 회차에 닿도록 두는 전체 목록(접힘)."""
    items = ""
    for e in exams:
        items += (f'<a class="ar-item" href="{rel}past/{e["id"]}/index.html">'
                  f'<b>{esc(e["label"])} {esc(stage_label(e))}</b>'
                  f'<span>{e["questionCount"]}문항 · {esc(subject_line(e))}</span></a>')
    return (f'<details class="allrounds"><summary>전체 회차·교시 목록 펼치기</summary>'
            f'<div class="ar-grid">{items}</div></details>')


def _cert_stats(exams, cid):
    xs = cert_exams(exams, cid)
    return {
        "q": sum(e["questionCount"] for e in xs),
        "rounds": len({e.get("round") for e in xs}),
        "stages": len({stage_key(e) for e in xs}),
        "latest": xs[0] if xs else None,
    }


def hub_page(exams):
    """상위 허브 — 자격증을 먼저 고른다."""
    broker = _cert_stats(exams, "broker")
    total_q = broker["q"]
    latest = broker["latest"]
    cards = ""
    for c in CERTS:
        if c["status"] == "open":
            st = _cert_stats(exams, c["id"])
            stage_chips = "".join(
                f'<span class="chip brand">{esc(s["label"])}</span>' for s in c.get("stages", []))
            cards += f"""<article class="card cert-card open">
  <div class="row"><span class="chip ok">수록 중</span><span class="chip">{esc(c['kind'])}</span></div>
  <h3>{esc(c['name'])}</h3>
  <p>{esc(c['desc'])}</p>
  <div class="meta">{stage_chips}<span class="chip">{st['q']}문항</span><span class="chip">{st['rounds']}개 회차</span></div>
  <div class="actions">
    <a class="btn btn-primary btn-sm" href="{c['id']}/index.html">기출문제 보기</a>
    {f'<a class="btn btn-ghost btn-sm" href="cbt.html?exam={st["latest"]["id"]}&amp;mode=exam">바로 풀기</a>' if st['latest'] else ''}
  </div>
  <div class="cert-foot">출처 · {esc(c['host'])} (공공누리 제1유형)</div>
</article>"""
        else:
            cards += f"""<article class="card cert-card soon">
  <div class="row"><span class="chip">준비 중</span><span class="chip">{esc(c['kind'])}</span></div>
  <h3>{esc(c['name'])}</h3>
  <p>{esc(c['desc'])}</p>
  <div class="meta"><span class="chip">{esc(c.get('note', '기출 수록 준비 중'))}</span></div>
  <div class="actions"><button class="btn btn-ghost btn-sm" type="button" disabled>곧 열립니다</button></div>
  <div class="cert-foot">같은 구조로 교시·과목 단위 풀이를 제공할 예정입니다</div>
</article>"""
    stage_rows = ""
    for s in CERT_BY_ID["broker"]["stages"]:
        stage_rows += (f"<tr><td><b>{esc(s['label'])}</b></td><td>{esc(s['subjects'])}</td>"
                       f"<td style=\"text-align:center\">{s['count']}문항</td>"
                       f"<td style=\"text-align:center\">{s['minutes']}분</td></tr>")
    flow = select_flow(exams, "broker", rel="", include_cert=True, anchor="select")
    title = brand_title("국가·민간 자격증 기출문제 CBT — 한곳에서 전 교시 무료 풀이")
    desc = (f"{SITE}은 자격증별 기출문제를 한곳에서 실제 CBT 화면으로 푸는 무료 학습 허브입니다. "
            f"국가·민간 자격증을 같은 화면·같은 해설 형식으로 담고, 지금은 {len(CERTS)}종 가운데 "
            f"{sum(1 for c in CERTS if c['status'] == 'open')}종(공인중개사 {broker['rounds']}개 회차 {total_q}문항)을 수록했습니다. "
            "타이머·OMR·자동 채점·문항별 해설·오답노트를 모든 자격증에 똑같이 제공합니다.")
    desc = desc.replace("학습 허브입니다.", "학습 허브입니다. 자격증 → 연도 → 차수 순서로 골라 그 차수의 과목을 1교시부터 차례로 폅니다.")
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": SITE,
            "alternateName": SITE_ALT,
            "url": BASE_URL + "/",
            "inLanguage": "ko",
            "description": desc,
            "publisher": {"@type": "Organization", "name": SITE, "url": BASE_URL + "/"},
        },
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": "자격증 선택",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": c["name"],
                 "url": f"{BASE_URL}/{c['id']}/" if c["status"] == "open" else f"{BASE_URL}/"}
                for i, c in enumerate(CERTS)
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": "어떤 자격증 기출문제를 풀 수 있나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": f"지금은 공인중개사 {broker['rounds']}개 회차 {total_q}문항을 수록했습니다. 감정평가사·주택관리사·행정사는 같은 화면 구조로 순차 추가합니다."}},
                {"@type": "Question", "name": "공인중개사는 몇 교시까지 있나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "1차 1교시(부동산학개론 40·민법 및 민사특별법 40, 80문항 100분), 2차 1교시(공인중개사법령 및 중개실무 40·부동산공법 40, 80문항 100분), 2차 2교시(부동산공시에 관한 법령 및 부동산 관련 세법 40문항, 50분)입니다."}},
                {"@type": "Question", "name": "회원가입이나 결제가 필요한가요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "아니요. 모든 문제와 해설은 무료이고 오답노트·북마크는 브라우저에만 저장됩니다."}},
            ],
        },
    ]
    body = f"""<main id="main">
<section class="hero"><div class="wrap hero-grid">
  <div>
    <span class="chip brand">{SITE} · 자격증 기출 CBT 허브</span>
    <h1 class="hero-h1"><span class="hl"><span class="nw">자격증마다 다른 시험을,</span></span><span class="hl"><span class="nw">하나의 CBT 화면으로</span></span></h1>
    <p class="lead">국가·민간 자격증 기출문제를 한곳에서 풉니다. ① 자격증 → ② 연도 → ③ 차수 순서로 고르면 그 차수의 과목이 1교시부터 차례로 열리고, 타이머·OMR·자동 채점·문항별 해설이 같은 방식으로 이어집니다.</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="#select">3단계로 기출 고르기</a>
      <a class="btn btn-ghost" href="cbt.html?exam={latest['id'] if latest else 'j37-1st'}&amp;mode=exam">최근 회차 바로 풀기</a>
    </div>
    <div class="stats">
      <div><b>{len(CERTS)}</b><span>자격증 (수록 {sum(1 for c in CERTS if c['status'] == 'open')})</span></div>
      <div><b>{total_q}</b><span>수록 문항</span></div>
      <div><b>{broker['rounds']}</b><span>회차</span></div>
      <div><b>0원</b><span>이용료</span></div>
    </div>
  </div>
  <div class="hero-card">
    <div class="row"><span class="chip brand">통합 CBT</span><span class="chip">회원가입 없이</span></div>
    <h3>한 화면에서 자격증을 골라 풀기</h3>
    <p>{len(CERTS)}종 가운데 {sum(1 for c in CERTS if c['status'] == 'open')}종 수록 · {broker['rounds']}개 회차 {total_q}문항</p>
    <ul class="check">
      <li>교시·과목별 타이머와 OMR 답안지</li>
      <li>문항마다 핵심 이유·근거 법령·판례</li>
      <li>오답노트·단원별 정답률 저장</li>
    </ul>
    <a class="btn btn-primary btn-sm" href="cbt.html?exam={latest['id'] if latest else 'j37-1st'}&amp;mode=exam">최근 회차 바로 풀기</a>
  </div>
</div></section>

<section id="certs" style="padding-top:34px"><div class="wrap">
  <h2 class="sec-title">자격증 선택</h2>
  <p class="sec-sub">① 자격증 → ② 연도 → ③ 차수 순서로 고르면, 그 차수의 과목이 1교시부터 차례로 나옵니다. 수록이 끝난 자격증부터 바로 풀 수 있습니다.</p>
  {flow}
  <h3 class="sec-h3">자격증별 수록 현황</h3>
  <div class="cards cert-grid">{cards}</div>
</div></section>

<section><div class="wrap">
  <h2 class="sec-title">공인중개사 교시 구성</h2>
  <p class="sec-sub">공인중개사는 1차 1교시, 2차 1교시, 2차 2교시로 나뉩니다. 교시마다 과목과 문항 수, 시험 시간이 다릅니다.</p>
  <div class="prose" style="max-width:none">
    <table>
      <thead><tr><th>교시</th><th>과목</th><th style="text-align:center">문항</th><th style="text-align:center">시간</th></tr></thead>
      <tbody>{stage_rows}</tbody>
    </table>
    <p>과목별 100점 환산 40점 이상, 전 과목 평균 60점 이상이면 합격입니다. 한 과목이라도 40점 미만이면 불합격이므로, 교시별로 약한 과목을 먼저 확인하는 편이 좋습니다.</p>
  </div>
</div></section>

<section><div class="wrap">
  <h2 class="sec-title">기출이음에서 하는 일</h2>
  <div class="cards">
    <article class="card"><div class="row"><span class="chip">1</span></div><h3>실전과 같은 응시 화면</h3><p>교시별 문항 수와 시간에 맞춘 타이머, OMR 답안지, 자동 채점, 과락 판정까지 실제 시험 흐름대로 풀어 봅니다.</p></article>
    <article class="card"><div class="row"><span class="chip">2</span></div><h3>핵심 이유 · 근거 · 오답 쟁점</h3><p>해설은 한두 줄 핵심 이유를 먼저 보여 주고, 근거 법령 조항과 판례 요지, 틀린 선지의 쟁점을 태그로 붙여 한눈에 읽히게 정리했습니다.</p></article>
    <article class="card"><div class="row"><span class="chip">3</span></div><h3>오답노트 · 단원 통계</h3><p>틀린 문항은 자동으로 쌓이고, 단원별 정답률로 다음에 풀 회차와 과목 순서를 정할 수 있습니다.</p></article>
  </div>
</div></section>

<section><div class="wrap prose">
  <h2>왜 자격증 → 연도 → 차수 순서인가</h2>
  <p><b><span class="wm-a">기출</span><span class="wm-em">이음</span></b>은 자격증마다 다른 시험 구조를 그대로 담습니다. 공인중개사는 1차·2차와 교시가 나뉘고, 자격증이 바뀌면 과목 이름과 문항 수가 달라집니다. 그래서 ① 자격증을 고르고 ② 연도를 고른 뒤 ③ 차수를 고르면, 그 차수의 과목이 1교시부터 차례로 열립니다. 새 자격증이 늘어도 같은 화면과 같은 해설 형식을 그대로 쓰기 때문에, 한 번 익힌 사용법이 다른 자격증에서도 통합니다.</p>
  <h2>자주 묻는 질문</h2>
  <p><b>다른 자격증은 언제 열리나요?</b> 감정평가사·주택관리사·행정사를 같은 구조로 준비하고 있습니다. 시험문제지와 정답의 이용 조건(공공누리 유형)을 확인한 뒤 수록하며, 준비가 끝난 자격증부터 카드가 열립니다.</p>
  <p><b>정답은 어떻게 확인했나요?</b> 한국산업인력공단 Q-Net 자료실의 시험문제지와 최종정답 PDF를 내려받아 문항별로 대조했습니다. 복수정답으로 처리된 문항도 그대로 반영합니다.</p>
  <p><b>저작권 문제는 없나요?</b> 국가전문자격 시험문제지·최종정답은 공공누리 제1유형(출처표시)으로 공개되어 상업적 이용과 변경이 가능합니다. 출처를 표시하고 해설은 이 사이트가 직접 작성했습니다.</p>
</div></section>
</main>"""
    verify_head = "".join(
        f'<meta name="{k}" content="{v}">\n'
        for k, v in (("google-site-verification", VERIFY["google"]),
                     ("naver-site-verification", VERIFY["naver"])) if v)
    write("index.html", page(title, desc, body, rel="", active="certs", jsonld=jsonld, canonical="", exams=exams,
                             extra_head=verify_head, ogtype="website"))


def broker_page(exams, cert=None):
    """공인중개사 — ② 연도 → ③ 차수 순차 선택 화면(①은 이미 공인중개사)."""
    cert = cert or CERT_BY_ID["broker"]
    xs = cert_exams(exams, cert["id"])
    total_q = sum(e["questionCount"] for e in xs)
    rounds = group_rounds(xs)
    latest = xs[0] if xs else None
    flow = select_flow(
        exams, cert["id"], rel="../", anchor="select",
        heading="기출문제 선택",
        lead="① 자격증 → ② 연도 → ③ 차수를 차례로 고르면, 그 차수의 과목이 1교시부터 순서대로 열립니다. 과목을 누르면 학습 모드, 실전 모의고사는 교시 단위로 시작합니다.")
    title = brand_title(f"공인중개사 기출문제 CBT — 1차 1교시·2차 1교시·2차 2교시 {total_q}문항")
    desc = (f"{SITE} 공인중개사 기출문제 {total_q}문항을 연도 → 차수 순서로 골라 교시·과목별로 풉니다. "
            f"1차 1교시(부동산학개론·민법), 2차 1교시(중개사법·부동산공법), 2차 2교시(부동산공시에 관한 법령 및 부동산 관련 세법)를 실제 CBT 화면과 문항별 해설로 제공합니다.")
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": title,
            "url": f"{BASE_URL}/broker/",
            "inLanguage": "ko",
            "description": desc,
            "isPartOf": {"@type": "WebSite", "name": SITE, "url": BASE_URL + "/"},
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "자격증", "item": BASE_URL + "/"},
                {"@type": "ListItem", "position": 2, "name": "공인중개사", "item": f"{BASE_URL}/broker/"},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": "공인중개사 2차는 교시가 어떻게 나뉘나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "2차 1교시는 공인중개사법령 및 중개실무 40문항과 부동산공법 40문항으로 80문항 100분이고, 2차 2교시는 부동산공시에 관한 법령 및 부동산 관련 세법 40문항으로 50분입니다."}},
                {"@type": "Question", "name": "교시를 따로 풀 수 있나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "네. 연도와 차수를 고르면 그 차수의 교시가 1교시부터 차례로 나오고, 교시 안의 과목을 누르면 그 과목만 학습 모드로 풉니다. 실전 모의고사는 교시 단위로 시작합니다."}},
                {"@type": "Question", "name": "해설에는 무엇이 들어 있나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "문항마다 정답인 이유를 한두 줄로 요약하고, 근거 법령 조항이나 판례 요지, 틀린 선지의 핵심 쟁점을 함께 붙였습니다."}},
            ],
        },
    ]
    body = f"""<main id="main">
<section class="hero"><div class="wrap hero-grid">
  <div>
    <span class="chip brand">공인중개사 · 국가전문자격</span>
    <h1 class="hero-h1"><span class="hl"><span class="nw">공인중개사 기출,</span> <span class="nw">1차부터</span></span><span class="hl"><span class="nw">2차 마지막 교시까지</span></span></h1>
    <p class="lead">자격증 → 연도 → 차수 순서로 고르면 그 차수의 과목이 1교시부터 차례로 열립니다. 교시마다 실제 시험 시간에 맞춰 풀고, 정답은 공단 최종정답과 전수 대조했습니다.</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="#select">연도·차수 골라 시작하기</a>
      <a class="btn btn-ghost" href="../cbt.html?exam={latest['id'] if latest else 'j37-1st'}&amp;mode=exam">최신 회차 바로 풀기</a>
    </div>
    <div class="stats">
      <div><b>{total_q}</b><span>수록 문항</span></div>
      <div><b>{len(rounds)}</b><span>회차</span></div>
      <div><b>3</b><span>교시</span></div>
      <div><b>0원</b><span>이용료</span></div>
    </div>
  </div>
  <div class="hero-card">
    <div class="row"><span class="chip brand">최신</span><span class="chip">{latest['year'] if latest else ''}년</span></div>
    <h3>{esc(latest['label']) if latest else ''} {esc(stage_label(latest)) if latest else ''}</h3>
    <p>{latest['date'] if latest else ''} 시행 · {latest['questionCount'] if latest else 0}문항 · {latest['durationMin'] if latest else 0}분</p>
    <ul class="check">
      {"".join(f'<li>{esc(s["name"])} {s["count"]}문항</li>' for s in (latest["subjects"] if latest else []))}
      <li>정답 전수 대조 완료</li>
    </ul>
    <a class="btn btn-primary btn-sm" href="../cbt.html?exam={latest['id'] if latest else 'j37-1st'}&amp;mode=exam">바로 풀기</a>
  </div>
</div></section>

<section id="rounds" style="padding-top:30px" aria-label="기출문제 선택"><div class="wrap">
  {flow}
  {all_rounds(exams, rel="../")}
  <div class="ad-slot" data-ad="home-mid"><div class="ad-inner">광고 영역</div></div>
</div></section>

<section><div class="wrap">
  <div class="partner-slot" data-partner="books" data-title="공인중개사 수험서·용품 추천"><div class="ad-inner">광고 영역</div></div>
</div></section>

<section><div class="wrap">
  <h2 class="sec-title">교시별 학습 포인트</h2>
  <div class="cards">
    <article class="card"><div class="row"><span class="chip brand">1차 1교시</span></div><h3>학개론 · 민법</h3><p>학개론은 계산 문항(수익률·현금흐름·감정평가)에서 단위를 통일하는 습관이 점수를 가릅니다. 민법은 판례 지문에서 결론보다 ‘어떤 요건이 문제되었는지’를 표시해 두면 흔들리지 않습니다.</p></article>
    <article class="card"><div class="row"><span class="chip brand">2차 1교시</span></div><h3>중개사법 · 부동산공법</h3><p>중개사법은 등록·자격·금지행위·중개보수처럼 숫자와 주체가 바뀌는 조문이 반복됩니다. 부동산공법은 국토계획법의 용도지역·지구, 도시개발·정비사업, 건축법의 허가·신고 대상을 표로 묶어 두면 빠르게 판단할 수 있습니다.</p></article>
    <article class="card"><div class="row"><span class="chip brand">2차 2교시</span></div><h3>공시법 · 세법</h3><p>공시법은 지적공부 등록사항·지목·축척·토지이동 신고처럼 절차와 기한이 문제됩니다. 세법은 취득세·재산세·종합부동산세·양도소득세의 납세의무자와 과세표준·세율 구조를 과세기준일과 함께 정리하세요.</p></article>
  </div>
</div></section>

<section><div class="wrap prose">
  <h2>공인중개사 기출문제, 어떤 순서로 풀까</h2>
  <p>최근 회차를 먼저 풀어 출제 경향을 확인하고, 틀린 단원을 앞 회차에서 다시 찾아 푸는 순서가 효율적입니다. 1차를 준비하는 중이라면 1차 1교시만, 2차를 준비한다면 2차 1교시와 2차 2교시를 나눠 풉니다. 2차 2교시는 40문항 50분이라 시간이 짧으므로, 실전 모의고사로 시간 감각을 먼저 익히는 편이 좋습니다.</p>
  <h2>해설은 이렇게 읽습니다</h2>
  <p>정답을 고른 뒤에는 ① 정답인 이유 한두 줄, ② 근거 법령 조항이나 판례 요지, ③ 다른 선지가 왜 틀렸는지 순서로 봅니다. 더 자세한 설명이 필요할 때만 ‘해설 자세히 보기’를 펼치면 되므로, 80문항을 한 번에 복습해도 스크롤이 길어지지 않습니다.</p>
  <h2>출처 및 이용 조건</h2>
  <p>시험문제지와 최종정답은 한국산업인력공단 Q-Net(공공누리 제1유형) 자료를 사용했습니다. 이 사이트는 공단의 공식 서비스가 아니며, 공단이 보증하거나 후원하지 않습니다.</p>
</div></section>
</main>"""
    write("broker/index.html", page(title, desc, body, rel="../", active="past", jsonld=jsonld,
                                   canonical="broker/", exams=exams))


def cbt_page(exams):
    # 회차·교시 선택기의 닫힌 표시가 곧 시험 이름이 된다(상단 제목을 따로 두지 않아 겹침·잘림이 없다).
    #  · 가장 긴 항목이 '2026년 제37회 공인중개사 1차 1교시'라 폰 390px에서도 잘리지 않는다.
    #  · 정렬은 연도 최신순, 같은 연도 안에서는 1교시 → 2교시 오름차순(교시 키 순서).
    ordered = sorted(exams, key=lambda e: (-int(e.get("year") or 0),
                                           STAGE_ORDER.index(stage_key(e)) if stage_key(e) in STAGE_ORDER else 9))
    opts = ""
    for e in ordered:
        opts += f'<option value="{e["id"]}">{esc(e["title"])}</option>'
    title = brand_title("문제 풀이 — 자격증 기출문제 CBT")
    desc = f"{SITE} 문제 풀이 화면입니다. 공인중개사 1차 1교시·2차 1교시·2차 2교시 기출문제를 실전 CBT 화면으로 풀어보세요. 타이머·OMR·자동 채점·문항별 해설과 오답노트를 제공합니다."
    # 응시 화면 구조 (2026-12-15 개편)
    #  · 상단은 두 줄로 줄인다: ① 뒤로가기 + 회차·교시 선택기(=시험 이름) + 문항 요약 ② 과목 칩(한 줄, 넘치면 옆으로 스크롤)
    #  · 화면에 붙는 바는 한 줄(40px)만: 모드 · 남은 시간 · 현재 문항 · 진행바. 제출 버튼은 폭에 따라 한 곳에만 둔다.
    body = f"""<div class="exam-bar" id="examBar">
  <div class="wrap exam-bar-top">
    <a class="icon-btn exam-back" href="./broker/index.html" aria-label="공인중개사 기출 목록으로">←</a>
    <label class="exam-select-wrap"><span class="scHdn">회차·교시 선택</span>
      <select id="examSelect" class="exam-select" aria-label="회차·교시 선택">{opts}</select></label>
    <div class="exam-sub" id="examSub">전체 과목 · {exams[0]['questionCount']}문항</div>
  </div>
  <div class="wrap subj-bar" id="subjectChips" aria-label="과목 선택"></div>
</div>

<div class="exam-dock" id="examDock">
  <div class="dock-inner">
    <span class="dock-mode" id="dockMode">문제 풀이</span>
    <div class="timer" id="timer" style="display:none">--:--</div>
    <span class="dock-count" id="dockCount"><b>1</b> / {exams[0]['questionCount']}</span>
    <button class="btn btn-primary btn-sm dock-submit" id="submitBtn" style="display:none">답안 제출</button>
  </div>
  <div class="progress dock-progress" aria-hidden="true"><i id="progressBar"></i></div>
</div>

<main class="wrap">
  <div class="cbt-shell">
    <div class="cbt-main">
      <section id="questionArea" aria-live="polite"></section>
      <!-- 문항 묶음 사이 비침해 광고: 문제 카드 아래(본문 흐름)에만 둔다.
           광고 단위가 없으면 CSS 기본값(display:none)으로 아무 자리도 차지하지 않는다. -->
      <div class="ad-band" id="qAdBand" hidden>
        <div class="ad-slot" data-ad="cbt-feed"><div class="ad-inner">광고</div></div>
        <div class="partner-slot" data-partner data-title="쿠팡 추천 상품"></div>
      </div>
      <div class="ad-band" id="resultAd" hidden>
        <div class="ad-slot" data-ad="cbt-result"><div class="ad-inner">광고</div></div>
        <div class="partner-slot" data-partner data-title="쿠팡 추천 상품"></div>
      </div>
    </div>
    <aside class="omr" id="omr">
      <div class="omr-card">
        <h3>답안지 (OMR)</h3>
        <div class="sub">번호를 누르면 해당 문항으로 이동합니다</div>
        <div class="omr-grid" id="omrGrid"></div>
        <div class="omr-legend">
          <span><i style="background:var(--brand)"></i>답함</span>
          <span><i style="background:var(--flag)"></i>나중에</span>
          <span><i style="background:var(--line)"></i>미답</span>
        </div>
        <div class="omr-sub" id="omrStats"></div>
      </div>
      <div class="ad-slot rail-ad" data-ad="cbt-rail"><div class="ad-inner">광고</div></div>
    </aside>
  </div>
</main>

<div class="mobile-bar">
  <button class="btn btn-ghost btn-sm" id="mobilePrev">← 이전</button>
  <button class="btn btn-primary btn-sm" id="mobileSubmit" style="display:none">제출</button>
  <button class="btn btn-ghost btn-sm" id="mobileNext">다음 →</button>
</div>

<div class="modal" id="modal" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
  <div class="modal-card">
    <h3 id="modalTitle">확인</h3>
    <p id="modalBody"></p>
    <div class="row">
      <button class="btn btn-ghost btn-sm" id="modalCancel">취소</button>
      <button class="btn btn-primary btn-sm" id="modalOk">확인</button>
    </div>
  </div>
</div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>

<!-- 채점 결과 화면에 붙는 '머리 식히기' 카드. app.js가 복제해 결과 카드 아래에 넣는다.
     버튼 라벨에 괄호를 쓰지 않는다. 브랜드명은 '하루이음'으로 확정되어 있다. -->
<template id="restCardTpl">
  <div class="rest-card">
    <div class="rest-card-copy">
      <h3 class="rest-card-title">머리 식히기</h3>
      <p class="rest-card-lede">오늘 문제 풀이를 완료하셨습니다! 잠깐 머리를 식히러 가시겠습니까?</p>
    </div>
    <div class="rest-card-actions">
      <button class="btn btn-ghost btn-sm" type="button" id="restStayBtn">다시 풀기 · 오답 검토</button>
      <a class="btn btn-primary btn-sm" id="restGamesBtn" href="https://eum-studio.github.io/Games/?from=cbt" target="_blank" rel="noopener">☕ 하루이음에서 머리 식히기 ↗</a>
    </div>
  </div>
</template>

<script src="./assets/js/data.js?v={ASSET_VER}"></script>
<script src="./assets/js/app.js?v={ASSET_VER}"></script>
<script src="./assets/js/ads.js"></script>
</body>
</html>
"""
    # cbt.html 은 응시 화면이다. 검색 색인은 막지만, 문제 카드 아래(본문 흐름)와 결과 화면에는
    # 광고 슬롯을 둔다(2026-12-15 사용자 지시: 제 기능 우선, 광고는 잘 드러나게).
    write("cbt.html", f"""<!DOCTYPE html>
<html lang="ko" data-theme="light">
<head>
{head_common("./")}<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="noindex,follow">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE}">
<meta property="og:title" content="{esc(title)}">
</head>
<body class="cbt">
<a class="skip" href="#questionArea">문제로 바로 가기</a>
{header("./", "study")}
{body}""")


def data_js(exams):
    write("assets/js/data.js", "window.CBT_EXAMS = " + json.dumps(exams, ensure_ascii=False, separators=(",", ":")) + ";\n")


def sitemap(exams):
    today = datetime.date.today().isoformat()
    urls = [("", "1.0"), ("broker/", "0.95"), ("about.html", "0.5"), ("privacy.html", "0.3"), ("terms.html", "0.3"), ("contact.html", "0.4")]
    for e in exams:
        urls.append((f"past/{e['id']}/", "0.9"))
        for s in e["subjects"]:
            urls.append((f"past/{e['id']}/{s['id']}.html", "0.9"))
    items = "".join(
        f"<url><loc>{BASE_URL}/{u}</loc><lastmod>{today}</lastmod><changefreq>monthly</changefreq><priority>{p}</priority></url>"
        for u, p in urls)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + items + "</urlset>\n")
    write("robots.txt", f"""User-agent: *
Allow: /
Disallow: /cbt.html

Sitemap: {BASE_URL}/sitemap.xml
""")


def main():
    global BASE_URL
    args = sys.argv[1:]
    if "--base" in args:
        BASE_URL = args[args.index("--base") + 1].rstrip("/")
    exams = load_exams()
    data_js(exams)
    hub_page(exams)
    broker_page(exams)
    cbt_page(exams)
    for e in exams:
        round_page(e, exams)
        for s in e["subjects"]:
            subject_page(e, s, exams)
    sitemap(exams)
    print("done. BASE_URL =", BASE_URL, "| exams:", [e["id"] for e in exams])


if __name__ == "__main__":
    main()
