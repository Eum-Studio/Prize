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
BASE_URL = "https://prize7777777.github.io/Prize"
DATA_DIR = os.path.join(ROOT, "data")
CIRC = ["①", "②", "③", "④", "⑤"]
SITE = "기출이음"
BLOG_URL = "https://prize7777777.github.io/Blog/"
BLOG_NAME = "기준이음"
YOUTUBE_URL = "https://www.youtube.com/channel/UCwHVXyWldxmwQq6mH-HA8TQ"
YOUTUBE_NAME = "피치"
# 검색엔진·포털에서 함께 잡히도록 하는 보조 명칭
SITE_ALT = ["기출이음 CBT", "중개사 기출이음"]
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

# 검색엔진·포털 노출용 기본 키워드 (브랜드명 포함)
KEYWORDS = "기출이음, 공인중개사 기출문제, 공인중개사 시험, 기출문제 무료 풀이, 부동산학개론, 민법"

# 검색엔진 소유확인 토큰 (발급 후 여기에 넣고 build.py 재실행)
ASSET_VER = "20261214b"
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


def header(rel="", active=""):
    def cls(k):
        return ' aria-current="page"' if k == active else ""
    return f"""<header class="site-header">
  <div class="wrap">
    <a class="logo" href="{rel}index.html" aria-label="{SITE} 홈">{LOGO_MARK}<span class="logo-word">{WORDMARK}</span></a>
    <nav class="nav" aria-label="주요 메뉴">
      <a href="{rel}index.html#rounds"{cls('past')}>기출문제</a>
      <a href="{rel}cbt.html?exam=j37-1st&amp;mode=study"{cls('study')}>문제풀이</a>
      <a href="{rel}cbt.html?exam=j37-1st&amp;mode=wrong">오답노트</a>
      <a href="{rel}about.html"{cls('about')}>소개</a>
    </nav>
    <div class="header-tools"><button class="icon-btn" id="themeBtn" aria-label="테마 전환"></button></div>
  </div>
</header>"""


def footer(rel="", exams=None):
    exams = exams or []
    rounds = "".join(
        f'      <a href="{rel}past/{e["id"]}/index.html">{esc(e["label"])} {esc(exam_track(e))}</a>\n'
        for e in exams)
    specials = "".join(
        f'      <a href="{rel}past/{e["id"]}/civil.html">제{e["round"]}회 민법</a>\n'
        for e in exams[:1])
    latest = exams[0]["id"] if exams else "j37-1st"
    return f"""<footer class="site-footer">
  <div class="wrap footer-grid">
    <div><div class="brandline">{WORDMARK}</div>
      <small>공인중개사 기출문제를 실제 CBT 화면으로 풀고, 문항별 해설과 오답노트로 복습하는 학습 사이트입니다. 시험문제지와 정답은 한국산업인력공단 Q-Net의 공공누리 제 #1유형 자료를 이용했습니다.</small></div>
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
      <a href="{rel}contact.html">문의</a></div>
    <div><h4>함께 보기</h4>
      <a href="{BLOG_URL}" target="_blank" rel="noopener">{BLOG_NAME} — 생활 제도 정보 블로그</a>
      <a href="{YOUTUBE_URL}" target="_blank" rel="noopener">유튜브 ‘{YOUTUBE_NAME}’ 쇼츠</a></div>
  </div>
  <div class="wrap" style="margin-top:22px">
    <small>© 2026 {SITE}. 시험문제지·정답의 출처는 한국산업인력공단이며 공공누리 제1유형(출처표시) 조건에 따라 이용합니다. 해설은 이 사이트가 직접 작성했습니다.</small>
  </div>
</footer>
{THEME_SCRIPT}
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
    refs = ""
    if q.get("refs"):
        refs = '<div class="refs">' + "".join(f'<span class="ref">{esc(r)}</span>' for r in q["refs"]) + "</div>"
    notes = ""
    if q.get("notes"):
        rows = ""
        if len(q["notes"]) == len(q["choices"]):
            for i, n in enumerate(q["notes"]):
                mark = "ok" if (i + 1) in ok else ""
                rows += f'<li class="{mark}"><span class="nm">{i+1}</span>{esc(n)}</li>'
            title = "선지별 검토"
        else:
            for n in q["notes"]:
                rows += f'<li><span class="nm">·</span>{esc(n)}</li>'
            title = "구성 지문 검토"
        notes = f'<div class="review"><div class="review-t">{title}</div><ul>{rows}</ul></div>'
    return f"""<article class="qitem" id="q{q['no']}">
  <div class="top"><span class="n">{q['no']}번</span><span class="q-unit">{esc(q.get('unit',''))}</span></div>
  <p class="txt">{esc(q['stem'])}</p>
  {mat}
  <div class="choices" role="list">{ch}</div>
  <div class="ans">정답 {answer_label(q)}</div>
  <div class="exp">{esc(q['explain'])}</div>
  {notes}
  {refs}
