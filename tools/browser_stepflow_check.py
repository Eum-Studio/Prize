#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""순차 선택 흐름 점검 — ① 자격증 → ② 연도 → ③ 차수 → 1교시부터 과목.

사용: LD_LIBRARY_PATH=<chromium libs> python3 tools/browser_stepflow_check.py [--root .] [--out DIR]

확인 항목
  1) 390×844 · 768×1024 · 1280×800에서 허브·자격증 페이지·응시 화면을 연다
  2) 콘솔 오류 0 · 페이지 오류 0 · 4xx/5xx 0
  3) 가로 넘침 0 · 요소 겹침 0 · 단계 값 잘림 0
  4) 연도 → 차수를 실제로 눌러, 열린 패널의 교시가 1교시부터 오름차순인지 확인
  5) 2차가 없는 연도(2026·2025)를 고르면 ‘준비 중’ 안내가 나오고, 안내 버튼으로 수록 연도로 이동하는지 확인
  6) cbt.html 회차·교시 선택기와 과목 칩의 순서가 오름차순인지 확인
  7) 각 단계 화면을 스크린샷으로 남긴다
"""
import argparse, functools, http.server, json, os, re, socketserver, sys, threading

from playwright.sync_api import sync_playwright

CIRC = ["①", "②", "③", "④", "⑤"]
STAGE_ORDER = ["1-1", "2-1", "2-2"]
STAGE_LABEL = {"1-1": "1차 1교시", "2-1": "2차 1교시", "2-2": "2차 2교시"}
STAGE_ROW = {"1-1": "1교시", "2-1": "1교시", "2-2": "2교시"}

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
  const els = [...document.querySelectorAll('.fs-v, .fchip b, .sr-head h3, .sc-main b, .flow-step .fs-l')];
  for (const e of els) {
    if (!e.offsetParent) continue;
    if (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 2) {
      out.push((e.className || e.tagName) + ': ' + e.textContent.trim().slice(0, 18));
    }
  }
  return out.slice(0, 6);
}
"""

