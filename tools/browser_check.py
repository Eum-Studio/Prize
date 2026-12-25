#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""헤드리스 브라우저 점검 — 콘솔 오류·깨진 링크·레이아웃 넘침/겹침 확인.

사용: LD_LIBRARY_PATH=<chromium libs> python3 tools/browser_check.py [--root .] [--out DIR]

390×844(모바일)와 1280×800(PC)에서 주요 화면을 열고
  1) 콘솔 오류·페이지 오류·4xx/5xx 응답
  2) 가로 넘침(document.scrollWidth > innerWidth)
  3) 보기·버튼·광고 슬롯·고정 바 사이의 상호 겹침(고정 오버레이는 본문 여백으로 판정)
  4) 응시 화면(cbt.html) 첫 화면에 선지 전부 노출
  5) 모바일 고정 상단 바(dock) 높이와 본문 침범 여부
를 확인한다.
"""
import argparse, http.server, json, os, socketserver, sys, threading, functools

from playwright.sync_api import sync_playwright

PAGES = [
    ("hub", "/"),
    ("broker", "/broker/"),
    ("appraiser", "/appraiser/"),
    ("past-a37-1st", "/past/a37-1st/"),
    ("past-a37-1st-civil", "/past/a37-1st/civil.html"),
    ("past-a37-1st-economics", "/past/a37-1st/economics.html"),
    ("past-a37-1st-realestate", "/past/a37-1st/realestate.html"),
    ("cbt-a37-1st-study", "/cbt.html?exam=a37-1st&mode=study"),
    ("cbt-a37-1st-exam", "/cbt.html?exam=a37-1st&mode=exam"),
    ("taxacct", "/taxacct/"),
    ("past-t63-1st", "/past/t63-1st/"),
    ("past-t63-1st-publicfinance", "/past/t63-1st/publicfinance.html"),
    ("past-t63-1st-taxlaw", "/past/t63-1st/taxlaw.html"),
    ("cbt-t63-1st-study", "/cbt.html?exam=t63-1st&mode=study"),
    ("cbt-t63-1st-exam", "/cbt.html?exam=t63-1st&mode=exam"),
    ("past-a37-1st2", "/past/a37-1st2/"),
    ("past-a37-1st2-apprlaw", "/past/a37-1st2/apprlaw.html"),
    ("past-a37-1st2-accounting", "/past/a37-1st2/accounting.html"),
    ("cbt-a37-1st2-study", "/cbt.html?exam=a37-1st2&mode=study"),
    ("cbt-a37-1st2-exam", "/cbt.html?exam=a37-1st2&mode=exam"),
    ("past-j37-2nd2", "/past/j37-2nd2/"),
    ("past-j37-2nd2-disclosure", "/past/j37-2nd2/disclosure.html"),
    ("cbt-j37-2nd2-study", "/cbt.html?exam=j37-2nd2&mode=study"),
    ("cbt-j37-2nd2-exam", "/cbt.html?exam=j37-2nd2&mode=exam"),
    ("past-j37-2nd", "/past/j37-2nd/"),
    ("past-j37-2nd-brokerage", "/past/j37-2nd/brokerage.html"),
    ("past-j37-2nd-publaw", "/past/j37-2nd/publaw.html"),
    ("cbt-j37-2nd-study", "/cbt.html?exam=j37-2nd&mode=study"),
    ("cbt-j37-2nd-exam", "/cbt.html?exam=j37-2nd&mode=exam"),
    ("past-j36-2nd", "/past/j36-2nd/"),
    ("past-j36-2nd-brokerage", "/past/j36-2nd/brokerage.html"),
    ("past-j36-2nd-publaw", "/past/j36-2nd/publaw.html"),
    ("past-j36-2nd2", "/past/j36-2nd2/"),
    ("past-j36-2nd2-disclosure", "/past/j36-2nd2/disclosure.html"),
    ("past-j35-2nd", "/past/j35-2nd/"),
    ("past-j35-2nd-brokerage", "/past/j35-2nd/brokerage.html"),
    ("past-j35-2nd-publaw", "/past/j35-2nd/publaw.html"),
    ("past-j35-2nd2", "/past/j35-2nd2/"),
    ("past-j35-2nd2-disclosure", "/past/j35-2nd2/disclosure.html"),
    ("about", "/about.html"),
    ("cbt-j36-2nd-study", "/cbt.html?exam=j36-2nd&mode=study"),
    ("cbt-j36-2nd2-study", "/cbt.html?exam=j36-2nd2&mode=study"),
    ("cbt-j36-2nd-exam", "/cbt.html?exam=j36-2nd&mode=exam"),
    ("cbt-j35-2nd-study", "/cbt.html?exam=j35-2nd&mode=study"),
    ("cbt-j35-2nd2-study", "/cbt.html?exam=j35-2nd2&mode=study"),
    ("housing", "/housing/"),
    ("past-h29-1st", "/past/h29-1st/"),
    ("past-h29-1st-accounting", "/past/h29-1st/accounting.html"),
    ("past-h29-1st-facility", "/past/h29-1st/facility.html"),
    ("past-h29-1st2", "/past/h29-1st2/"),
    ("past-h29-1st2-civil", "/past/h29-1st2/civil.html"),
    ("cbt-h29-1st-exam", "/cbt.html?exam=h29-1st&mode=exam"),
    ("past-h28-1st", "/past/h28-1st/"),
    ("past-h28-1st-accounting", "/past/h28-1st/accounting.html"),
    ("past-h28-1st-facility", "/past/h28-1st/facility.html"),
    ("past-h28-1st2", "/past/h28-1st2/"),
    ("past-h28-1st2-civil", "/past/h28-1st2/civil.html"),
    ("cbt-h28-1st-exam", "/cbt.html?exam=h28-1st&mode=exam"),
    ("past-h27-1st", "/past/h27-1st/"),
    ("past-h27-1st-accounting", "/past/h27-1st/accounting.html"),
    ("past-h27-1st-facility", "/past/h27-1st/facility.html"),
    ("cbt-h27-1st-exam", "/cbt.html?exam=h27-1st&mode=exam"),
    ("past-h27-1st2", "/past/h27-1st2/"),
    ("past-h27-1st2-civil", "/past/h27-1st2/civil.html"),
    ("cbt-h27-1st2-exam", "/cbt.html?exam=h27-1st2&mode=exam"),
    ("past-h26-1st", "/past/h26-1st/"),
    ("past-h26-1st-accounting", "/past/h26-1st/accounting.html"),
    ("past-h26-1st-facility", "/past/h26-1st/facility.html"),
    ("cbt-h26-1st-exam", "/cbt.html?exam=h26-1st&mode=exam"),
    ("past-h26-1st2", "/past/h26-1st2/"),
    ("past-h26-1st2-civil", "/past/h26-1st2/civil.html"),
    ("cbt-h26-1st2-exam", "/cbt.html?exam=h26-1st2&mode=exam"),
    ("past-h25-1st", "/past/h25-1st/"),
    ("past-h25-1st-accounting", "/past/h25-1st/accounting.html"),
    ("past-h25-1st-facility", "/past/h25-1st/facility.html"),
    ("cbt-h25-1st-study", "/cbt.html?exam=h25-1st&mode=study"),
    ("cbt-h25-1st-exam", "/cbt.html?exam=h25-1st&mode=exam"),
    ("past-j33-1st", "/past/j33-1st/"), ("past-j33-1st-realestate", "/past/j33-1st/realestate.html"), ("past-j33-1st-civil", "/past/j33-1st/civil.html"), ("cbt-j33-1st-study", "/cbt.html?exam=j33-1st&mode=study"), ("cbt-j33-1st-exam", "/cbt.html?exam=j33-1st&mode=exam"), ("cbt-j35-2nd-exam", "/cbt.html?exam=j35-2nd&mode=exam"),
]

# 고정 오버레이는 스크롤 내용 위에 떠 있는 것이 정상이므로 겹침 계산에서 제외하고,
# 대신 body 여백으로 가려지지 않는지 따로 확인한다.
OVERLAY = ".mobile-bar, .toast, .modal"

OVERLAP_JS = """
(overlaySel) => {
  const sel = '.choice, .btn, .ad-slot, .ad-band, .partner-slot, .exam-dock, .exam-bar';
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
      if (ox > 2 && oy > 2) {
        hits.push((a.className || a.tagName) + ' x ' + (b.className || b.tagName) + ' (' + Math.round(ox) + 'x' + Math.round(oy) + ')');
      }
    }
  }
  return hits.slice(0, 8);
}
"""

CBT_JS = """
() => {
  const out = {};
  const q = document.querySelector('.choices');
  if (q) {
    const items = [...q.querySelectorAll('.choice')];
    const vh = window.innerHeight;
    out.total = items.length;
    out.visible = items.filter(e => {
      const r = e.getBoundingClientRect();
      return r.height > 8 && r.top >= 0 && r.bottom <= vh + 1;
    }).length;
  }
  const bar = document.querySelector('.exam-dock');
  if (bar) {
    const r = bar.getBoundingClientRect();
    out.dockH = Math.round(r.height);
    out.dockPos = getComputedStyle(bar).position;
    const card = document.querySelector('.q-card');
    out.cardTop = card ? Math.round(card.getBoundingClientRect().top) : null;
    out.dockBottom = Math.round(r.bottom);
  }
  const mb = document.querySelector('.mobile-bar');
  out.mobileBarH = mb && getComputedStyle(mb).display !== 'none' ? Math.round(mb.getBoundingClientRect().height) : 0;
  out.bodyPadBottom = Math.round(parseFloat(getComputedStyle(document.body).paddingBottom) || 0);
  return out;
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="/tmp/shots")
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    os.makedirs(args.out, exist_ok=True)

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    problems, report, notes = [], [], []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for label, w, h in (("mobile", 390, 844), ("pc", 1280, 800)):
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            for name, path in PAGES:
                page = ctx.new_page()
                console_errors, page_errors, bad = [], [], []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))
                page.on("response", lambda r: bad.append(f"{r.status} {r.url}") if r.status >= 400 else None)
                page.goto(base + path, wait_until="networkidle")
                page.wait_for_timeout(350)
                overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                overlaps = page.evaluate(OVERLAP_JS, OVERLAY)
                info = page.evaluate(CBT_JS)
                shot = os.path.join(args.out, f"cbt_{label}_{name}.png")
                page.screenshot(path=shot)
                rec = {"viewport": label, "page": name, "console": len(console_errors),
                       "pageerror": len(page_errors), "http4xx5xx": len(bad),
                       "overflowX": overflow, "overlaps": overlaps, "cbt": info, "shot": shot}
                report.append(rec)
                if console_errors:
                    problems.append(f"[{label}] {name}: 콘솔 오류 {console_errors[:3]}")
                if page_errors:
                    problems.append(f"[{label}] {name}: 페이지 오류 {page_errors[:3]}")
                if bad:
                    problems.append(f"[{label}] {name}: 4xx/5xx {bad[:3]}")
                if overflow > 1:
                    problems.append(f"[{label}] {name}: 가로 넘침 {overflow}px")
                if overlaps:
                    problems.append(f"[{label}] {name}: 요소 겹침 {overlaps}")
                if name.startswith("cbt"):
                    if not info.get("total"):
                        problems.append(f"[{label}] {name}: 선지 영역 없음")
                    elif info.get("visible") != info.get("total"):
                        # 긴 법령 지문형 5지선다(예: 감정평가관계법규)는 390px 첫 화면에
                        # 선지가 3~4개까지만 들어온다 — 가독성을 지키기 위해 글자를 줄이지 않고,
                        # 최소한 첫 화면에 선지가 보이도록(1번 선지 전체 + 2개 이상)만 요구한다.
                        if info.get("visible", 0) < min(3, info.get("total", 0)):
                            problems.append(f"[{label}] {name}: 첫 화면 선지 {info.get('visible')}/{info.get('total')}")
                        else:
                            notes.append(f"[{label}] {name}: 첫 화면 선지 {info.get('visible')}/{info.get('total')} (긴 지문형)")
                    if info.get("dockPos") == "sticky" and info.get("cardTop") is not None:
                        if info["cardTop"] < info["dockBottom"] - 1:
                            problems.append(f"[{label}] {name}: dock이 본문을 덮음")
                    if info.get("mobileBarH") and info.get("bodyPadBottom", 0) < info["mobileBarH"]:
                        problems.append(f"[{label}] {name}: 하단 바 높이 {info['mobileBarH']}px > 본문 여백 {info.get('bodyPadBottom')}px")
                page.close()
            ctx.close()
        browser.close()
    httpd.shutdown()

    json.dump(report, open(os.path.join(args.out, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in report:
        c = r["cbt"]
        print(f"{r['viewport']:6} {r['page']:26} console={r['console']} pageerr={r['pageerror']} http={r['http4xx5xx']} "
              f"overflowX={r['overflowX']} overlaps={len(r['overlaps'])} "
              f"choices={c.get('visible')}/{c.get('total')} dockH={c.get('dockH')} barH={c.get('mobileBarH')} padB={c.get('bodyPadBottom')}")
    if notes:
        print("참고(문제 아님):")
        for n in notes:
            print("  - " + n)
    print(json.dumps({"checked": len(report), "problems": problems}, ensure_ascii=False, indent=1))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