</article>"""


def subject_page(exam, subject, exams):
    qs = subject["questions"]
    toc = "".join(f'<a href="#q{q["no"]}">{q["no"]}</a>' for q in qs)
    items = "\n".join(question_html(q) for q in qs)
    round_no = exam["round"]
    has_review = any(q.get("notes") for q in qs)
    review_desc = "과 선지별 검토를" if has_review else "과 근거 법령을"
    review_hero = "선지별 판단 근거" if has_review else "근거 법령"
    units = units_of(subject)
    title = brand_title(f"{exam['label']} 공인중개사 {subject['name']} 기출문제 정답·해설 ({len(qs)}문항)")
    desc = (f"{exam['label']} 공인중개사 {exam_track(exam)} {subject['name']} {len(qs)}문항의 문제와 공식 정답, 문항별 해설{review_desc} 한 페이지에 정리했습니다. "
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
        f'<a class="btn btn-ghost btn-sm" href="../{e["id"]}/{subject["id"]}.html">{e["year"]}년 제{e["round"]}회 {exam_track(e)}</a>'
        for e in other)
    body = f"""<main id="main">
<section class="past-hero"><div class="wrap">
  <div class="crumbs"><a href="../../index.html">홈</a> › <a href="index.html">{esc(exam['shortTitle'])}</a> › {esc(subject['name'])}</div>
  <h1>{esc(exam['label'])} {esc(subject['name'])} 기출문제</h1>
  <p style="color:var(--sub);margin:0 0 16px">{exam['date']} 시행 · {len(qs)}문항 · 정답은 공단 최종정답 PDF와 1:1 대조했습니다. 문항마다 핵심 개념과 {review_hero}를 함께 정리했습니다.</p>
  <div class="actions" style="display:flex;gap:8px;flex-wrap:wrap">
    <a class="btn btn-primary btn-sm" href="../../cbt.html?exam={exam['id']}&amp;subject={subject['id']}&amp;mode=study">이 과목 CBT로 풀기</a>
    <a class="btn btn-ghost btn-sm" href="index.html">회차 전체 보기</a>
    {rel_links}
  </div>
  <div class="toc" aria-label="문항 바로가기">{toc}</div>