STATE_JS = """
() => {
  const root = document.querySelector('[data-flow]');
  if (!root) return null;
  const p = root.querySelector('.flow-panel.is-on');
  const val = k => { const e = root.querySelector('[data-val="' + k + '"]'); return e ? e.textContent.trim() : null; };
  const chip = n => { const e = root.querySelector(n); return e ? e.textContent.trim() : null; };
  const yearOn = root.querySelector('[data-year-chip].is-on');
  const stageOn = root.querySelector('[data-stage-chip].is-on');
  return {
    step: {cert: val('cert'), year: val('year'), stage: val('stage')},
    yearOn: yearOn ? yearOn.getAttribute('data-year') : null,
    stageOn: stageOn ? stageOn.getAttribute('data-stage') : null,
    stageSubs: [...root.querySelectorAll('[data-stage-chip] .fc-sub')].map(e => e.textContent.trim()),
    panel: p ? {
      year: p.getAttribute('data-year'),
      stage: p.getAttribute('data-stage'),
      missing: p.getAttribute('data-missing') === '1',
      rows: [...p.querySelectorAll('.stage-row')].map(r => r.getAttribute('data-stage-key')),
      heads: [...p.querySelectorAll('.sr-head h3')].map(e => e.textContent.trim()),
      subs: [...p.querySelectorAll('.subj-card b')].map(e => e.textContent.trim()),
      metas: [...p.querySelectorAll('.sc-meta')].map(e => e.textContent.trim()),
      hrefs: [...p.querySelectorAll('.subj-card .sc-main, .stage-row .btn-primary, .stage-row .btn-ghost')]
        .map(a => a.getAttribute('href')),
      text: p.textContent.replace(/\\s+/g, ' ').trim().slice(0, 120),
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
                st = audit(pg, f"{vp}/{name}/default", errs, perrs, bad)
                if st and st["panel"]["rows"] and st["panel"]["rows"] != sorted(
                        st["panel"]["rows"], key=STAGE_ORDER.index):
                    problems.append(f"{vp}/{name}: 첫 화면 교시 순서 {st['panel']['rows']}")
                pg.screenshot(path=os.path.join(a.out, f"{vp}_{name}_1-default.png"))

                # ② 연도 2024 클릭 → ③ 차수 2차 클릭
                pg.click('[data-year-chip][data-year="2024"]')
                pg.wait_for_timeout(150)
                pg.click('[data-stage-chip][data-stage="2"]')
                pg.wait_for_timeout(350)
                st = audit(pg, f"{vp}/{name}/2024-2", errs, perrs, bad)
                exp = expected_subjects(2024, 2)
                if st:
                    pn = st["panel"]
                    if pn["year"] != "2024" or pn["stage"] != "2":
                        problems.append(f"{vp}/{name}: 2024년 2차 선택 후 패널 {pn['year']}-{pn['stage']}")
                    if pn["rows"] != ["2-1", "2-2"]:
                        problems.append(f"{vp}/{name}: 2차 교시 순서 {pn['rows']}")
                    if pn["heads"] != ["2차 1교시", "2차 2교시"]:
                        problems.append(f"{vp}/{name}: 2차 교시 표시 {pn['heads']}")
                    if pn["subs"] != [x["name"] for x in exp]:
                        problems.append(f"{vp}/{name}: 과목 순서 {pn['subs']} != {[x['name'] for x in exp]}")
                    if pn["metas"] != [x["meta"] for x in exp]:
                        problems.append(f"{vp}/{name}: 과목 번호 표시 {pn['metas']}")
                    if not all(h for h in pn["hrefs"]):
                        problems.append(f"{vp}/{name}: 과목·교시 링크 누락")
                    if st["step"]["year"] != "2024년" or st["step"]["stage"] != "2차":
                        problems.append(f"{vp}/{name}: 단계 표시 {st['step']}")
                    if st["hash"] != "#pick-2024-2":
                        problems.append(f"{vp}/{name}: 주소 해시 {st['hash']}")
                pg.screenshot(path=os.path.join(a.out, f"{vp}_{name}_2-2024-2.png"))

                # 2026 → 2차(미수록) → 준비 중 안내 → 안내 버튼으로 이동
                pg.click('[data-year-chip][data-year="2026"]')
                pg.wait_for_timeout(150)
                pg.click('[data-stage-chip][data-stage="2"]')
                pg.wait_for_timeout(300)
                st = audit(pg, f"{vp}/{name}/2026-2-missing", errs, perrs, bad)
                if st and not st["panel"]["missing"]:
                    problems.append(f"{vp}/{name}: 2026년 2차인데 준비 중 안내가 없음")
                if st and "준비 중" not in st["panel"]["text"]:
                    problems.append(f"{vp}/{name}: 준비 중 문구 없음 → {st['panel']['text'][:40]}")
                pg.screenshot(path=os.path.join(a.out, f"{vp}_{name}_3-2026-2-ready.png"))
                alt = pg.query_selector(".flow-panel.is-on [data-pick]")
                if alt:
                    alt.click()
                    pg.wait_for_timeout(300)
                    st = audit(pg, f"{vp}/{name}/alt-jump", errs, perrs, bad)
                    if st and (st["panel"]["year"] == "2026" or st["panel"]["stage"] != "2"):
                        problems.append(f"{vp}/{name}: 안내 버튼 이동 실패 {st['panel']['year']}-{st['panel']['stage']}")
                else:
                    problems.append(f"{vp}/{name}: 준비 중 안내에 이동 버튼 없음")

                # 새로고침해도 선택이 유지되는지(해시)
                url = pg.url
                pg2, e2, p2, b2 = open_page(ctx, url.replace(base, ""))
                st = audit(pg2, f"{vp}/{name}/reload", e2, p2, b2)
                if st and (st["panel"]["year"] == "2026" or st["panel"]["stage"] != "2"):
                    problems.append(f"{vp}/{name}: 새로고침 후 선택 유지 실패")
                pg2.close()

                # 옛 링크(#stage-2-1) 호환
                pg3, e3, p3, b3 = open_page(ctx, path + "#stage-2-1")
                st = audit(pg3, f"{vp}/{name}/legacy-stage", e3, p3, b3)
                if st and not st["panel"]["missing"] and st["panel"]["stage"] != "2":
                    problems.append(f"{vp}/{name}: #stage-2-1 이동 실패")
                pg3.close()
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
        st = r["state"]
        pn = st["panel"] if st else {}
        print(f"{r['label']:28} console={r['console']} pageerr={r['pageerror']} http={r['http4xx5xx']} "
              f"overflowX={r['overflowX']} overlap={len(r['overlaps'])} clip={len(r['clipped'])} "
              f"panel={pn.get('year')}-{pn.get('stage')} rows={pn.get('rows')}")
    print(json.dumps({"checked": len(report), "problems": problems}, ensure_ascii=False, indent=1))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
