#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""순차 선택 흐름 점검 — ① 자격증 → ② 연도 → ③ 차수 → 1교시부터 과목.

사용: LD_LIBRARY_PATH=<chromium libs> python3 tools/browser_stepflow_check.py [--root .] [--out DIR]

확인 항목
  1) 390×844 · 768×1024 · 1280×800에서 허브·자격증 페이지·응시 화면을 연다
  2) 콘솔 오류 0 · 페이지 오류 0 · 4xx/5xx 0
  3) 가로 넘침 0 · 요소 겹침 0 · 단계 값 잘림 0
  4) 연도 → 차수를 실제로 눌러, 열린 패널의 교시가 1교시부터 오름차순인지 확인
  5) 2026 → 2차처럼 일부 교시만 수록된 차수는 수록 교시가 열리고 남은 교시는 ‘준비 중’ 행으로 표시되는지 확인
  6) cbt.html 회차·교시 선택기와 과목 칩의 순서가 오름차순인지 확인
  7) 각 단계 화면을 스크린샷으로 남긴다
"""
import argparse, functools, http.server, json, os, re, socketserver, sys, threading

from playwright.sync_api import sync_playwright

try:  # 자격증 수는 build.py 의 CERTS 를 기준으로 본다.
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import build as _build
    EXPECT_TILES = len(_build.CERTS)
except Exception:
    EXPECT_TILES = 4

CIRC = ["①", "②", "③", "④", "⑤"]
STAGE_ORDER = ["1-1", "1-2", "2-1", "2-2"]
STAGE_LABEL = {"1-1": "1차 1교시", "1-2": "1차 2교시", "2-1": "2차 1교시", "2-2": "2차 2교시"}
STAGE_ROW = {"1-1": "1교시", "1-2": "2교시", "2-1": "1교시", "2-2": "2교시"}

OVERLAY = ".mobile-bar, .toast, .modal, .site-header, .exam-dock, .exam-bar"

OVERLAP_JS = """
(overlaySel) => {
  const sel = '.fchip, .flow-step, .stage-row, .subj-card, .sc-main, .sc-side, .btn, .ad-slot, .partner-slot';
  const els = [...document.querySelectorAll(sel)].filter(e => {
    const r = e.getBoundingClientRect();
    const st = getComputedStyle(e);
    return r.width > 4 && r.height > 4 && st.visibility !== 'hidden' && st.display !== 'none'
      && !e.closest(overlaySel);
  });
  const hits = [];
  for (let i = 0; i < els.length; i++) {
    for (let j = i + 1; j < els.length; j++) {
      const a = els[i], b = els[j];
      if (a.contains(b) || b.contains(a)) continue;
      const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
      const ox = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left);
      const oy = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
      if (ox > 2 && oy > 2) hits.push((a.className || a.tagName) + ' x ' + (b.className || b.tagName));
    }
  }
  return hits.slice(0, 6);
}
"""

CLIP_JS = """
() => {
  const out = [];
  const els = [...document.querySelectorAll('.fs-v, .fchip b, .sr-head h3, .sc-main b, .flow-step .fs-l, .ct-name, .ct-desc')];
  for (const e of els) {
    if (!e.offsetParent) continue;
    if (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 2) {
      out.push((e.className || e.tagName) + ': ' + e.textContent.trim().slice(0, 18));
    }
  }
  return out.slice(0, 6);
}
"""

HUB_JS = """
() => {
  const tiles = [...document.querySelectorAll('.cert-tile')];
  const open = document.querySelector('.cert-tile.is-open');
  const hero = document.querySelector('.hero');
  const certs = document.getElementById('certs');
  const vh = window.innerHeight;
  const tileBoxes = tiles.map(t => t.getBoundingClientRect());
  return {
    tiles: tiles.length,
    tileNames: tiles.map(t => (t.querySelector('.ct-name') ? t.querySelector('.ct-name').textContent.trim() : null)),
    openHref: open ? open.getAttribute('href') : null,
    openTiles: document.querySelectorAll('.cert-tile.is-open').length,
    yearChips: document.querySelectorAll('[data-year-chip]').length,
    stageChips: document.querySelectorAll('[data-stage-chip]').length,
    flowBlocks: document.querySelectorAll('[data-flow]').length,
    heroExamLinks: hero ? hero.querySelectorAll('a[href*="cbt.html?exam="]').length : null,
    bodyExamLinks: document.querySelectorAll('main a[href*="cbt.html?exam="]').length,
    latestShortcut: /최근 회차|최신 회차|바로 풀기/.test(document.body.innerText),
    ctGo: document.querySelectorAll('.ct-go').length,
    certsTop: certs ? Math.round(certs.getBoundingClientRect().top + window.scrollY) : null,
    tilesInFirstScreen: tileBoxes.filter(b => b.top < vh && b.bottom > 0).length,
    tilesFullyInFirstScreen: tileBoxes.filter(b => b.top >= 0 && b.bottom <= vh).length,
    docH: document.documentElement.scrollHeight,
    scrollY: window.scrollY
  };
}
"""

STATE_JS = """
() => {
  const root = document.querySelector('[data-flow]');
  if (!root) return null;
  const vis = el => {
    if (!el) return false;
    const st = getComputedStyle(el);
    return st.display !== 'none' && st.visibility !== 'hidden' && el.getBoundingClientRect().height > 0;
  };
  const p = root.querySelector('.flow-panel.is-on');
  const val = k => { const e = root.querySelector('[data-val="' + k + '"]'); return e ? e.textContent.trim() : null; };
  const yearOn = root.querySelector('[data-year-chip].is-on');
  const stageOn = root.querySelector('[data-stage-chip].is-on');
  const starts = [...root.querySelectorAll('[data-start]')].filter(vis);
  return {
    step: {cert: val('cert'), year: val('year'), stage: val('stage')},
    yearOn: yearOn ? yearOn.getAttribute('data-year') : null,
    stageOn: stageOn ? stageOn.getAttribute('data-stage') : null,
    yearChips: root.querySelectorAll('[data-year-chip]').length,
    stageChips: root.querySelectorAll('[data-stage-chip]').length,
    stageSubs: [...root.querySelectorAll('[data-stage-chip] .fc-sub')].map(e => e.textContent.trim()),
    stageVisible: vis(root.querySelector('[data-row="stage"]')),
    outVisible: vis(root.querySelector('.flow-out')),
    startsVisible: starts.map(a => ({href: a.getAttribute('href'), text: a.textContent.trim()})),
    yearTop: Math.round(root.querySelector('[data-row="year"]').getBoundingClientRect().top),
    panel: p ? {
      year: p.getAttribute('data-year'),
      stage: p.getAttribute('data-stage'),
      missing: p.getAttribute('data-missing') === '1',
      rows: [...p.querySelectorAll('.stage-row')].map(r => r.getAttribute('data-stage-key')),
      heads: [...p.querySelectorAll('.sr-head h3')].map(e => e.textContent.trim()),
      subs: [...p.querySelectorAll('.subj-card b')].map(e => e.textContent.trim()),
      metas: [...p.querySelectorAll('.sc-meta')].map(e => e.textContent.trim()),
      starts: [...p.querySelectorAll('[data-start]')].map(a => a.getAttribute('href')),
      hrefs: [...p.querySelectorAll('.subj-card .sc-main, .stage-row .btn-primary, .stage-row .btn-ghost')]
        .map(a => a.getAttribute('href')),
      text: p.textContent.replace(/\\s+/g, ' ').trim().slice(0, 400),
    } : null,
    hash: location.hash
  };
}
"""


def load_exams(root):
    exams = []
    d = os.path.join(root, "data")
    for n in sorted(os.listdir(d)):
        if n.endswith(".json"):
            with open(os.path.join(d, n), encoding="utf-8") as f:
                x = json.load(f)
            if isinstance(x, dict) and x.get("id"):
                exams.append(x)
    return exams


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="/tmp/shots")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    os.makedirs(a.out, exist_ok=True)
    exams = load_exams(root)
    by_id = {e["id"]: e for e in exams}
    expect_years = len({str(x.get("year")) for x in exams if (x.get("cert") or "broker") == "broker"})
    problems, report = [], []

    def stage_key(e):
        return e.get("stageKey") or "1-1"

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    def open_page(ctx, path):
        pg = ctx.new_page()
        errs, perrs, bad = [], [], []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: perrs.append(str(e)))
        pg.on("response", lambda r: bad.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        pg.goto(base + path, wait_until="networkidle")
        pg.wait_for_timeout(250)
        return pg, errs, perrs, bad

    def audit(pg, label, errs, perrs, bad, want_flow=True):
        overflow = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        overlaps = pg.evaluate(OVERLAP_JS, OVERLAY)
        clips = pg.evaluate(CLIP_JS)
        state = pg.evaluate(STATE_JS) if want_flow else None
        rec = {"label": label, "console": len(errs), "pageerror": len(perrs), "http4xx5xx": len(bad),
               "overflowX": overflow, "overlaps": overlaps, "clipped": clips, "state": state}
        if errs:
            problems.append(f"{label}: 콘솔 오류 {errs[:2]}")
        if perrs:
            problems.append(f"{label}: 페이지 오류 {perrs[:2]}")
        if bad:
            problems.append(f"{label}: 4xx/5xx {bad[:2]}")
        if overflow > 1:
            problems.append(f"{label}: 가로 넘침 {overflow}px")
        if overlaps:
            problems.append(f"{label}: 요소 겹침 {overlaps}")
        if clips:
            problems.append(f"{label}: 글자 잘림 {clips}")
        report.append(rec)
        return state

    def expected_subjects(year, stage):
        rows = []
        for k in STAGE_ORDER:
            if not k.startswith(str(stage) + "-"):
                continue
            e = next((x for x in exams if str(x.get("year")) == str(year) and stage_key(x) == k), None)
            if not e:
                continue
            for i, s in enumerate(e["subjects"], 1):
                rows.append({"key": k, "name": s["name"], "meta": f'{s["count"]}문항 · {STAGE_ROW[k]} {i}과목'})
        return rows

    with sync_playwright() as p:
        b = p.chromium.launch()
        for vp, w, h in (("mobile", 390, 844), ("tablet", 768, 1024), ("pc", 1280, 800)):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            for name, path in (("hub", "/"), ("broker", "/broker/")):
                pg, errs, perrs, bad = open_page(ctx, path)
                if name == "hub":
                    # 허브는 자격증만 고른다 — 연도·차수 선택기가 없고, 타일을 누르면 전용 화면으로 이동
                    audit(pg, f"{vp}/hub/default", errs, perrs, bad, want_flow=False)
                    hub = pg.evaluate(HUB_JS)
                    report.append({"label": f"{vp}/hub/info", "hub": hub})
                    if hub["tiles"] != EXPECT_TILES:
                        problems.append(f"{vp}/hub: 자격증 타일 {hub['tiles']}개({EXPECT_TILES}개 기대)")
                    if hub["openTiles"] != 4 or hub["openHref"] != "appraiser/index.html":
                        problems.append(f"{vp}/hub: 수록 자격증 타일 링크 {hub['openHref']}")
                    if hub["yearChips"] or hub["stageChips"] or hub["flowBlocks"]:
                        problems.append(f"{vp}/hub: 연도·차수 선택기가 허브에 남아 있음 "
                                        f"(year={hub['yearChips']}, stage={hub['stageChips']}, flow={hub['flowBlocks']})")
                    if hub["heroExamLinks"]:
                        problems.append(f"{vp}/hub: 히어로에 응시 화면 바로가기 {hub['heroExamLinks']}개")
                    if hub["bodyExamLinks"]:
                        problems.append(f"{vp}/hub: 본문에 응시 화면 바로가기 {hub['bodyExamLinks']}개")
                    if hub["latestShortcut"]:
                        problems.append(f"{vp}/hub: '최근 회차·바로 풀기' 문구가 남아 있음")
                    if hub.get("ctGo"):
                        problems.append(f"{vp}/hub: 삭제한 ‘전용 화면’ 배지 {hub['ctGo']}개")
                    if hub.get("docH") and hub["certsTop"] is not None and hub["certsTop"] > hub["docH"]:
                        problems.append(f"{vp}/hub: 자격증 타일 위치 이상")
                    pg.screenshot(path=os.path.join(a.out, f"{vp}_hub_1-default.png"))
                    pg.eval_on_selector("#certs", "el => el.scrollIntoView({block:'start'})")
                    pg.wait_for_timeout(250)
                    pg.screenshot(path=os.path.join(a.out, f"{vp}_hub_2-certs.png"))
                    # 자격증 타일 클릭 → 전용 화면 이동
                    with pg.expect_navigation():
                        pg.click(".cert-tile.is-open")
                    pg.wait_for_timeout(250)
                    if not pg.url.rstrip("/").endswith("appraiser") and not pg.url.rstrip("/").endswith("appraiser/index.html"):
                        problems.append(f"{vp}/hub: 타일 클릭 후 이동한 주소 {pg.url}")
                    if pg.evaluate("() => !!document.querySelector('[data-flow]')") is not True:
                        problems.append(f"{vp}/hub: 타일 클릭 후 자격증 페이지의 선택 흐름이 없음")
                    pg.screenshot(path=os.path.join(a.out, f"{vp}_hub_3-to-broker.png"))
                    pg.close()
                    continue
                # ① 처음 — 연도 선택지만 보이고, 차수·교시·시작하기는 접혀 있어야 한다
                st = audit(pg, f"{vp}/{name}/default-year-only", errs, perrs, bad)
                if not st:
                    problems.append(f"{vp}/{name}: 순차 선택 흐름 없음")
                else:
                    if st["yearChips"] != expect_years:
                        problems.append(f"{vp}/{name}: 연도 선택지 {st['yearChips']}개({expect_years}개 기대)")
                    if st["stageChips"] != 2:
                        problems.append(f"{vp}/{name}: 차수 선택지 {st['stageChips']}개(2개 기대)")
                    if st["yearOn"] or st["stageOn"]:
                        problems.append(f"{vp}/{name}: 처음인데 연도·차수가 선택됨 {st['yearOn']}/{st['stageOn']}")
                    if st["stageVisible"]:
                        problems.append(f"{vp}/{name}: 처음인데 차수 선택지가 보임")
                    if st["outVisible"] or st["panel"]:
                        problems.append(f"{vp}/{name}: 처음인데 교시·과목이 보임")
                    if st["startsVisible"]:
                        problems.append(f"{vp}/{name}: 처음인데 시작하기 버튼이 보임")
                    if st["step"]["year"] != "선택 전" or st["step"]["stage"] != "선택 전":
                        problems.append(f"{vp}/{name}: 처음 단계 표시 {st['step']}")
                pg.screenshot(path=os.path.join(a.out, f"{vp}_{name}_1-year-only.png"))

                # ② 연도 2024 클릭 — 차수 선택지가 열리고, 교시·시작하기는 아직 접혀 있다
                pg.click('[data-year-chip][data-year="2024"]')
                pg.wait_for_timeout(240)
                st = audit(pg, f"{vp}/{name}/year-2024", errs, perrs, bad)
                if st:
                    if not st["stageVisible"]:
                        problems.append(f"{vp}/{name}: 연도를 골랐는데 차수 선택지가 열리지 않음")
                    if st["outVisible"] or st["panel"]:
                        problems.append(f"{vp}/{name}: 연도만 골랐는데 교시·과목이 보임")
                    if st["startsVisible"]:
                        problems.append(f"{vp}/{name}: 연도만 골랐는데 시작하기가 보임")
                    if st["yearOn"] != "2024" or st["stageOn"]:
                        problems.append(f"{vp}/{name}: 연도 선택 상태 {st['yearOn']}/{st['stageOn']}")
                    if st["step"]["year"] != "2024년" or st["step"]["stage"] != "선택 전":
                        problems.append(f"{vp}/{name}: 연도 선택 단계 표시 {st['step']}")
                    if st["stageSubs"] != ["1교시", "1·2교시"]:
                        problems.append(f"{vp}/{name}: 2024년 차수 표시 {st['stageSubs']}")
                pg.screenshot(path=os.path.join(a.out, f"{vp}_{name}_2-year-2024.png"))

                # ③ 차수 2차 클릭 — 1교시부터 오름차순 교시·과목과 ‘시작하기’ 버튼
                pg.click('[data-stage-chip][data-stage="2"]')
                pg.wait_for_timeout(340)
                st = audit(pg, f"{vp}/{name}/2024-2", errs, perrs, bad)
                exp = expected_subjects(2024, 2)
                if st:
                    pn = st["panel"] or {}
                    if not st["outVisible"] or not pn:
                        problems.append(f"{vp}/{name}: 차수를 골랐는데 교시·과목이 열리지 않음")
                    if pn.get("year") != "2024" or pn.get("stage") != "2":
                        problems.append(f"{vp}/{name}: 2024년 2차 선택 후 패널 {pn.get('year')}-{pn.get('stage')}")
                    if pn.get("rows") != ["2-1", "2-2"]:
                        problems.append(f"{vp}/{name}: 2차 교시 순서 {pn.get('rows')}")
                    if pn.get("heads") != ["2차 1교시", "2차 2교시"]:
                        problems.append(f"{vp}/{name}: 2차 교시 표시 {pn.get('heads')}")
                    if pn.get("subs") != [x["name"] for x in exp]:
                        problems.append(f"{vp}/{name}: 과목 순서 {pn.get('subs')} != {[x['name'] for x in exp]}")
                    if pn.get("metas") != [x["meta"] for x in exp]:
                        problems.append(f"{vp}/{name}: 과목 번호 표시 {pn.get('metas')}")
                    if not all(pn.get("hrefs") or []):
                        problems.append(f"{vp}/{name}: 과목·교시 링크 누락")
                    starts = pn.get("starts") or []
                    if len(starts) != 2 or len(st["startsVisible"]) != 2:
                        problems.append(f"{vp}/{name}: 시작하기 버튼 {len(starts)}개(교시마다 1개, 2개 기대)")
                    if starts and "exam=j35-2nd&mode=exam" not in starts[0]:
                        problems.append(f"{vp}/{name}: 2차 1교시 시작하기 링크 {starts[0]}")
                    if len(starts) > 1 and "exam=j35-2nd2&mode=exam" not in starts[1]:
                        problems.append(f"{vp}/{name}: 2차 2교시 시작하기 링크 {starts[1]}")
                    if st["step"]["year"] != "2024년" or st["step"]["stage"] != "2차":
                        problems.append(f"{vp}/{name}: 단계 표시 {st['step']}")
                    if st["hash"] != "#pick-2024-2":
                        problems.append(f"{vp}/{name}: 주소 해시 {st['hash']}")
                pg.screenshot(path=os.path.join(a.out, f"{vp}_{name}_3-stage-2024-2-start.png"))

                # ④ 시작하기 클릭 — cbt.html 실전 모의고사 진입
                with pg.expect_navigation():
                    pg.click('.flow-panel.is-on [data-start="1"]')
                pg.wait_for_timeout(1200)
                entered = pg.evaluate("""() => {
                  const qs = new URLSearchParams(location.search);
                  const stem = document.querySelector('.q-stem');
                  return {url: location.pathname + location.search, exam: qs.get('exam'), mode: qs.get('mode'),
                          stem: stem ? stem.textContent.trim().slice(0, 24) : null,
                          choices: document.querySelectorAll('.choice').length};
                }""")
                if "cbt.html" not in entered["url"] or entered["exam"] != "j35-2nd" or entered["mode"] != "exam":
                    problems.append(f"{vp}/{name}: 시작하기 진입 실패 {entered['url']}")
                if not entered["stem"] or entered["choices"] < 4:
                    problems.append(f"{vp}/{name}: 시작하기 후 문항 렌더링 실패 {entered}")
                pg.screenshot(path=os.path.join(a.out, f"{vp}_{name}_4-start-cbt.png"))
                pg.close()
                pg, errs, perrs, bad = open_page(ctx, path)

                # 2026 → 2차: 2차 1교시·2교시 모두 수록되어 두 교시가 차례로 열린다
                pg.click('[data-year-chip][data-year="2026"]')
                pg.wait_for_timeout(180)
                st = audit(pg, f"{vp}/{name}/2026-year", errs, perrs, bad)
                if st and st["stageSubs"] != ["1교시", "1·2교시"]:
                    problems.append(f"{vp}/{name}: 2026년 차수 표시 {st['stageSubs']}(2차 1교시 수록)")
                pg.click('[data-stage-chip][data-stage="2"]')
                pg.wait_for_timeout(300)
                st = audit(pg, f"{vp}/{name}/2026-2", errs, perrs, bad)
                if st:
                    pn = st["panel"] or {}
                    if pn.get("year") != "2026" or pn.get("stage") != "2":
                        problems.append(f"{vp}/{name}: 2026년 2차 패널 {pn.get('year')}-{pn.get('stage')}")
                    if pn.get("rows") != ["2-1", "2-2"]:
                        problems.append(f"{vp}/{name}: 2026년 2차 교시 행 {pn.get('rows')}")
                    if pn.get("heads") != ["2차 1교시", "2차 2교시"]:
                        problems.append(f"{vp}/{name}: 2026년 2차 교시 표시 {pn.get('heads')}")
                    starts = pn.get("starts") or []
                    if not any("exam=j37-2nd&mode=exam" in x for x in starts):
                        problems.append(f"{vp}/{name}: 2026년 2차 1교시 시작하기 링크 {starts}")
                    if not any("exam=j37-2nd2&mode=exam" in x for x in starts):
                        problems.append(f"{vp}/{name}: 2026년 2차 2교시 시작하기 링크 {starts}")
                    if "준비 중" in (pn.get("text") or ""):
                        problems.append(f"{vp}/{name}: 2026년 2차에 준비 중 문구가 남아 있음")
                pg.screenshot(path=os.path.join(a.out, f"{vp}_{name}_3-2026-2.png"))

                # 새로고침해도 선택이 유지되는지(해시) — 2026년 2차 선택이 그대로 열린다
                url = pg.url
                pg2, e2, p2, b2 = open_page(ctx, url.replace(base, ""))
                st = audit(pg2, f"{vp}/{name}/reload", e2, p2, b2)
                if st and (st["panel"]["year"] != "2026" or st["panel"]["stage"] != "2"):
                    problems.append(f"{vp}/{name}: 새로고침 후 선택 유지 실패")
                pg2.close()

                # 옛 링크(#stage-2-1) 호환
                pg3, e3, p3, b3 = open_page(ctx, path + "#stage-2-1")
                st = audit(pg3, f"{vp}/{name}/legacy-stage", e3, p3, b3)
                if st and not st["panel"]["missing"] and st["panel"]["stage"] != "2":
                    problems.append(f"{vp}/{name}: #stage-2-1 이동 실패")
                pg3.close()
                pg.close()

            # 감정평가사 전용 페이지 — 2026 → 1차: 1교시·2교시 모두 수록, 2차: 준비 중
            pg, errs, perrs, bad = open_page(ctx, "/appraiser/")
            st = audit(pg, f"{vp}/appraiser/default", errs, perrs, bad)
            if not st:
                problems.append(f"{vp}/appraiser: 순차 선택 흐름 없음")
            else:
                if st["yearChips"] != 1 or st["stageChips"] != 2:
                    problems.append(f"{vp}/appraiser: 연도/차수 칩 {st['yearChips']}/{st['stageChips']}")
                if st["stageSubs"] != ["1·2교시", "1·2·3교시"]:
                    problems.append(f"{vp}/appraiser: 차수 표시 {st['stageSubs']}")
            pg.click('[data-year-chip][data-year="2026"]')
            pg.wait_for_timeout(180)
            pg.click('[data-stage-chip][data-stage="1"]')
            pg.wait_for_timeout(300)
            st = audit(pg, f"{vp}/appraiser/2026-1", errs, perrs, bad)
            if st:
                pn = st["panel"] or {}
                if pn.get("rows") != ["1-1", "1-2"]:
                    problems.append(f"{vp}/appraiser: 2026년 1차 교시 행 {pn.get('rows')}")
                if pn.get("heads") != ["1차 1교시", "1차 2교시"]:
                    problems.append(f"{vp}/appraiser: 2026년 1차 교시 표시 {pn.get('heads')}")
                if "준비 중" in (pn.get("text") or ""):
                    problems.append(f"{vp}/appraiser: 1차 수록 교시에 준비 중 문구가 남아 있음")
                starts = pn.get("starts") or []
                if not any("exam=a37-1st&mode=exam" in x for x in starts):
                    problems.append(f"{vp}/appraiser: 1차 1교시 시작하기 링크 {starts}")
                if not any("exam=a37-1st2&mode=exam" in x for x in starts):
                    problems.append(f"{vp}/appraiser: 1차 2교시 시작하기 링크 {starts}")
                if pn.get("subs") != ["민법", "경제학원론", "부동산학원론", "감정평가관계법규", "회계학"]:
                    problems.append(f"{vp}/appraiser: 과목 {pn.get('subs')}")
            pg.screenshot(path=os.path.join(a.out, f"{vp}_appraiser_2026-1.png"))
            pg.click('[data-stage-chip][data-stage="2"]')
            pg.wait_for_timeout(280)
            st = audit(pg, f"{vp}/appraiser/2026-2", errs, perrs, bad)
            if st and "2026년 2차는 준비 중" not in ((st["panel"] or {}).get("text") or ""):
                problems.append(f"{vp}/appraiser: 2차 준비 중 패널 문구 없음")
            pg.screenshot(path=os.path.join(a.out, f"{vp}_appraiser_2026-2.png"))
            pg.close()

            # 세무사 전용 페이지 — 2026 → 1차: 1교시 수록 · 2교시 준비 중, 2차: 준비 중
            pg, errs, perrs, bad = open_page(ctx, "/taxacct/")
            st = audit(pg, f"{vp}/taxacct/default", errs, perrs, bad)
            if not st:
                problems.append(f"{vp}/taxacct: 순차 선택 흐름 없음")
            else:
                if st["yearChips"] != 1 or st["stageChips"] != 2:
                    problems.append(f"{vp}/taxacct: 연도/차수 칩 {st['yearChips']}/{st['stageChips']}")
                if st["stageSubs"] != ["1·2교시", "1·2교시"]:
                    problems.append(f"{vp}/taxacct: 차수 표시 {st['stageSubs']}")
            pg.click('[data-year-chip][data-year="2026"]')
            pg.wait_for_timeout(180)
            pg.click('[data-stage-chip][data-stage="1"]')
            pg.wait_for_timeout(300)
            st = audit(pg, f"{vp}/taxacct/2026-1", errs, perrs, bad)
            if st:
                pn = st["panel"] or {}
                if pn.get("rows") != ["1-1", "1-2"]:
                    problems.append(f"{vp}/taxacct: 2026년 1차 교시 행 {pn.get('rows')}")
                if pn.get("heads") != ["1차 1교시"]:
                    problems.append(f"{vp}/taxacct: 2026년 1차 교시 표시 {pn.get('heads')}")
                if "준비 중" not in (pn.get("text") or ""):
                    problems.append(f"{vp}/taxacct: 1차 2교시 준비 중 문구 없음")
                starts = pn.get("starts") or []
                if not any("exam=t63-1st&mode=exam" in x for x in starts):
                    problems.append(f"{vp}/taxacct: 1차 1교시 시작하기 링크 {starts}")
                if pn.get("subs") != ["재정학", "세법학개론"]:
                    problems.append(f"{vp}/taxacct: 과목 {pn.get('subs')}")
                if pn.get("metas") != ["40문항 · 1교시 1과목", "40문항 · 1교시 2과목"]:
                    problems.append(f"{vp}/taxacct: 과목 메타 {pn.get('metas')}")
            pg.screenshot(path=os.path.join(a.out, f"{vp}_taxacct_2026-1.png"))
            pg.click('[data-stage-chip][data-stage="2"]')
            pg.wait_for_timeout(280)
            st = audit(pg, f"{vp}/taxacct/2026-2", errs, perrs, bad)
            if st and "2026년 2차는 준비 중" not in ((st["panel"] or {}).get("text") or ""):
                problems.append(f"{vp}/taxacct: 2차 준비 중 패널 문구 없음")
            pg.screenshot(path=os.path.join(a.out, f"{vp}_taxacct_2026-2.png"))
            pg.close()

            # 응시 화면 — 회차·교시 선택기와 과목 칩 순서
            pg, errs, perrs, bad = open_page(ctx, "/cbt.html?exam=j34-2nd&mode=study")
            info = pg.evaluate("""() => {
              const sel = document.getElementById('examSelect');
              const opts = [...sel.options].map(o => ({v: o.value, t: o.textContent.trim()}));
              const chips = [...document.querySelectorAll('#subjectChips .subj-chip')].map(a => a.textContent.trim());
              const q = document.querySelector('.q-stem');
              return {opts, chips, q: q ? q.textContent.trim().slice(0, 30) : null,
                      overflow: document.documentElement.scrollWidth - window.innerWidth};
            }""")
            audit(pg, f"{vp}/cbt", errs, perrs, bad, want_flow=False)
            if info["overflow"] > 1:
                problems.append(f"{vp}/cbt: 가로 넘침 {info['overflow']}px")
            for oid in [o["v"] for o in info["opts"]]:
                e = by_id.get(oid)
                if not e:
                    problems.append(f"{vp}/cbt: 알 수 없는 회차 {oid}")
            order = [(by_id[o["v"]]["year"], STAGE_ORDER.index(stage_key(by_id[o["v"]]))) for o in info["opts"]]
            want = sorted(order, key=lambda x: (-x[0], x[1]))
            if order != want:
                problems.append(f"{vp}/cbt: 선택기 순서 {order}")
            # 과목 칩: 전체 + 그 교시 과목(데이터 순서)
            want_chips = ["전체 문항80"] + [f'{s["name"]}{s["count"]}' for s in by_id["j34-2nd"]["subjects"]]
            norm = [c.replace(" ", "") for c in info["chips"]]
            if norm != [c.replace(" ", "") for c in want_chips]:
                problems.append(f"{vp}/cbt: 과목 칩 순서 {info['chips']}")
            pg.screenshot(path=os.path.join(a.out, f"{vp}_cbt_chips.png"))
            # 2차 2교시 — 1교시 옵션보다 뒤에 있는지
            pg.select_option("#examSelect", "j34-2nd2")
            pg.wait_for_timeout(600)
            info2 = pg.evaluate("""() => ({v: document.getElementById('examSelect').value,
              chips: [...document.querySelectorAll('#subjectChips .subj-chip')].map(a => a.textContent.trim()),
              overflow: document.documentElement.scrollWidth - window.innerWidth})""")
            if info2["v"] != "j34-2nd2":
                problems.append(f"{vp}/cbt: 2차 2교시 선택 실패 {info2}")
            pg.screenshot(path=os.path.join(a.out, f"{vp}_cbt_2nd2.png"))
            pg.close()
            ctx.close()
        b.close()
    httpd.shutdown()

    with open(os.path.join(a.out, "report.json"), "w", encoding="utf-8") as f:
        json.dump({"report": report, "problems": problems}, f, ensure_ascii=False, indent=1)
    for r in report:
        st = r.get("state") or {}
        pn = st.get("panel") or {}
        if r.get("hub"):
            hb = r["hub"]
            print(f"{r['label']:28} tiles={hb['tiles']} open={hb['openHref']} yearChips={hb['yearChips']} "
                  f"stageChips={hb['stageChips']} certsTop={hb['certsTop']} tilesInFirstScreen={hb['tilesInFirstScreen']} docH={hb['docH']}")
            continue
        print(f"{r['label']:28} console={r['console']} pageerr={r['pageerror']} http={r['http4xx5xx']} "
              f"overflowX={r['overflowX']} overlap={len(r['overlaps'])} clip={len(r['clipped'])} "
              f"panel={pn.get('year')}-{pn.get('stage')} rows={pn.get('rows')}")
    print(json.dumps({"checked": len(report), "problems": problems}, ensure_ascii=False, indent=1))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