</div></section>
<section style="padding-top:26px"><div class="wrap">
  <div class="ad-slot" data-ad="top"><div class="ad-inner">광고 영역</div></div>
  <div class="qlist">{items}</div>
  <div class="ad-slot" data-ad="bottom"><div class="ad-inner">광고 영역</div></div>
  <div class="notice" style="margin-top:18px"><div class="ic">ⓘ</div><div>
    <b>출처</b> — 시험문제지와 최종정답: 한국산업인력공단 Q-Net, 공공누리 제1유형(출처표시). 해설{"과 선지별 검토" if has_review else ""}는 이 사이트가 직접 작성했습니다.
    공단의 공식 서비스가 아니며, 공단이 보증하지 않습니다.
  </div></div>
  <div class="prose"><h2>{esc(subject['name'])} 학습 포인트</h2>
    <p>{units_lead}{"정답만 확인하기보다 각 문항의 ‘선지별 검토’를 읽으면 왜 다른 선지가 틀렸는지 함께 익힐 수 있습니다." if has_review else "정답만 확인하기보다 문항마다 붙은 해설과 근거 법령을 함께 읽으면 판단 기준이 남습니다."}</p>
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
        f'<a class="btn btn-ghost btn-sm" href="../{e["id"]}/index.html">{e["year"]}년 제{e["round"]}회 {exam_track(e)}</a>' for e in other)
    body = f"""<main id="main">
<section class="past-hero"><div class="wrap">
  <div class="crumbs"><a href="../../index.html">홈</a> › {esc(exam['shortTitle'])}</div>
  <h1>{esc(exam['label'])} 공인중개사 {esc(stage)} 기출문제</h1>
  <p style="color:var(--sub);margin:0 0 6px">{exam['date']} 시행 · {exam['questionCount']}문항 · {exam['durationMin']}분 · {esc(subject_line(exam))}</p>
  <p style="color:var(--sub);margin:0 0 16px">정답은 공단 최종정답 PDF와 1:1 대조했고, 해설은 현행 법령·판례를 확인해 작성했습니다.</p>
  <div class="actions" style="display:flex;gap:8px;flex-wrap:wrap">
    <a class="btn btn-primary btn-sm" href="../../cbt.html?exam={exam['id']}&amp;mode=exam">실전 모의고사 ({exam['durationMin']}분)</a>
    <a class="btn btn-ghost btn-sm" href="../../cbt.html?exam={exam['id']}&amp;mode=study">학습 모드</a>
    {rel_links}
  </div>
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


def index_page(exams):
    total_q = sum(e["questionCount"] for e in exams)
    cards = ""
    for e in exams:
        qs = "".join(f"<span>{s['name']} {s['count']}</span>" for s in e["subjects"])
        cards += f"""<article class="card round-card">
  <div class="row"><span class="chip brand">{e['year']}년</span><span class="chip">{e['round']}회</span><span class="chip">{e['questionCount']}문항</span></div>
  <h3>{esc(e['label'])} 공인중개사 {esc(exam_stage(e))}</h3>
  <p>{e['date']} 시행 · {esc(subject_line(e))}</p>
  <div class="meta">{qs}</div>
  <div class="actions">
    <a class="btn btn-primary btn-sm" href="past/{e['id']}/index.html">정답·해설</a>
    <a class="btn btn-ghost btn-sm" href="cbt.html?exam={e['id']}&amp;mode=exam">실전 모의고사</a>
    <a class="btn btn-ghost btn-sm" href="cbt.html?exam={e['id']}&amp;mode=study">학습 모드</a>
  </div></article>"""
    rl = rounds_label(exams)
    title = brand_title(f"공인중개사 기출문제 CBT — {rl} {total_q}문항 무료 풀이")
    desc = (f"{SITE}은 공인중개사 기출문제 {total_q}문항({rl})을 실제 CBT 화면으로 풀고, 문항별 해설·오답노트·단원별 정답률로 복습하는 무료 사이트입니다. "
            f"공단 최종정답 전수 대조, 회원가입 없이 이용.")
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
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": "공인중개사 시험은 몇 문항인가요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "1차 1교시는 부동산학개론 40문항, 민법 및 민사특별법 40문항으로 모두 80문항이며 시험 시간은 100분입니다. 2차 1교시는 공인중개사법령 및 중개실무와 부동산공법 각 40문항, 100분입니다."}},
                {"@type": "Question", "name": "기출문제 정답은 믿을 수 있나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "한국산업인력공단 Q-Net이 공개한 최종정답 PDF를 내려받아 문항별로 대조했습니다. 회차별 문항 전수 대조 결과는 콘텐츠 검증 노트에 기록되어 있습니다."}},
                {"@type": "Question", "name": "회원가입이나 결제가 필요한가요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "아니요. 모든 문제와 해설은 무료이며, 오답노트·북마크는 브라우저에만 저장되어 서버로 전송되지 않습니다."}},
                {"@type": "Question", "name": "합격 기준은 어떻게 되나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "과목별 100점 만점 환산 40점 이상, 전 과목 평균 60점 이상이면 합격입니다. 한 과목이라도 40점 미만이면 불합격입니다."}},
            ],
        },
    ]
    hero_subjects = "".join(f'<li>{esc(s["name"])} {s["count"]}문항</li>' for s in exams[0]["subjects"])
    body = f"""<main id="main">
