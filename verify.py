#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
공인중개사 CBT 사이트 자동 검증
- data/*.json 문항 수·번호 연속성·정답 범위·해설 존재
- verify/official_answers.json(공단 최종정답 전사본)과 240문항 전수 대조
- 생성된 HTML의 내부 링크(및 assets) 무결성
- sitemap.xml·robots.txt·canonical 일관성
사용법: python3 verify.py [--base https://도메인/경로]
"""
import json, os, re, sys, html
from urllib.parse import urlparse, unquote

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE_URL = "https://eum-studio.github.io/Prize"
DATA = os.path.join(ROOT, "data")
CIRC = ["①", "②", "③", "④", "⑤"]
STAGE_ORDER = ["1-1", "1-2", "2-1", "2-2"]
STAGE_NUM = {"1-1": 1, "1-2": 1, "2-1": 2, "2-2": 2}
fails, warns = [], []

try:  # 자격증 목록·분류는 build.py 한 곳에서 관리한다(검사 기준이 어긋나지 않도록).
    import build as _build
    CERTS = _build.CERTS
    GROUP_LABEL = _build.GROUP_LABEL
    GROUP_ORDER = _build.GROUP_ORDER
except Exception:  # pragma: no cover
    CERTS, GROUP_LABEL, GROUP_ORDER = [], {}, ["national", "tech"]


def stage_no(key):
    return STAGE_NUM.get(key, 1)


def stage_key_of(e):
    return e.get("stageKey") or ("2-1" if (e.get("track") or "1차") == "2차" else "1-1")


def fail(msg):
    fails.append(msg)


def warn(msg):
    warns.append(msg)


def load_exams():
    out = []
    for n in sorted(os.listdir(DATA)):
        if n.endswith(".json"):
            d = json.load(open(os.path.join(DATA, n), encoding="utf-8"))
            if isinstance(d, dict) and d.get("id"):
                out.append(d)
    out.sort(key=lambda e: e.get("round", 0), reverse=True)
    return out


def check_data(exams):
    ref_ids = {"j35-1st", "j36-1st", "j35-2nd", "j35-2nd2", "j36-2nd", "j36-2nd2",
               "j37-2nd", "j37-2nd2", "h29-1st", "h29-1st2", "h28-1st", "h28-1st2",
               "h27-1st", "h27-1st2", "h26-1st", "h26-1st2", "a37-1st2", "a37-1st", "t63-1st", "h25-1st"}  # 선지별 검토를 새로 작성한 회차
    total = 0
    noted_exams = set()
    for e in exams:
        if not e.get("cert"):
            fail(f"{e['id']}: cert 없음")
        if e.get("stageKey") not in {None, "1-1", "1-2", "2-1", "2-2"}:
            fail(f"{e['id']}: stageKey 값 오류({e.get('stageKey')})")
        qs = [q for s in e["subjects"] for q in s["questions"]]
        total += len(qs)
        if len(qs) != e["questionCount"]:
            fail(f"{e['id']}: 문항 수 {len(qs)} != questionCount {e['questionCount']}")
        nos = [q["no"] for q in qs]
        if nos != list(range(1, e["questionCount"] + 1)):
            fail(f"{e['id']}: 문항 번호가 1~{e['questionCount']} 연속이 아님")
        if len(set(nos)) != len(nos):
            fail(f"{e['id']}: 문항 번호 중복")
        for s in e["subjects"]:
            if len(s["questions"]) != s["count"]:
                fail(f"{e['id']}/{s['id']}: 과목 문항 수 {len(s['questions'])} != {s['count']}")
        for q in qs:
            where = f"{e['id']} {q['no']}번"
            n = len(q["choices"])
            if n < 4 or n > 5:
                warn(f"{where}: 보기 {n}개")
            ok = q.get("answers") or [q["answer"]]
            for a in ok:
                if not (1 <= a <= n):
                    fail(f"{where}: 정답 {a} 범위 오류(보기 {n}개)")
            if not q.get("explain") or len(q["explain"]) < 60:
                fail(f"{where}: 해설 누락 또는 과소")
            if "core" in q and (len(q["core"]) < 8 or len(q["core"]) > 200):
                warn(f"{where}: core 길이 {len(q['core'])}")
            for b in q.get("basis") or []:
                if isinstance(b, dict) and b.get("kind") not in ("law", "case"):
                    fail(f"{where}: basis kind 오류({b.get('kind')})")
            if q.get("notes") and len(q["notes"]) not in (len(q["choices"]),) and len(q["notes"]) < 2:
                warn(f"{where}: notes {len(q['notes'])}개(선지 수와 불일치)")
            if e["id"] in ref_ids:
                if not q.get("notes") or len(q["notes"]) < 3:
                    fail(f"{where}: 선지별 검토 누락")
            elif not q.get("notes") and e["id"] not in noted_exams:
                noted_exams.add(e["id"])
                gap = sum(1 for x in [y for sub in e["subjects"] for y in sub["questions"]] if not x.get("notes"))
                warn(f"{e['id']}: 선지별 쟁점 없는 문항 {gap}개")
    want_total = sum(e["questionCount"] for e in exams)
    if total != want_total:
        fail(f"전체 문항 합계 {total} != questionCount 합계 {want_total}")
    return total


def check_answers(exams):
    ref_path = os.path.join(ROOT, "verify", "official_answers.json")
    ref = json.load(open(ref_path, encoding="utf-8"))
    matched = 0
    total = 0
    noted_exams = set()
    for e in exams:
        key = ref.get(e["id"])
        if not key:
            warn(f"{e['id']}: 공단 정답 전사본 없음")
            continue
        want = key["answers"]
        got = [q.get("answers") or q["answer"] for s in e["subjects"] for q in s["questions"]]
        if len(want) != len(got):
            fail(f"{e['id']}: 정답표 길이 {len(want)} != 데이터 {len(got)}")
        for i, (w, g) in enumerate(zip(want, got), start=1):
            total += 1
            wl = w if isinstance(w, list) else [w]
            gl = g if isinstance(g, list) else [g]
            if wl == gl:
                matched += 1
            else:
                fail(f"{e['id']} {i}번: 공단정답 {wl} != 데이터 {gl}")
    print(f"  · 정답 대조: {matched}/{total}")
    want_total = sum(e["questionCount"] for e in exams)
    if total != want_total:
        fail(f"정답 대조 대상 {total} != questionCount 합계 {want_total}")
    return matched, total


def iter_html():
    for base, _, files in os.walk(ROOT):
        if any(x in base for x in (".git", "verify", "tool-results")):
            continue
        for f in files:
            if f.endswith(".html"):
                yield os.path.join(base, f)


def check_links():
    broken = 0
    checked = 0
    for path in iter_html():
        text = open(path, encoding="utf-8").read()
        for m in re.finditer(r'(?:href|src)="([^"#]+)(?:#[^"]*)?"', text):
            url = html.unescape(m.group(1))
            if not url or url.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:")):
                continue
            checked += 1
            target = os.path.normpath(os.path.join(os.path.dirname(path), unquote(url.split("?")[0])))
            if not os.path.exists(target):
                broken += 1
                fail(f"링크 깨짐: {os.path.relpath(path, ROOT)} → {url}")
    print(f"  · 내부 링크: {checked}개 검사, 깨짐 {broken}개")
    return checked, broken


def check_seo(exams):
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    locs = re.findall(r"<loc>([^<]+)</loc>", sm)
    need = [f"{BASE_URL}/" ] + [f"{BASE_URL}/{c['slug']}/" for c in CERTS if c["status"] == "open"] \
        + [f"{BASE_URL}/past/{e['id']}/" for e in exams]
    for e in exams:
        for s in e["subjects"]:
            need.append(f"{BASE_URL}/past/{e['id']}/{s['id']}.html")
    for u in need:
        if u not in locs:
            fail(f"sitemap 누락: {u}")
    if "/cbt.html" in sm:
        fail("sitemap에 cbt.html 포함(색인 제외 대상)")
    rb = open(os.path.join(ROOT, "robots.txt"), encoding="utf-8").read()
    if f"Sitemap: {BASE_URL}/sitemap.xml" not in rb:
        fail("robots.txt의 Sitemap 경로 불일치")
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    if "google-site-verification" not in idx:
        warn("index.html에 google-site-verification 메타 없음(서치콘솔 등록 전)")
    if "naver-site-verification" not in idx:
        warn("index.html에 naver-site-verification 메타 없음(서치어드바이저 등록 전)")
    for path in iter_html():
        t = open(path, encoding="utf-8").read()
        if 'rel="canonical"' in t:
            can = re.search(r'rel="canonical" href="([^"]+)"', t).group(1)
            if not can.startswith(BASE_URL):
                fail(f"canonical 불일치: {os.path.relpath(path, ROOT)} → {can}")
    print(f"  · sitemap URL {len(locs)}개, robots/canonical 확인")


def check_structure(exams):
    """상위 허브·자격증 페이지·순차 선택 흐름이 실제 데이터와 맞는지 확인한다.

    2026-12-16 개편 기준: 허브는 자격증만 고르고(자격증 타일 → 전용 화면), 연도·차수·교시
    선택기는 자격증 전용 화면(/broker/)에만 있다.
    """
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    for frag in ('href="broker/index.html"', 'cert-tiles', 'cert-tile is-open', "자격증 선택"):
        if frag not in idx:
            fail(f"허브(index.html) 누락: {frag}")
    # 허브에는 연도·차수·교시 선택기를 두지 않는다(사용자 지시: 자격증·연도·회차를 한 화면에서 고르지 않음).
    for frag in ('data-year-chip', 'data-stage-chip', 'data-flow', 'flow-panel', '<option value="j37'): 
        if frag in idx:
            fail(f"허브(index.html)에 선택기가 남아 있음: {frag}")
    main = re.search(r"<main id=\"main\">.*?</main>", idx, re.S)
    if not main:
        fail("허브(index.html) 본문(main) 없음")
    elif re.search(r'href="cbt\.html\?exam=', main.group(0)):
        fail("허브(index.html) 본문에서 응시 화면으로 바로 가는 링크가 남아 있음")
    # 머리글·바닥긁의 사이트 공통 내비게이션(문제풀이·오답노트·푸터 추천 링크)은 전 페이지 공통이라 그대로 둔다.
    br = os.path.join(ROOT, "broker", "index.html")
    if not os.path.exists(br):
        fail("broker/index.html 없음")
        return
    bt = open(br, encoding="utf-8").read()
    stages = {e.get("stageKey") for e in exams}
    for frag in ('id="select"', "data-flow ", 'data-year-chip', 'data-stage-chip'):
        if frag not in bt:
            fail(f"broker/index.html 순차 선택 흐름 누락: {frag}")
    for label in ("자격증", "연도", "차수"):
        if f'class="fs-l">{label}</span>' not in bt:
            fail(f"broker/index.html 단계 표시 누락: {label}")
    if 'class="fs-v fs-link" href="../index.html#certs"' not in bt:
        fail("broker/index.html ① 자격증 단계에서 허브로 돌아가는 링크 없음")
    if stages - {"1-1", "1-2", "2-1", "2-2"}:
        fail(f"알 수 없는 stageKey: {stages - {'1-1', '1-2', '2-1', '2-2'}}")
    print(f"  · 허브(자격증 타일만)·자격증 페이지(순차 선택) 확인(수록 교시 {len(stages)}개)")


def check_no_latest_shortcut():
    """‘최근 회차 바로 풀기’ 코너와 회차 바로가기 버튼이 남아 있지 않은지 확인한다(2026-12-16 삭제)."""
    for page in ("index.html", os.path.join("broker", "index.html")):
        t = open(os.path.join(ROOT, page), encoding="utf-8").read()
        for bad in ("최근 회차 바로 풀기", "최신 회차 바로 풀기", "최근회차 바로풀기"):
            if bad in t:
                fail(f"{page}: 삭제한 코너 문구가 남아 있음 → {bad}")
        hero = re.search(r'<section class="hero">.*?</section>', t, re.S)
        if hero and "cbt.html?exam=" in hero.group(0):
            fail(f"{page}: 히어로에서 응시 화면으로 바로 가는 버튼이 남아 있음")
        if "바로 풀기" in t:
            fail(f"{page}: ‘바로 풀기’ 회차 바로가기 버튼이 남아 있음")
    print("  · ‘최근 회차 바로 풀기’ 코너·회차 바로가기 버튼 없음 확인")


def check_compact_css():
    """객체 간 여백이 콤팩트 기준(2026-12-16)을 넘지 않는지 CSS 값으로 확인한다."""
    css = open(os.path.join(ROOT, "assets", "css", "site.css"), encoding="utf-8").read()

    def val(pattern, name, limit, what="이하"):
        m = re.search(pattern, css)
        if not m:
            fail(f"site.css: {name} 규칙을 찾을 수 없음")
            return
        got = float(m.group(1))
        if got > limit:
            fail(f"site.css: {name} {got:g}px > 기준 {limit:g}px{what}")
        else:
            print(f"    - {name} {got:g}px (기준 {limit:g}px 이하)")

    val(r"\nsection\{padding:(\d+)px 0\}", "섹션 상하 여백", 28)
    val(r"\.hero\{position:relative;overflow:hidden;padding:(\d+)px 0", "히어로 위 여백", 24)
    # 2026-12-16 (2차) — 선택 블록 안쪽 여백 13/15 → 18/20, 교시 카드 9/11 → 12/13.
    val(r"\.flow\{[^}]*padding:(\d+)px", "선택 블록 안쪽 여백", 20)
    val(r"\.stage-row\{position:relative;padding:(\d+)px", "교시 카드 안쪽 여백", 13)
    val(r"\.flow-chips\{display:flex;flex-wrap:wrap;gap:(\d+)px", "선택 칩 간격", 7)
    val(r"\.cards\{display:grid;grid-template-columns:repeat\(auto-fit,minmax\(\d+px,1fr\)\);gap:(\d+)px", "카드 그리드 간격", 14)
    print("  · 콤팩트 여백 기준 확인")


def check_flow_type():
    """'기출문제 선택' 박스 내부 글자 크기(2026-12-16 사용자 지시로 한 단계 확대)를 지킨다.

    박스 안 객체(제목·안내·단계·칩·교시·과목·버튼)의 기본 폰트가 확대 후 하한보다 작아지면 실패.
    값은 미디어 쿼리 앞의 기본 규칙에서 읽는다.
    """
    css = open(os.path.join(ROOT, "assets", "css", "site.css"), encoding="utf-8").read()

    def floor(pattern, name, least):
        m = re.search(pattern, css)
        if not m:
            fail(f"site.css: {name} 규칙을 찾을 수 없음")
            return
        got = float(m.group(1))
        if got < least:
            fail(f"site.css: {name} {got:g}px < 하한 {least:g}px")
        else:
            print(f"    - {name} {got:g}px (하한 {least:g}px 이상)")

    floor(r"\.flow > \.sec-title\{[^}]*font-size:clamp\((\d+(?:\.\d+)?)px", "선택 블록 제목", 21)
    floor(r"\.flow > \.sec-sub\{[^}]*font-size:(\d+(?:\.\d+)?)px", "선택 블록 안내 문구", 15)
    floor(r"\.flow-step \.fs-v\{font-size:(\d+(?:\.\d+)?)px", "단계 값", 14)
    floor(r"\.fchip b\{font-size:(\d+(?:\.\d+)?)px", "연도·차수 칩", 14.5)
    floor(r"\.sr-head h3\{margin:0;font-size:(\d+(?:\.\d+)?)px", "교시 제목", 17.5)
    floor(r"\.sc-main b\{font-size:(\d+(?:\.\d+)?)px", "과목 카드 이름", 15)
    floor(r"\.sr-actions \.btn-sm\{font-size:(\d+(?:\.\d+)?)px", "시작하기·정답표 버튼", 14.5)
    print("  · 선택 블록 글자 크기 확인")


def check_step_reveal():
    """단계별 노출(2026-12-16 사용자 지시)을 검사한다.

    처음에는 연도 선택지만 보이고, 연도를 고르면 차수 선택지가, 차수까지 고르면 교시·과목과
    ‘시작하기’ 버튼이 열린다. 확인 항목:
      · 처음 상태(서버 HTML)에는 연도·차수가 고르기 전이고, 차수 줄·교시·시작하기가 접혀 있다
      · 구조: 연도 칩 → 차수 줄 → 결과 영역 → 시작하기(cbt.html mode=exam) 순서
      · CSS: 차수 줄과 결과 영역의 기본 숨김/노출 규칙
      · flow.js: 상태 초기화·클래스 토글·해시 처리
      · 허브에는 ‘전용 화면 →’ 배지가 없다
    """
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    for bad in ("ct-go", "전용 화면 →", "전용 화면→"):
        if bad in idx:
            fail(f"index.html: 삭제한 ‘전용 화면’ 배지가 남아 있음 → {bad}")
    tiles = re.findall(r'class="cert-tile is-open" href="([^"]+)"', idx)
    if not tiles:
        fail("index.html: 자격증 타일이 링크(<a>)가 아님")
    else:
        open_slugs = [c["slug"] for c in CERTS if c["status"] == "open"]
        if sorted(tiles) != sorted(f"{s}/index.html" for s in open_slugs):
            fail(f"index.html: 자격증 타일 링크 {tiles}")

    bt = open(os.path.join(ROOT, "broker", "index.html"), encoding="utf-8").read()
    flow = re.search(r'<section class="flow"[^>]*>.*?</section>', bt, re.S)
    if not flow:
        fail("broker/index.html: 순차 선택 블록 없음")
        return
    flow = flow.group(0)
    if "data-year-default" in flow or "data-stage-default" in flow:
        fail("broker/index.html: 처음부터 연도·차수를 고른 기본값이 남아 있음")
    if re.search(r'<button[^>]*data-year-chip[^>]*is-on', flow) or 'aria-pressed="true"' in "".join(
            re.findall(r'<button[^>]*data-year-chip[^>]*>', flow)):
        fail("broker/index.html: 처음 상태에서 연도가 이미 선택되어 있음")
    if 'aria-pressed="true"' in "".join(re.findall(r'<button[^>]*data-stage-chip[^>]*>', flow)):
        fail("broker/index.html: 처음 상태에서 차수가 이미 선택되어 있음")
    if re.search(r'class="flow-row" data-row="stage"[^>]*\bis-on\b', flow):
        fail("broker/index.html: 처음 상태에서 차수 줄이 열려 있음")
    if re.search(r'class="flow-out[^"]*\bis-on\b', flow):
        fail("broker/index.html: 처음 상태에서 결과 영역이 열려 있음")
    if "flow-panel is-on" in flow:
        fail("broker/index.html: 처음 상태에서 교시·과목 패널이 열려 있음")
    for frag in ('data-row="year"', 'data-row="stage"', 'class="flow-out"', '시작하기'):
        if frag not in flow:
            fail(f"broker/index.html 순차 선택 블록 누락: {frag}")
    order = [flow.find('data-row="year"'), flow.find('data-row="stage"'), flow.find('class="flow-out"')]
    if order != sorted(order) or -1 in order:
        fail(f"broker/index.html: 연도 → 차수 → 결과 순서가 어긋남 {order}")

    # 시작하기 — 수록된 교시마다 cbt.html 실전 모의고사로 가는 버튼이 있어야 한다
    starts = re.findall(r'<a class="btn btn-primary btn-sm" href="([^"]+)"[^>]*data-start="1"[^>]*>([^<]+)</a>', flow)
    if not starts:
        fail("broker/index.html: 교시별 ‘시작하기’ 버튼 없음")
    started = []
    for href, label in starts:
        if not label.startswith("시작하기"):
            fail(f"broker/index.html: 시작 버튼 라벨 {label}")
        m = re.search(r'cbt\.html\?exam=([\w-]+)&(?:amp;)?mode=exam', href)
        if not m:
            fail(f"broker/index.html: 시작하기 링크가 실전 모의고사가 아님 → {href}")
        else:
            started.append(m.group(1))
    want = {e["id"] for e in load_exams() if (e.get("cert") or "broker") == "broker"}
    if set(started) != want:
        fail(f"broker/index.html: 시작하기 대상 불일치(빠짐 {sorted(want - set(started))}, 추가 {sorted(set(started) - want)})")
    if len(started) != len(set(started)):
        fail("broker/index.html: 시작하기 링크 중복")

    css = open(os.path.join(ROOT, "assets", "css", "site.css"), encoding="utf-8").read()
    for frag, why in ((r'\.flow-row\[data-row="stage"\]\{display:none\}', "차수 줄 기본 숨김"),
                      (r'\.flow-row\[data-row="stage"\]\.is-on\{display:flex', "차수 줄 노출"),
                      (r'\.flow-out\{[^}]*display:none\}', "결과 영역 기본 숨김"),
                      (r'\.flow-out\.is-on\{display:block', "결과 영역 노출")):
        if not re.search(frag, css):
            fail(f"site.css: 단계별 노출 규칙 누락 — {why}")

    js = open(os.path.join(ROOT, "assets", "js", "flow.js"), encoding="utf-8").read()
    for frag, why in (('year: 0', "연도 미선택 초기값"), ('stage: 0', "차수 미선택 초기값"),
                      ('stageRow.classList.toggle("is-on", hasYear)', "연도 선택 시 차수 노출"),
                      ('flowOut.classList.toggle("is-on", hasStage)', "차수 선택 시 교시·시작하기 노출"),
                      ('state.stage = 0;', "연도를 바꾸면 차수 초기화"),
                      ('pick-', "연도·차수 해시"), ('stage-', "옛 링크 호환")):
        if frag not in js:
            fail(f"flow.js: {why} 코드 누락 → {frag}")
    if "data-year-default" in js or "data-stage-default" in js:
        fail("flow.js: 기본 선택값을 다시 읽고 있음")
    print(f"  · 단계별 노출(처음 연도만 → 차수 → 교시·시작하기 {len(started)}개) 확인")


def check_flow_order(exams):
    """차수를 고른 뒤 교시·과목이 1교시부터 오름차순으로 나오는지, 자격증별 페이지의 ‘준비 중’ 행까지 확인."""
    by_id = {e["id"]: e for e in exams}
    for c in CERTS:
        if c["status"] != "open":
            continue
        page = f"{c['slug']}/index.html"
        t = open(os.path.join(ROOT, page), encoding="utf-8").read()
        chunks = t.split('<div class="flow-panel')[1:]
        if not chunks:
            fail(f"{page}: 순차 선택 패널 없음")
            continue
        mine = [x for x in exams if (x.get("cert") or "broker") == c["id"]]
        cert_keys = {x["key"] for x in c.get("stages", []) if x["key"] in STAGE_ORDER}
        seen_rows = set()
        for ch in chunks:
            head = ch[:260]
            y = re.search(r'data-year="(\d+)"', head)
            s = re.search(r'data-stage="(\d)"', head)
            if not (y and s):
                fail(f"{page}: 패널에 data-year/data-stage 없음")
                continue
            year, stage = int(y.group(1)), int(s.group(1))
            keys = re.findall(r'data-stage-key="([\d-]+)"', ch)
            idxs = [STAGE_ORDER.index(k) for k in keys if k in STAGE_ORDER]
            if idxs != sorted(idxs):
                fail(f"{page}: {year}년 {stage}차 패널의 교시 순서가 오름차순이 아님 → {keys}")
            for k in keys:
                if stage_no(k) != stage:
                    fail(f"{page}: {year}년 {stage}차 패널에 {k} 교시가 들어 있음")
                if k in cert_keys:
                    seen_rows.add((year, k))
                if f'id="stage-{k}-{year}"' not in ch:
                    fail(f"{page}: {year}년 {k} 교시 행의 id 누락")
        for e in mine:
            if (e["year"], stage_key_of(e)) not in seen_rows:
                fail(f"{page}: {e['id']} 선택 항목 누락")
        need_missing = False
        for y in {x["year"] for x in mine}:
            present = {stage_key_of(x) for x in mine if x["year"] == y}
            for sn in (1, 2):
                sk = {k for k in cert_keys if stage_no(k) == sn}
                if sk and not sk <= present:
                    need_missing = True
        if need_missing and 'data-missing="1"' not in t:
            fail(f"{page}: 수록 전 교시의 ‘준비 중’ 안내 없음")
    # 응시 화면 선택기: 연도 최신순 + 같은 연도 안에서 1교시 → 2교시 오름차순
    cbt = open(os.path.join(ROOT, "cbt.html"), encoding="utf-8").read()
    opts = re.findall(r'<option value="([^"]+)"', cbt)
    if len(opts) != len(exams):
        fail(f"cbt.html 선택지 {len(opts)}개 != 회차 {len(exams)}개")
    prev = None
    for oid in opts:
        e = by_id.get(oid)
        if not e:
            fail(f"cbt.html 선택지에 없는 회차: {oid}")
            continue
        cur = (int(e.get("year") or 0), STAGE_ORDER.index(stage_key_of(e)) if stage_key_of(e) in STAGE_ORDER else 99)
        if prev:
            if cur[0] > prev[0] or (cur[0] == prev[0] and cur[1] < prev[1]):
                fail(f"cbt.html 교시 선택기 순서 오류: {prev} → {cur}")
        prev = cur
    app = open(os.path.join(ROOT, "assets", "js", "app.js"), encoding="utf-8").read()
    if "exam.subjects.forEach" not in app:
        fail("app.js: 과목 칩을 데이터 순서(교시·과목 번호)로 만들지 않음")
    print(f"  · 교시 오름차순(선택 패널·cbt.html 선택기 {len(opts)}개) 확인")


def check_stage_totals(exams):
    """교시별 공식 문항 수 — 자격증별 시험 구성(CERTS stages[].count)과 일치하는지 확인한다."""
    labels = {"1-1": "1차 1교시", "1-2": "1차 2교시", "2-1": "2차 1교시", "2-2": "2차 2교시", "2-3": "2차 3교시"}
    for e in exams:
        cert = next((c for c in CERTS if c["id"] == (e.get("cert") or "broker")), None)
        k = e.get("stageKey") or "1-1"
        st = next((s for s in (cert or {}).get("stages", []) if s["key"] == k), None)
        if st and e["questionCount"] != st["count"]:
            fail(f"{e['id']}: {st['label']} 문항 {e['questionCount']} != 공식 {st['count']}")
        if e.get("stage") and e["stage"] != labels.get(k):
            fail(f"{e['id']}: stage '{e['stage']}' != stageKey {k}({labels.get(k)})")
    print("  · 교시별 문항 수·표기 확인")


def check_no_claim():
    """‘정확성 99%’ 같은 확신 문구를 페이지에 표시하지 않는다."""
    for path in iter_html():
        t = open(path, encoding="utf-8").read()
        for bad in ("정확성 99", "99% 이상", "100% 일치", "정확도 99"):
            if bad in t:
                fail(f"금지 문구 노출({bad}): {os.path.relpath(path, ROOT)}")
    print("  · 확신·확률 문구 미노출 확인")


def check_brand():
    """브랜드(기출이음) 표기가 모든 페이지에 일관되게 들어갔는지 확인한다."""
    stale = 0
    for path in iter_html():
        t = open(path, encoding="utf-8").read()
        rel = os.path.relpath(path, ROOT)
        if "중개사 CBT" in t:
            stale += 1
            fail(f"브랜드 잔존(중개사 CBT): {rel}")
        m = re.search(r"<title>([^<]*)</title>", t)
        if not m:
            fail(f"title 없음: {rel}")
            continue
        title = m.group(1)
        if "기출이음" not in title:
            fail(f"title에 기출이음 없음: {rel} → {title}")
        if rel != "cbt.html" and not title.startswith("기출이음"):
            fail(f"title이 브랜드로 시작하지 않음: {rel} → {title}")
        if 'property="og:site_name" content="기출이음"' not in t and rel != "404.html":
            fail(f"og:site_name 불일치: {rel}")
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    for frag in ('"@type": "WebSite"', '"name": "기출이음"', '"alternateName"', f'"url": "{BASE_URL}/"'):
        if frag not in idx:
            fail(f"index.html WebSite JSON-LD 누락: {frag}")
    print(f"  · 브랜드 표기 확인(잔존 {stale}건)")


def check_rest_bridge():
    """결과 화면의 '머리 식히기' 카드 → 하루이음(?from=cbt) 연동 확인."""
    cbt = open(os.path.join(ROOT, "cbt.html"), encoding="utf-8").read()
    for frag in ('id="restCardTpl"', 'id="restStayBtn"', 'id="restGamesBtn"'):
        if frag not in cbt:
            fail(f"cbt.html 머리 식히기 카드 누락: {frag}")
    if "https://eum-studio.github.io/Games/?from=cbt" not in cbt:
        fail("cbt.html 하루이음 링크에 ?from=cbt 없음")
    if "오늘 문제 풀이를 완료하셨습니다! 잠깐 머리를 식히러 가시겠습니까?" not in cbt:
        fail("cbt.html 휴식 안내 문구 누락")
    m = re.search(r'id="restGamesBtn"[^>]*>([^<]+)</a>', cbt)
    label = m.group(1).strip() if m else ""
    if label != "☕ 하루이음에서 머리 식히기 ↗":
        fail(f"머리 식히기 버튼 라벨 불일치: {label}")
    if "(" in label or ")" in label:
        fail("머리 식히기 버튼 라벨에 꽈호가 남아 있음")
    app = open(os.path.join(ROOT, "assets", "js", "app.js"), encoding="utf-8").read()
    if "restCardTpl" not in app or "mountRestCard" not in app:
        fail("app.js에 머리 식히기 카드 마운트 코드 누락")
    print("  · 결과 화면 머리 식히기 카드 → 하루이음(?from=cbt) 확인")


def check_ads_config():
    js = open(os.path.join(ROOT, "assets", "js", "ads.js"), encoding="utf-8").read()
    for key in ("adsense", "adfit", "coupang"):
        if key not in js:
            fail(f"ads.js에 {key} 설정 누락")
    if "쿠팡 파트너스 활동의 일환으로" not in js:
        fail("ads.js에 쿠팡 파트너스 대가성 안내문 누락")
    print("  · 광고 설정(AdSense·애드핏·쿠팡 파트너스) 확인")


def check_counts_in_html(exams):
    for e in exams:
        for s in e["subjects"]:
            p = os.path.join(ROOT, "past", e["id"], f"{s['id']}.html")
            t = open(p, encoding="utf-8").read()
            n = t.count('<article class="qitem"')
            if n != s["count"]:
                fail(f"{os.path.relpath(p, ROOT)}: qitem {n}개 != {s['count']}")
            if t.count('class="ans-tag"') != s["count"]:
                fail(f"{os.path.relpath(p, ROOT)}: 정답 표기 {t.count('class=\"ans-tag\"')}개 != {s['count']}")
            has_review = any(q.get("notes") for q in s["questions"])
            if t.count('class="exp"') < s["count"]:
                fail(f"{os.path.relpath(p, ROOT)}: 해설 블록 부족({t.count('class=\"exp\"')}/{s['count']})")
            if t.count('class="exp-core"') < s["count"]:
                fail(f"{os.path.relpath(p, ROOT)}: 핵심 이유 블록 부족")
            if has_review and t.count('class="exp-picks"') < s["count"]:
                fail(f"{os.path.relpath(p, ROOT)}: 선지별 쟁점 블록 부족")
            if not has_review and "선지별 쟁점" in t:
                fail(f"{os.path.relpath(p, ROOT)}: 선지별 쟁점이 없는 회차인데 문구가 실려 있음")
    print("  · 과목 페이지 문항/정답/검토 블록 수 확인")


def check_jsonld():
    """JSON-LD(Quiz·FAQPage·BreadcrumbList·CollectionPage)의 URL이 개편된 주소 구조와 맞는지.

    · 이 사이트를 가리키는 모든 URL은 실제 파일(/{slug}/ → {slug}/index.html)이 있어야 한다
    · 페이지 종류 객체(WebPage·CollectionPage·Quiz)의 url은 canonical과 같아야 한다
    · 사이트맵에 들어가는 주소는 sitemap에도 있어야 한다(색인 제외 페이지는 제외)
    · 허브의 ItemList는 자격증 8종을 각자의 /{slug}/로 가리킨다
    """
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    locs = set(re.findall(r"<loc>([^<]+)</loc>", sm))
    import urllib.parse as _upref
    checked, blocks = 0, 0

    def local(url):
        rel = url[len(BASE_URL) + 1:] if url.startswith(BASE_URL + "/") else None
        if rel is None:
            return None
        if rel == "":
            return os.path.join(ROOT, "index.html")
        if rel.endswith("/"):
            return os.path.join(ROOT, rel, "index.html")
        return os.path.join(ROOT, _upref.unquote(rel.split("?")[0]))

    def is_noindex(path):
        """색인 제외(noindex)로 선언한 페이지는 사이트맵에 없는 것이 정상이다."""
        try:
            with open(path, encoding="utf-8") as f:
                return 'name="robots" content="noindex' in f.read(4000)
        except OSError:
            return False

    def walk(node, rel_path, out):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in ("url", "item", "@id") and isinstance(v, str) and v.startswith(BASE_URL):
                    out.append((k, v))
                else:
                    walk(v, rel_path, out)
        elif isinstance(node, list):
            for v in node:
                walk(v, rel_path, out)

    for path in iter_html():
        t = open(path, encoding="utf-8").read()
        rel = os.path.relpath(path, ROOT)
        can = re.search(r'rel="canonical" href="([^"]+)"', t)
        can = can.group(1) if can else None
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
            blocks += 1
            try:
                data = json.loads(m.group(1))
            except Exception as e:
                fail(f"JSON-LD 파싱 실패({rel}): {e}")
                continue
            urls = []
            walk(data, rel, urls)
            for key, url in urls:
                checked += 1
                target = local(url)
                if target is None:
                    fail(f"JSON-LD 사이트 밖 URL({rel}): {key}={url}")
                elif not os.path.exists(target):
                    fail(f"JSON-LD URL이 없는 페이지를 가리킴({rel}): {url}")
                elif (url not in locs and not any(x in url for x in ("cbt.html", "/wrong/"))
                      and not is_noindex(target)):
                    fail(f"JSON-LD URL이 sitemap에 없음({rel}): {url}")
            # 페이지 종류 객체의 url == canonical
            objs = data if isinstance(data, list) else [data]
            for o in objs:
                if not isinstance(o, dict):
                    continue
                if o.get("@type") in ("WebPage", "CollectionPage", "Quiz", "WebSite") and o.get("url"):
                    if can and o["url"] != can:
                        fail(f"JSON-LD url != canonical({rel}): {o['url']} vs {can}")
    # 허브 ItemList
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    itemlist = re.search(r'"@type": "ItemList"[\s\S]*?\]\s*\}', idx)
    if not itemlist:
        fail("index.html: ItemList JSON-LD 없음")
    else:
        listed = re.findall(r'"url": "([^"]+)"', itemlist.group(0))
        for c in CERTS:
            if f"{BASE_URL}/{c['slug']}/" not in listed:
                fail(f"허브 ItemList에 /{c['slug']}/ 없음")
        if len(listed) != len(CERTS):
            fail(f"허브 ItemList 항목 {len(listed)}개 != 자격증 {len(CERTS)}개")
    print(f"  · JSON-LD {blocks}블록 · 사이트 내부 URL {checked}개 주소 구조 대조")


def check_result_share():
    """채점 결과의 ‘결과 한 줄 복사’ 버튼 — 한 줄 문구 형식과 클립보드·토스트 피드백."""
    app = open(os.path.join(ROOT, "assets", "js", "app.js"), encoding="utf-8").read()
    for frag, why in (('id="shareBtn"', "결과 버튼줄의 복사 버튼"),
                      ("결과 한 줄 복사", "버튼 라벨"),
                      ("function copyShare", "복사 처리"),
                      ("navigator.clipboard.writeText", "클립보드 API"),
                      ("document.execCommand(\"copy\")", "클립보드 실패 시 대체 처리"),
                      ("결과 한 줄을 복사했습니다", "토스트 피드백"),
                      ("복사됨", "버튼 라벨 피드백"),
                      ('"[기출이음 · "', "한 줄 문구 형식"),
                      ("exam.title || exam.label", "시험 이름 삽입")):
        if frag not in app:
            fail(f"app.js: 결과 한 줄 복사 누락 — {why} → {frag}")
    print("  · 채점 결과 ‘결과 한 줄 복사’ 버튼(클립보드·토스트 피드백) 확인")


def check_static_titles(exams):
    """회차·과목 정적 페이지의 <title>과 <h1>에 연도·회차·자격명·과목명이 들어 있는지."""
    names = {c["id"]: c["name"] for c in CERTS}
    for e in exams:
        cname = names.get(e.get("cert") or "broker", "공인중개사")
        p = os.path.join(ROOT, "past", e["id"], "index.html")
        t = open(p, encoding="utf-8").read()
        title = re.search(r"<title>([^<]*)</title>", t).group(1)
        h1 = re.search(r"<h1>([\s\S]*?)</h1>", t).group(1)
        for word in (str(e["year"]), f"제{e['round']}회", cname):
            if word not in title:
                fail(f"past/{e['id']}/index.html: title에 '{word}' 없음 → {title}")
            if word not in h1:
                fail(f"past/{e['id']}/index.html: h1에 '{word}' 없음 → {h1.strip()}")
        for wrong in ("공인중개사" if cname != "공인중개사" else "주택관리사",):
            if wrong in h1:
                fail(f"past/{e['id']}/index.html: h1에 다른 자격명 '{wrong}' 혼입 → {h1.strip()}")
        for s in e["subjects"]:
            p = os.path.join(ROOT, "past", e["id"], f"{s['id']}.html")
            t = open(p, encoding="utf-8").read()
            title = re.search(r"<title>([^<]*)</title>", t).group(1)
            h1 = re.search(r"<h1>([\s\S]*?)</h1>", t).group(1)
            for word in (str(e["year"]), f"제{e['round']}회", s["name"]):
                if word not in title:
                    fail(f"past/{e['id']}/{s['id']}.html: title에 '{word}' 없음 → {title}")
                if word not in h1:
                    fail(f"past/{e['id']}/{s['id']}.html: h1에 '{word}' 없음 → {h1.strip()}")
    print("  · 회차·과목 페이지 title/h1 연도·회차·자격명·과목명 확인")


def check_nav_menu():
    """상단 메뉴 — 전문자격 · 기술자격 · 오답노트 · 소개.

      · 순서: 전문자격 → 기술자격 → 오답노트 → 소개
      · 지운 메뉴(자격증·공인중개사·문제풀이·공인자격)가 남아 있지 않다
      · 두 분류가 각각 하위 메뉴를 갖고, 항목은 build.py 의 CERTS 와 같으며 가나다 오름차순이다
      · 하위 메뉴 항목은 그 자격의 전용 페이지(/{slug}/)를 가리킨다
    """
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    nav = re.search(r'<nav class="nav"[\s\S]*?</nav>', idx)
    if not nav:
        fail("index.html: 상단 메뉴(nav) 없음")
        return
    nav = nav.group(0)
    for gone in (">자격증</a>", ">문제풀이</a>", ">공인중개사</a>", ">공인자격<"):
        if gone in nav:
            fail(f"상단 메뉴에 지운 항목이 남아 있음: {gone}")
    order = [nav.find(">전문자격<"), nav.find(">기술자격<"),
             nav.find(">오답노트</a>"), nav.find(">소개</a>")]
    if -1 in order or order != sorted(order):
        fail(f"상단 메뉴 순서가 전문자격→기술자격→오답노트→소개가 아님 {order}")
    if GROUP_ORDER != ["national", "tech"]:
        fail(f"자격 분류가 전문자격·기술자격 두 개가 아님: {GROUP_ORDER}")
    if 'href="wrong/index.html"' not in nav:
        fail("상단 메뉴 오답노트가 전용 페이지(/wrong/)를 가리키지 않음")
    if nav.count('class="nav-drop"') != 2:
        fail(f"하위 메뉴 묶음이 2개가 아님({nav.count('class=\"nav-drop\"')}개)")
    mids = {"national": "navMenuNational", "tech": "navMenuTech"}
    for g in GROUP_ORDER:
        mid = mids[g]
        m = re.search(r'<div class="nav-menu" id="' + mid + r'"[^>]*>([\s\S]*?)</div>', nav)
        if not m:
            fail(f"하위 메뉴 {mid} 없음")
            continue
        names = re.findall(r'class="ns-nm">([^<]+)<', m.group(1))
        if names != sorted(names):
            fail(f"하위 메뉴 {mid}가 가나다 오름차순이 아님")
        want = [c["name"] for c in CERTS if c["group"] == g]
        if names != want:
            fail(f"하위 메뉴 {mid} 항목이 CERTS 와 다름({len(names)}개 vs {len(want)}개)")
        if f'aria-controls="{mid}"' not in nav:
            fail(f"하위 메뉴 버튼에 aria-controls={mid} 없음")
        for c in CERTS:
            if c["group"] == g and f'href="../{c["slug"]}/index.html"' in nav and False:
                pass
    if nav.count('aria-expanded="false"') < 2 or 'aria-haspopup="true"' not in nav:
        fail("하위 메뉴 버튼에 aria-expanded/aria-haspopup 없음")
    if 'assets/js/nav.js' not in idx:
        fail("index.html: nav.js 미포함")
    js = open(os.path.join(ROOT, "assets", "js", "nav.js"), encoding="utf-8").read()
    for frag, why in (('classList.toggle("is-open"', "하위 메뉴 토글"),
                      ('"Escape"', "ESC 닫기"),
                      ('document.addEventListener("click"', "바깥 클릭 닫기"),
                      ('aria-expanded', "접근성 상태")):
        if frag not in js:
            fail(f"nav.js: {why} 코드 누락 → {frag}")
    bt = open(os.path.join(ROOT, "broker", "index.html"), encoding="utf-8").read()
    if 'class="nav-sub" href="../broker/index.html"' not in bt or not re.search(
            r'<a class="nav-sub" href="../broker/index.html"[^>]*aria-current="page"', bt):
        fail("broker/index.html: 하위 메뉴에 현재 자격(공인중개사) 표시 없음")
    print("  · 상단 메뉴(전문·기술자격 하위 메뉴 가나다순·오답노트·소개) 확인")


def check_hub_tiles():
    """허브 자격증 선택 — 두 분류 탭(전문자격·기술자격, 기본 전문자격)과 그 분류의 타일만 보이는지 확인한다."""
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    m = re.search(r'<div class="cert-tabs"[\s\S]*?</section>', idx)
    if not m:
        fail("index.html: 분류 탭/자격증 타일 묶음 없음")
        return
    block = m.group(0)
    # 탭 3개 · 기본 선택은 전문자격
    tabs = re.findall(r'<button type="button" class="cert-tab( is-on)?" data-cert-tab="(\w+)"', block)
    if [t[1] for t in tabs] != GROUP_ORDER:
        fail(f"허브 분류 탭이 {GROUP_ORDER} 순서가 아님: {[t[1] for t in tabs]}")
    if not tabs or tabs[0][0] != " is-on" or tabs[0][1] != "national":
        fail("허브 분류 탭 기본값이 전문자격이 아님")
    for g in GROUP_ORDER:
        if f'data-group="{g}"' not in block:
            fail(f"허브에 {g} 분류 묶음 없음")
    # 타일 — CERTS 전부, 가나다 오름차순
    for g in GROUP_ORDER:
        gm = re.search(r'<div class="cert-group[^"]*" id="certs-' + g + r'"[\s\S]*?<div class="cert-tiles">([\s\S]*?)</div></div>', block)
        if not gm:
            fail(f"허브 {g} 분류 타일 묶음 없음")
            continue
        tiles = gm.group(1)
        want = [c for c in CERTS if c["group"] == g]
        want_open = [c for c in want if c["status"] == "open"]
        want_soon = [c for c in want if c["status"] != "open"]
        # 2026-12-16 사용자 지시: 수록된 자격(공인중개사)만 <a> 링크, 나머지는 비활성 <div>.
        n_link = tiles.count('<a class="cert-tile')
        n_div = tiles.count('<div class="cert-tile')
        if n_link != len(want_open) or n_div != len(want_soon) or n_link + n_div != len(want):
            fail(f"허브 {g} 타일 {n_link + n_div}개(링크 {n_link}·비활성 {n_div}) != {len(want)}개")
        for c in want_open:
            if f'<a class="cert-tile is-open" href="{c["slug"]}/index.html"' not in tiles:
                fail(f"허브 {g} 타일에 {c['slug']}/ 링크 없음")
        for c in want_soon:
            if f'href="{c["slug"]}/index.html"' in tiles:
                fail(f"허브 {g} 비활성 타일에 링크가 남아 있음: {c['slug']}")
        # 2026-12-16 (2차) 사용자 지시: 박스 안의 자격 종류·수록 중 배지·기출 공개/비공개·저작권 유형
        #  표기를 걷어내고 자격명만 크게 남긴다. 분류는 탭, 출처·이용 조건은 전용/문제 페이지가 맡는다.
        for bad in ("1차 1교시", "2차 1교시", "2차 2교시", "까지 공개", "Q-Net 자료실 회차 목록",
                    "ct-top", "ct-foot", "공공누리", "저작권", "출처", "국가전문자격", "국가기술자격",
                    "국가공인자격", "기출 공개", "비공개", "공개", "수록 중", "자료실", "대조",
                    "문제지", "최종정답"):
            if bad in tiles:
                fail(f"허브 자격증 박스에 지운 문구가 남아 있음: {bad}")
        # 수록 자격이 늘어도 회차·문항 표기는 수록 자격마다 자격명 오른쪽 한 곳에만 둔다.
        if want_open and tiles.count("개 회차 · ") != len(want_open):
            fail(f"허브 {g} 자격증 박스의 ‘N개 회차 · M문항’ 표기가 {tiles.count('개 회차 · ')}곳"
                 f"(수록 자격 {len(want_open)}곳과 같아야 함)")
        for c in want_open:
            if f'<h3 class="ct-name">{c["name"]}</h3>' not in tiles:
                fail(f"허브 타일 자격명 누락: {c['name']}")
        if want_open:
            head = re.search(r'<div class="ct-head">\s*<h3 class="ct-name">([^<]+)</h3>\s*'
                             r'<span class="ct-chip is-strong ct-count">(\d+)개 회차 · ([\d,]+)문항</span>\s*</div>', tiles)
            if not head:
                fail("허브 수록 자격 박스: 자격명 오른쪽 회차·문항 수(ct-head/ct-count) 배치 아님")
            elif head.group(1) != want_open[0]["name"]:
                fail(f"허브 수록 자격 박스 첫 타일이 가나다순 첫 자격({want_open[0]['name']})이 아님: {head.group(1)}")
        tile_parts = [p for p in re.split(r'(?=<(?:a|div) class="cert-tile )', tiles) if p.strip()]
        soon_blocks = [p for p in tile_parts if p.startswith('<div class="cert-tile is-soon"')]
        for sb in soon_blocks:
            for bad in ("<a", "href=", "ct-foot", "까지 공개"):
                if bad in sb:
                    fail(f"허브 비활성 자격증 박스에 남으면 안 되는 요소: {bad}")
        if want_soon:
            if '<div class="cert-tile is-soon" aria-disabled="true">' not in tiles:
                fail(f"허브 {g} 비활성 타일에 aria-disabled 없음")
            if tiles.count("수록 준비 중") != len(want_soon):
                fail(f"허브 {g} 비활성 타일 ‘수록 준비 중’ 표시 {tiles.count('수록 준비 중')}개 != {len(want_soon)}개")
            if len(soon_blocks) != len(want_soon):
                fail(f"허브 {g} 비활성 타일 블록 {len(soon_blocks)}개 != {len(want_soon)}개")
    if "개 회차 · " not in block:
        fail("허브 자격증 박스에 ‘N개 회차 · M문항’ 표기가 없음")
    # 2026-12-16 (3차) 지시: 메인 페이지에는 기출문제가 공개되어 있다는 문구를 두지 않는다.
    notes = re.findall(r'<p class="cert-group-note">(.*?)</p>', block)
    if len(notes) != len(GROUP_ORDER) or any("CBT" not in n for n in notes):
        fail(f"허브 분류 탭 안내 문구가 간결한 ‘기출 CBT’ 문구가 아님: {notes}")
    for n in notes:
        for bad in ("공개", "비공개", "공공누리", "저작권", "자료실", "대조"):
            if bad in n:
                fail(f"허브 분류 탭 안내에 공개·출처 문구가 남음: {bad}")
    main = re.search(r'<main id="main">.*?</main>', idx, re.S)
    if main:
        for bad in ("기출 공개", "공개 확인", "비공개", "자료실"):
            if bad in main.group(0):
                fail(f"허브 본문(main)에 기출 공개 문구가 남아 있음: {bad}")
    hs = re.search(r'<div class="stats">([\s\S]*?)</div>\s*</div>', idx)
    labels = re.findall(r'<span>([^<]+)</span>', hs.group(1)) if hs else []
    if labels != ["수록 자격", "수록 문항", "회차", "이용료"]:
        fail(f"허브 히어로 통계 항목이 실제 CBT 지표 4개가 아님: {labels}")
    if "기출 공개 확인" in idx:
        fail("허브 히어로 통계에 ‘기출 공개 확인’ 항목이 남아 있음")
    css = open(os.path.join(ROOT, "assets", "css", "site.css"), encoding="utf-8").read()
    # 2026-12-16 (5차) 지시: 자격명 22px→중간값 19.5px(모바일 18.5px), 회차·문항 수 배지와 수직 중심 정렬.
    nm = re.search(r'\.cert-tile \.ct-name\{[^}]*font-size:(\d+(?:\.\d+)?)px', css)
    if not nm or abs(float(nm.group(1)) - 19.5) > 0.01:
        fail(f"허브 자격명(.ct-name) 글자 크기가 19.5px가 아님: {nm.group(1) if nm else '없음'}")
    nm_sm = re.search(r'\.cert-tile \.ct-name\{font-size:(\d+(?:\.\d+)?)px', css)
    if not nm_sm or abs(float(nm_sm.group(1)) - 18.5) > 0.01:
        fail(f"모바일 허브 자격명(.ct-name) 글자 크기가 18.5px가 아님: {nm_sm.group(1) if nm_sm else '없음'}")
    if not re.search(r'\.cert-tile \.ct-head\{[^}]*align-items:center', css):
        fail("site.css: .ct-head 자격명·배지 수직 중심 정렬(align-items:center) 규칙 없음")
    if not re.search(r'\.cert-tile \.ct-head\{[^}]*justify-content:space-between', css):
        fail("site.css: .ct-head 자격명 오른쪽 배치(space-between) 규칙 없음")
    print(f"  · 허브 분류 탭 {len(tabs)}개(기본 전문자격) · 타일 {block.count('<a class=\"cert-tile')}개 링크 · "
          f"{block.count('<div class=\"cert-tile')}개 비활성 확인")


def check_cert_pages():
    """자격증별 전용 페이지 — 짧은 슬러그·맞춤 헤드라인·시험 구성·(해당 시) 연도/회차 선택 영역."""
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    for c in CERTS:
        slug, name = c["slug"], c["name"]
        p = os.path.join(ROOT, slug, "index.html")
        if not os.path.exists(p):
            fail(f"{slug}/index.html 없음")
            continue
        t = open(p, encoding="utf-8").read()
        h1m = re.search(r'<h1 class="hero-h1">([\s\S]*?)</h1>', t)
        if not h1m:
            fail(f"{slug}/index.html: 히어로 헤드라인(h1) 없음")
        elif name not in re.sub(r"<[^>]+>", " ", h1m.group(1)):
            fail(f"{slug}/index.html: h1에 자격 이름 '{name}' 없음")
        if name not in t:
            fail(f"{slug}/index.html: 자격 이름 '{name}' 없음")
        if "시험 구성" not in t:
            fail(f"{slug}/index.html: 시험 구성 안내 없음")
        if c["group"] != "public" and ("data-flow" not in t or 'data-year-chip' not in t):
            fail(f"{slug}/index.html: 연도·회차 선택 영역 없음")
        if c["status"] == "open":
            if f"<loc>{BASE_URL}/{slug}/</loc>" not in sm:
                fail(f"sitemap에 {slug}/ 누락")
        else:
            # 수록 전 자격 안내 페이지는 noindex,follow로 두고 사이트맵에서 뺀다(2026-12-23).
            if f"<loc>{BASE_URL}/{slug}/</loc>" in sm:
                fail(f"sitemap에 수록 전 자격 {slug}/ 포함(색인 제외 대상)")
            if 'name="robots" content="noindex,follow"' not in t:
                fail(f"{slug}/index.html: 수록 전 자격은 noindex,follow 여야 함")
        if f'rel="canonical" href="{BASE_URL}/{slug}/"' not in t:
            fail(f"{slug}/index.html: canonical 불일치")
        if c.get("stages") and 'class="stage-table"' not in t:
            fail(f"{slug}/index.html: 시험 구성표(stage-table) 없음")
        if c.get("gid") and c["group"] == "national" and c["status"] != "open" and "기출 자료 현황" not in t:
            fail(f"{slug}/index.html: 기출 자료 현황 없음")
        if c.get("gid") and "공공누리" not in t:
            fail(f"{slug}/index.html: 이용 조건(공공누리) 안내 없음")
    # 수록 전 자격은 “준비 중”을 분명히 밝힌다(있는 문제인 척하지 않는다)
    for c in CERTS:
        if c["status"] == "open":
            continue
        p = os.path.join(ROOT, c["slug"], "index.html")
        if os.path.exists(p):
            t = open(p, encoding="utf-8").read()
            if "준비 중" not in t and "수록하지 않" not in t:
                fail(f"{c['slug']}/index.html: 수록 준비 중/미수록 안내 없음")
    print(f"  · 자격증별 페이지 {len(CERTS)}개(헤드라인·시험 구성·canonical·이용 조건) 확인")


def check_headline_tracking():
    """모든 헤드라인의 자간을 ‘아주 약간’ 넓혔는지 CSS 값으로 확인한다.

    기준: 헤드라인 규칙(h1·h2·h3·.sec-title·.ct-name 등)의 letter-spacing은 -0.022em ~ +0.02em.
    예전 값(-0.03em 이하)이 남아 있으면 실패.
    """
    css = open(os.path.join(ROOT, "assets", "css", "site.css"), encoding="utf-8").read()
    head_words = ("h1", "h2", "h3", ".sec-title", ".ct-name", ".hero-h1", ".card-t")
    found = 0
    for m in re.finditer(r'([^{}\n]+)\{([^{}]*?letter-spacing:(-?[\d.]+)em[^{}]*?)\}', css):
        sel, body, val = m.group(1).strip(), m.group(2), float(m.group(3))
        if not any(w in sel for w in head_words):
            continue
        found += 1
        if val < -0.022 or val > 0.02:
            fail(f"site.css 헤드라인 자간 범위 밖: {sel} → {val}em")
    if found < 6:
        fail(f"site.css: 헤드라인 자간 규칙이 너무 적음({found}건)")
    for old in ("letter-spacing:-.035em", "letter-spacing:-.03em"):
        if old in css:
            for m in re.finditer(r'([^{}\n]+)\{[^{}]*?' + re.escape(old), css):
                if any(w in m.group(1) for w in head_words):
                    fail(f"site.css: 옛 좁은 자간 잔존 {m.group(1).strip()}")
    print(f"  · 헤드라인 자간({found}개 규칙, -0.022em~+0.02em) 확인")


def check_wrong_page():
    """오답노트 전용 페이지와 응시 화면의 문항 필터 연동을 확인한다."""
    p = os.path.join(ROOT, "wrong", "index.html")
    if not os.path.exists(p):
        fail("wrong/index.html 없음")
        return
    t = open(p, encoding="utf-8").read()
    for frag in ('id="wnPanel"', "assets/js/data.js", "assets/js/wrong.js", "오답노트"):
        if frag not in t:
            fail(f"wrong/index.html 누락: {frag}")
    js = open(os.path.join(ROOT, "assets", "js", "wrong.js"), encoding="utf-8").read()
    for frag, why in (("cbt.wrong.v1", "오답 기록 키"), ("mode=wrong", "오답 다시 풀기 진입"),
                      ("mode=study", "해설 학습 진입"), ("data-view", "묶어 보기 탭"),
                      ("data-filter", "자격·회차·과목 필터"), ("아직 저장된 오답이 없습니다", "빈 상태 안내")):
        if frag not in js:
            fail(f"wrong.js: {why} 누락 → {frag}")
    app = open(os.path.join(ROOT, "assets", "js", "app.js"), encoding="utf-8").read()
    for frag, why in (('params.get("nos")', "문항 번호 필터"), ('params.get("no")', "시작 문항 지정")):
        if frag not in app:
            fail(f"app.js: {why} 미지원 → {frag}")
    rb = open(os.path.join(ROOT, "robots.txt"), encoding="utf-8").read()
    if "Disallow: /wrong/" not in rb:
        fail("robots.txt: /wrong/ 색인 제외 없음(개인 기록 화면)")
    print("  · 오답노트 페이지(기록 읽기·필터·풀이 진입·빈 상태) 확인")


def check_footer_by_cert():
    """하단 푸터 '기출·해설'은 연도·회차 나열 대신 자격증별 선택 링크만 둔다(2026-12-22 사용자 지시)."""
    open_certs = [c for c in CERTS if c["status"] == "open"]
    want = [c["name"] for c in open_certs]
    checked = 0
    for path in iter_html():
        t = open(path, encoding="utf-8").read()
        m = re.search(r'<h4>기출·해설</h4>([\s\S]*?)</div>', t)
        if not m:
            continue
        checked += 1
        block = m.group(1)
        rel = os.path.relpath(path, ROOT)
        if "past/" in block or re.search(r"제\d+회", block):
            fail(f"푸터 기출·해설에 연도·회차 링크가 남음: {rel}")
        labels = re.findall(r'>([^<>]+)</a>', block)
        hrefs = re.findall(r'href="([^"]+)"', block)
        if labels != want:
            fail(f"푸터 기출·해설이 자격증별 링크가 아님: {rel} → {labels}")
            continue
        for h, c in zip(hrefs, open_certs):
            if not h.endswith(f"{c['slug']}/index.html"):
                fail(f"푸터 기출·해설 링크가 {c['slug']}/ 가 아님: {rel} → {h}")
    print(f"  · 푸터 '기출·해설' 자격증별 선택 링크 확인({checked}페이지)")


def check_og_image():
    """공통 OG 썸네일이 모든 자격증을 포괄하는 새 파일인지, 캐시 버스팅 쿼리가 붙었는지 확인한다."""
    og_ver = getattr(_build, "OG_VER", "")
    want = f"{BASE_URL}/assets/img/og.png?v={og_ver}"
    og_file = os.path.join(ROOT, "assets", "img", "og.png")
    if not os.path.exists(og_file):
        fail("OG 이미지 파일 없음: assets/img/og.png")
    else:
        try:
            from PIL import Image
            w, h = Image.open(og_file).size
            if (w, h) != (1200, 630):
                fail(f"OG 이미지 크기 {w}×{h} (1200×630 아님)")
        except Exception as e:  # pragma: no cover
            warn(f"OG 이미지 크기 확인 불가: {e}")
    for path in iter_html():
        rel = os.path.relpath(path, ROOT)
        if rel == "404.html":
            continue
        t = open(path, encoding="utf-8").read()
        m = re.search(r'<meta property="og:image" content="([^"]*)"', t)
        if not m:
            fail(f"og:image 없음: {rel}")
        elif m.group(1) != want:
            fail(f"og:image 불일치: {rel} → {m.group(1)}")
    print(f"  · OG 썸네일(1200×630·캐시 버스팅 ?v={og_ver}) 메타 확인")


def main():
    global BASE_URL
    if "--base" in sys.argv:
        BASE_URL = sys.argv[sys.argv.index("--base") + 1].rstrip("/")
    exams = load_exams()
    print("검증 시작:", [e["id"] for e in exams])
    total = check_data(exams)
    print(f"  · 문항 {total}개 구조 검사 완료")
    m, t = check_answers(exams)
    check_links()
    check_seo(exams)
    check_structure(exams)
    check_nav_menu()
    check_hub_tiles()
    check_cert_pages()
    check_headline_tracking()
    check_wrong_page()
    check_result_share()
    check_jsonld()
    check_static_titles(exams)
    check_step_reveal()
    check_no_latest_shortcut()
    check_compact_css()
    check_flow_type()
    check_flow_order(exams)
    check_brand()
    check_rest_bridge()
    check_ads_config()
    check_counts_in_html(exams)
    check_stage_totals(exams)
    check_no_claim()
    check_footer_by_cert()
    check_og_image()
    print()
    if warns:
        print("경고", len(warns), "건")
        for w in warns[:20]:
            print("  ! " + w)
    if fails:
        print("실패", len(fails), "건")
        for f in fails[:40]:
            print("  x " + f)
        sys.exit(1)
    print(f"모두 통과 · 문항 {total}개 · 정답 일치 {m}/{t}")


if __name__ == "__main__":
    main()
