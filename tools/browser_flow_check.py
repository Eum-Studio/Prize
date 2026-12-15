#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""응시 흐름·태블릿 점검 — 채점 결과 화면, 머리 식히기 카드(?from=cbt), GA4 태그.

사용: LD_LIBRARY_PATH=<chromium libs> python3 tools/browser_flow_check.py [--root .] [--out DIR]
"""
import argparse, http.server, json, os, socketserver, sys, threading, functools

from playwright.sync_api import sync_playwright

GA_ID = "G-CE0N0MQ63E"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="/tmp/shots")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    os.makedirs(a.out, exist_ok=True)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    problems, out = [], {}
    with sync_playwright() as p:
        b = p.chromium.launch()

        # 1) 태블릿(768×1024) 주요 화면 — 넘침·겹침·오류
        ctx = b.new_context(viewport={"width": 768, "height": 1024})
        for name, path in (("hub", "/"), ("broker", "/broker/"), ("past-j35-2nd", "/past/j35-2nd/"),
                           ("past-j35-2nd2", "/past/j35-2nd2/"), ("cbt", "/cbt.html?exam=j35-2nd&mode=study")):
            pg = ctx.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto(base + path, wait_until="networkidle")
            pg.wait_for_timeout(300)
            overflow = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            vis = pg.evaluate("""() => { const q=document.querySelector('.choices'); if(!q) return null;
              const it=[...q.querySelectorAll('.choice')]; const vh=innerHeight;
              return [it.filter(e=>{const r=e.getBoundingClientRect(); return r.top>=0 && r.bottom<=vh+1;}).length, it.length]; }""")
            out.setdefault("tablet", []).append({"page": name, "overflowX": overflow, "console": len(errs), "choices": vis})
            if overflow > 1:
                problems.append(f"tablet {name}: 가로 넘침 {overflow}px")
            if errs:
                problems.append(f"tablet {name}: 콘솔 오류 {errs[:2]}")
            pg.screenshot(path=os.path.join(a.out, f"cbt_tablet_{name}.png"))
            pg.close()
        ctx.close()

        # 2) 실전 모드 40문항 응시 → 채점 결과 → 머리 식히기 카드
        for label, w, h in (("mobile", 390, 844), ("pc", 1280, 800)):
            ctx = b.new_context(viewport={"width": w, "height": h})
            pg = ctx.new_page()
            errs, bad = [], []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("response", lambda r: bad.append(r.url) if r.status >= 400 else None)
            pg.goto(base + "/cbt.html?exam=j35-2nd2&mode=exam&from=cbt", wait_until="networkidle")
            pg.wait_for_timeout(300)
            answered = pg.evaluate("""async () => {
              let n = 0;
              for (let i = 0; i < 40; i++) {
                const btn = document.querySelector('.choices .choice');
                if (!btn) break;
                btn.click(); n++;
                const next = [...document.querySelectorAll('.btn, .mobile-bar .btn')].find(b => /다음/.test(b.textContent || ''));
                if (next) { next.click(); }
                await new Promise(r => requestAnimationFrame(r));
              }
              return n;
            }""")
            pg.wait_for_timeout(400)
            # 제출 → 확인 모달 → 채점
            pg.evaluate("""() => { const b=[...document.querySelectorAll('#submitBtn, #mobileSubmit, .btn')].find(x=>/답안 제출|제출/.test(x.textContent||'') && x.offsetParent!==null); if(b) b.click(); }""")
            pg.wait_for_timeout(300)
            pg.evaluate("""() => { const ok=document.getElementById('modalOk'); if(ok && ok.offsetParent!==null) ok.click(); }""")
            pg.wait_for_timeout(600)
            state = pg.evaluate("""() => {
              const area = document.getElementById('questionArea');
              const hero = area ? area.querySelector('.result-hero') : null;
              const rest = area ? area.querySelector('.rest-card') : null;
              const games = area ? area.querySelector('#restGamesBtn') : null;
              return {result: !!hero, restCard: !!rest, gamesBtn: games ? games.getAttribute('href') : null,
                      points: hero ? (hero.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 80) : null};
            }""")
            out.setdefault("exam", []).append({"viewport": label, "answered": answered, **state,
                                               "console": len(errs), "http4xx5xx": len(bad)})
            if not state["result"]:
                problems.append(f"{label}: 채점 결과 화면 미표시")
            if not state["gamesBtn"] or "from=cbt" not in state["gamesBtn"]:
                problems.append(f"{label}: 머리 식히기 링크에 ?from=cbt 없음({state['gamesBtn']})")
            if errs:
                problems.append(f"{label}: 콘솔 오류 {errs[:2]}")
            if bad:
                problems.append(f"{label}: 4xx/5xx {bad[:2]}")
            pg.screenshot(path=os.path.join(a.out, f"cbt_result_{label}.png"), full_page=False)
            pg.close()
            ctx.close()

        # 3) GA4 태그 — 새 회차 페이지 전부
        ctx = b.new_context(viewport={"width": 1280, "height": 800})
        for name, path in (("j35-2nd index", "/past/j35-2nd/"), ("j35-2nd brokerage", "/past/j35-2nd/brokerage.html"),
                           ("j35-2nd publaw", "/past/j35-2nd/publaw.html"), ("j35-2nd2 index", "/past/j35-2nd2/"),
                           ("j35-2nd2 disclosure", "/past/j35-2nd2/disclosure.html"), ("cbt", "/cbt.html?exam=j35-2nd&mode=study")):
            pg = ctx.new_page()
            pg.goto(base + path, wait_until="domcontentloaded")
            html = pg.content()
            has_ga = GA_ID in html
            ads_slots = pg.evaluate("() => document.querySelectorAll('.ad-slot').length")
            partner = pg.evaluate("() => document.querySelectorAll('[data-partner]').length")
            out.setdefault("tags", []).append({"page": name, "ga4": has_ga, "adSlots": ads_slots, "partner": partner})
            if not has_ga:
                problems.append(f"{name}: GA4({GA_ID}) 없음")
            pg.close()
        ctx.close()
        b.close()
    httpd.shutdown()

    print(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps({"problems": problems}, ensure_ascii=False))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