<section class="hero"><div class="wrap hero-grid">
  <div>
    <span class="chip brand">{SITE} · 공인중개사 기출</span>
    <h1 class="hero-h1"><span class="hl"><span class="nw">기출문제를 실제</span> <span class="nw">CBT 화면으로,</span></span><span class="hl"><span class="nw">문항별 해설까지</span> <span class="nw">한 번에</span></span></h1>
    <p class="lead">{rl} {total_q}문항을 타이머·OMR·자동 채점으로 풀고, 틀린 문항은 오답노트로 다시 봅니다. 정답은 공단 최종정답과 전수 대조했습니다.</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="cbt.html?exam={exams[0]['id']}&amp;mode=exam">최신 회차 실전 모의고사</a>
      <a class="btn btn-ghost" href="past/{exams[0]['id']}/index.html">정답·해설 먼저 보기</a>
    </div>
    <div class="stats">
      <div><b>{total_q}</b><span>누적 문항</span></div>
      <div><b>{len(exams)}</b><span>회차</span></div>
      <div><b>{total_q}</b><span>문항별 해설</span></div>
      <div><b>0원</b><span>이용료</span></div>
    </div>
  </div>
  <div class="hero-card">
    <div class="row"><span class="chip brand">최신</span><span class="chip">{exams[0]['year']}년</span></div>
    <h3>{esc(exams[0]['label'])} {esc(exam_stage(exams[0]))}</h3>
    <p>{exams[0]['date']} 시행 · {exams[0]['questionCount']}문항 · {exams[0]['durationMin']}분</p>
    <ul class="check">
      {hero_subjects}
      <li>정답 전수 대조 완료</li>
    </ul>
    <a class="btn btn-primary btn-sm" href="cbt.html?exam={exams[0]['id']}&amp;mode=exam">바로 풀기</a>
  </div>
</div></section>

<section id="rounds" style="padding-top:34px"><div class="wrap">
  <h2 class="sec-title">회차별 기출문제</h2>
  <p class="sec-sub">회차를 고르면 정답표와 과목별 해설 페이지로 이동합니다. CBT로 바로 풀 수도 있습니다.</p>
  <div class="cards">{cards}</div>
  <div class="ad-slot" data-ad="home-mid"><div class="ad-inner">광고 영역</div></div>
</div></section>

<section><div class="wrap">
  <div class="partner-slot" data-partner="books" data-title="공인중개사 수험서·용품 추천"><div class="ad-inner">광고 영역</div></div>
</div></section>

<section><div class="wrap">
  <h2 class="sec-title">이 사이트로 공부하는 방법</h2>
  <div class="cards">
    <article class="card"><div class="row"><span class="chip">1</span></div><h3>실전처럼 100분</h3><p>타이머와 OMR로 실제 시험처럼 풀고 제출하면 과목별 점수와 과락 여부가 바로 나옵니다.</p></article>
    <article class="card"><div class="row"><span class="chip">2</span></div><h3>해설·선지별 검토</h3><p>문항마다 정답 근거를 붙였고, 제35·36회는 ①~⑤ 각 선지가 왜 틀렸는지까지 정리되어 있어 찍어서 맞힌 문제도 확실히 남습니다.</p></article>
    <article class="card"><div class="row"><span class="chip">3</span></div><h3>오답노트·단원 통계</h3><p>틀린 문항은 자동 저장되고, 단원별 정답률로 약한 부분을 확인해 다음 회차 학습 순서를 정할 수 있습니다.</p></article>
  </div>
</div></section>

