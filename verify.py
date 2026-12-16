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
STAGE_ORDER = ["1-1", "2-1", "2-2"]
STAGE_NUM = {"1-1": 1, "2-1": 2, "2-2": 2}
fails, warns = [], []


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
    ref_ids = {"j35-1st", "j36-1st", "j35-2nd", "j35-2nd2"}  # 선지별 검토를 새로 작성한 회차
    total = 0
    noted_exams = set()
    for e in exams:
        if not e.get("cert"):
            fail(f"{e['id']}: cert 없음")
        if e.get("stageKey") not in {None, "1-1", "2-1", "2-2"}:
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
    need = [f"{BASE_URL}/", f"{BASE_URL}/broker/"] + [f"{BASE_URL}/past/{e['id']}/" for e in exams]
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
    if stages - {"1-1", "2-1", "2-2"}:
        fail(f"알 수 없는 stageKey: {stages - {'1-1', '2-1', '2-2'}}")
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
    if re.search(r'class="cert-tile is-open" href="([^"]+)"', idx) is None:
        fail("index.html: 자격증 타일이 링크(<a>)가 아님")
    else:
        href = re.search(r'class="cert-tile is-open" href="([^"]+)"', idx).group(1)
        if href not in ("broker/index.html", "broker/"):
            fail(f"index.html: 자격증 타일 링크 {href}")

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
    want = {e["id"] for e in load_exams()}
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
    """차수를 고른 뒤 교시·과목이 1교시부터 오름차순으로 나오는지, 응시 화면 선택기도 같은 순서인지 확인."""
    by_id = {e["id"]: e for e in exams}
    for page in (os.path.join("broker", "index.html"),):
        t = open(os.path.join(ROOT, page), encoding="utf-8").read()
        chunks = t.split('<div class="flow-panel')[1:]
        if not chunks:
            fail(f"{page}: 순차 선택 패널 없음")
            continue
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
                seen_rows.add((year, k))
                if f'id="stage-{k}-{year}"' not in ch:
                    fail(f"{page}: {year}년 {k} 교시 행의 id 누락")
        for e in exams:
            if (e["year"], stage_key_of(e)) not in seen_rows:
                fail(f"{page}: {e['id']} 선택 항목 누락")
        if "data-missing=\"1\"" not in t:
            fail(f"{page}: 수록 전 차수의 ‘준비 중’ 안내 없음")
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
    """교시별 공식 문항 수(1차 1교시 80·2차 1교시 80·2차 2교시 40)와 일치하는지 확인한다."""
    want = {"1-1": 80, "2-1": 80, "2-2": 40}
    labels = {"1-1": "1차 1교시", "2-1": "2차 1교시", "2-2": "2차 2교시"}
    for e in exams:
        k = e.get("stageKey") or "1-1"
        if k in want and e["questionCount"] != want[k]:
            fail(f"{e['id']}: {labels[k]} 문항 {e['questionCount']} != 공식 {want[k]}")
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