<section><div class="wrap prose">
  <h2>기출이음, 공인중개사 기출문제를 어떻게 담았나</h2>
  <p><b><span class="wm-a">기출</span><span class="wm-em">이음</span></b>은 {rl} 공인중개사 1차·2차 기출문제 {total_q}문항을 실제 CBT 화면과 해설 페이지로 정리한 무료 학습 사이트입니다. 회원가입 없이 문제를 풀고, 틀린 문항은 오답노트로 다시 볼 수 있습니다.</p>
  <h2>공인중개사 1차 기출문제, 무엇부터 풀어야 할까</h2>
  <p>1차 1교시는 부동산학개론 40문항과 민법 및 민사특별법 40문항, 모두 80문항이며 시험 시간은 100분입니다. 과목별 100점 환산 40점 이상, 평균 60점 이상이면 합격이므로 한 과목도 놓치면 안 됩니다. 최근 회차부터 풀어 출제 경향을 확인한 뒤, 틀린 단원을 앞 회차에서 다시 찾아 푸는 순서가 효율적입니다.</p>
  <p>부동산학개론은 토지의 특성, 수요·공급과 탄력성, 투자수익률·현금흐름 계산, 감정평가 세 방식(거래사례비교법·원가법·수익환원법)이 반복 출제됩니다. 계산 문항은 조건을 표로 정리하고 단위를 통일하는 습관이 점수를 가릅니다.</p>
  <p>민법 및 민사특별법은 법률행위(의사표시·대리·무효와 취소), 물권(점유권·소유권·용익물권·담보물권), 계약총론과 매매·임대차, 그리고 주택임대차보호법·상가건물임대차보호법·집합건물법·부동산실명법에서 고르게 출제됩니다. 판례 지문은 결론보다 ‘어떤 요건이 문제되었는지’를 표시해 두면 같은 유형이 반복될 때 흔들리지 않습니다.</p>
  <h2>자주 묻는 질문</h2>
  <p><b>정답은 어떻게 확인했나요?</b> 한국산업인력공단 Q-Net 자료실의 시험문제지 PDF와 최종정답 PDF를 내려받아 회차별 문항을 전수 대조했습니다. 복수정답으로 처리된 문항도 그대로 반영했습니다.</p>
  <p><b>저작권 문제는 없나요?</b> 국가전문자격 시험문제지·최종정답은 공공누리 제1유형(출처표시)으로 공개되어 상업적 이용이 가능합니다. 출처를 표시하고, 해설은 이 사이트가 직접 작성했습니다.</p>
  <p><b>모바일에서도 되나요?</b> 네. 화면 폭에 맞춰 OMR과 문제 영역이 재배치되며, 오답노트는 같은 브라우저에 저장됩니다.</p>
</div></section>
</main>"""
    verify_head = "".join(
        f'<meta name="{k}" content="{v}">\n'
        for k, v in (("google-site-verification", VERIFY["google"]),
                     ("naver-site-verification", VERIFY["naver"])) if v)
    write("index.html", page(title, desc, body, rel="", active="", jsonld=jsonld, canonical="", exams=exams,
                             extra_head=verify_head, ogtype="website"))


def cbt_page(exams):
    opts = "".join(f'<option value="{e["id"]}">{esc(e["label"])} {esc(exam_stage(e))}</option>' for e in exams)
    title = brand_title("문제 풀이 — 공인중개사 기출문제 CBT")
    desc = f"{SITE} 문제 풀이 화면입니다. 공인중개사 기출문제를 실전 CBT 화면으로 풀어보세요. 타이머·OMR·자동 채점·문항별 해설과 오답노트를 제공합니다."
    body = f"""<div class="exam-bar">
  <div class="wrap">
    <a class="icon-btn" href="./index.html" aria-label="홈으로" style="text-decoration:none">←</a>
    <label class="exam-select-wrap"><span class="scHdn">회차 선택</span>
      <select id="examSelect" class="exam-select">{opts}</select></label>
    <div>
      <div class="exam-title" id="examTitle">{esc(exams[0]['title'])}</div>
      <div class="exam-sub" id="examSub">전체 과목 · {exams[0]['questionCount']}문항</div>
    </div>
    <div class="progress" aria-hidden="true"><i id="progressBar"></i></div>
    <div class="timer" id="timer" style="display:none">--:--</div>
    <button class="btn btn-primary btn-sm" id="submitBtn" style="display:none">답안 제출</button>
  </div>
</div>

<main class="wrap">
  <div class="cbt-shell">
    <section id="questionArea" aria-live="polite"></section>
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
      <a class="btn btn-primary btn-sm" id="restGamesBtn" href="https://prize7777777.github.io/Games/?from=cbt" target="_blank" rel="noopener">☕ 하루이음에서 머리 식히기 ↗</a>
    </div>
  </div>
</template>

<script src="./assets/js/data.js"></script>
<script src="./assets/js/app.js"></script>
</body>
</html>
"""
    # cbt.html 은 응시 화면이므로 광고를 넣지 않고, 검색 색인도 막는다.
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
    urls = [("", "1.0"), ("about.html", "0.5"), ("privacy.html", "0.3"), ("terms.html", "0.3"), ("contact.html", "0.4")]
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
    index_page(exams)
    cbt_page(exams)
    for e in exams:
        round_page(e, exams)
        for s in e["subjects"]:
            subject_page(e, s, exams)
    sitemap(exams)
    print("done. BASE_URL =", BASE_URL, "| exams:", [e["id"] for e in exams])


if __name__ == "__main__":
    main()
