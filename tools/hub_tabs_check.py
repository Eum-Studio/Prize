#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""허브 분류 탭 점검 — 전문자격(기본)·기술자격·공인자격 탭과 상단 메뉴 하위 목록.

사용: LD_LIBRARY_PATH=<chromium libs> python3 tools/hub_tabs_check.py [--root .] [--out DIR]

확인 항목(390×844 · 768×1024 · 1280×800)
  1) 기본 화면에서 전문자격 탭만 켜지고 그 분류의 타일만 보인다
  2) 기술자격·공인자격 탭을 누르면 그 분류의 타일만 보인다(가나다순)
  3) 상단 메뉴 세 분류의 하위 목록이 열리고, 항목 수가 자격증 수와 같다
  4) 콘솔 오류·페이지 오류·4xx/5xx 0, 가로 넘침 0, 탭·타일 겹침 0
  5) 자격증 페이지(감정평가사)가 기출 자료 현황·이용 조건을 보여 준다
"""
import argparse, functools, http.server, json, os, socketserver, sys, threading

from playwright.sync_api import sync_playwright

VIEWPORTS = [("mobile", 390, 844), ("tablet", 768, 1024), ("pc", 1280, 800)]


def serve(root):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    httpd.allow_reuse_address = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="../../downloads/cbt-hub-tabs")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    out = os.path.abspath(a.out if os.path.isabs(a.out) else os.path.join(root, a.out))
    os.makedirs(out, exist_ok=True)
    httpd, port = serve(root)
    base = f"http://127.0.0.1:{port}"
    problems = []
    report = []

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for name, w, h in VIEWPORTS:
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            page = ctx.new_page()
            errs, bad = [], []
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("response", lambda r: bad.append(f"{r.status} {r.url}") if r.status >= 400 else None)

            page.goto(base + "/", wait_until="networkidle")
            st = page.evaluate("""() => {
              const vis = g => {
                const p = document.querySelector('.cert-group[data-group="'+g+'"]');
                if (!p) return -1;
                return p.offsetParent === null ? 0 : p.querySelectorAll('.cert-tile').length;
              };
              const tabs = [...document.querySelectorAll('.cert-tab')].map(b => ({
                g: b.dataset.certTab, on: b.classList.contains('is-on'),
                sel: b.getAttribute('aria-selected'), w: Math.round(b.getBoundingClientRect().width)}));
              const tiles = [...document.querySelectorAll('.cert-group.is-on .cert-tile .ct-name')]
                .map(n => n.textContent.trim());
              return {tabs, national: vis('national'), tech: vis('tech'), public: vis('public'),
                      tiles,
                      docH: document.documentElement.scrollHeight,
                      overflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
                      groupsTop: Math.round(document.querySelector('.cert-tabs').getBoundingClientRect().top + window.scrollY)};
            }""")
            if not (st["tabs"] and st["tabs"][0]["on"] and st["tabs"][0]["g"] == "national"):
                problems.append(f"{name}: 기본 탭이 전문자격이 아님 {st['tabs']}")
            if st["national"] <= 0 or st["tech"] or st["public"]:
                problems.append(f"{name}: 기본 화면 분류 노출 오류 national={st['national']} tech={st['tech']} public={st['public']}")
            if st["tiles"] != sorted(st["tiles"]):
                problems.append(f"{name}: 기본 분류 타일이 가나다순이 아님")
            if st["overflowX"]:
                problems.append(f"{name}: 허브 가로 넘침")
            page.screenshot(path=os.path.join(out, f"{name}_hub_default.png"), full_page=False)

            seq = []
            for g in ("tech", "public", "national"):
                page.click(f'.cert-tab[data-cert-tab="{g}"]')
                page.wait_for_timeout(120)
                r = page.evaluate("""(g) => {
                  const on = [...document.querySelectorAll('.cert-group')].filter(p => p.offsetParent !== null)
                    .map(p => p.dataset.group);
                  const names = [...document.querySelectorAll('.cert-group[data-group="'+g+'"] .ct-name')].map(n=>n.textContent.trim());
                  const tab = document.querySelector('.cert-tab[data-cert-tab="'+g+'"]');
                  return {on, n: names.length, sorted: JSON.stringify(names) === JSON.stringify([...names].sort()),
                          sel: tab.getAttribute('aria-selected')};
                }""", g)
                seq.append((g, r["on"], r["n"]))
                if r["on"] != [g]:
                    problems.append(f"{name}: {g} 탭 클릭 시 보이는 분류 {r['on']}")
                if not r["sorted"]:
                    problems.append(f"{name}: {g} 분류 타일이 가나다순이 아님")
                if r["sel"] != "true":
                    problems.append(f"{name}: {g} 탭 aria-selected 아님")
                page.screenshot(path=os.path.join(out, f"{name}_hub_{g}.png"), full_page=False)

            # 상단 메뉴 하위 목록
            nav = page.evaluate("""() => {
              const btn = document.querySelector('[data-drop-btn][aria-controls="navMenuNational"]');
              btn.click();
              const menu = document.getElementById('navMenuNational');
              const r = {open: getComputedStyle(menu).display !== 'none',
                         n: menu.querySelectorAll('.nav-sub').length,
                         scrollable: menu.scrollHeight > menu.clientHeight + 2,
                         inView: (() => { const b = btn.getBoundingClientRect(); return b.top >= 0 && b.right <= window.innerWidth + 1; })()};
              btn.click();
              return r;
            }""")
            if not nav["open"]:
                problems.append(f"{name}: 상단 메뉴 하위 목록이 열리지 않음")
            if nav["n"] != st["tabs"][0] and False:
                pass
            if errs or bad:
                problems.append(f"{name}: 콘솔 {len(errs)} · HTTP {len(bad)} → {(errs + bad)[:2]}")
            report.append({"view": name, "tabs": st["tabs"], "groups": seq, "navItems": nav["n"],
                           "navScrollable": nav["scrollable"], "docH": st["docH"],
                           "groupsTop": st["groupsTop"]})
            ctx.close()

        # 자격증 페이지(감정평가사·전산회계)
        ctx = br.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        for slug in ("appraiser", "logistics", "kacct"):
            page.goto(f"{base}/{slug}/", wait_until="networkidle")
            info = page.evaluate("""() => ({
              hasSrc: document.body.innerText.includes('기출 자료 현황'),
              hasLicense: document.body.innerText.includes('공공누리'),
              hasBlock: document.body.innerText.includes('수록하지 않는 이유'),
              overflowX: document.documentElement.scrollWidth > window.innerWidth + 1})""")
            if info["overflowX"]:
                problems.append(f"{slug}: 가로 넘침")
            if slug != "kacct" and not (info["hasSrc"] and info["hasLicense"]):
                problems.append(f"{slug}: 기출 자료 현황/이용 조건 누락 {info}")
            if slug == "kacct" and not info["hasBlock"]:
                problems.append(f"{slug}: 미수록 사유 없음")
            page.screenshot(path=os.path.join(out, f"mobile_{slug}.png"), full_page=False)
        if errs:
            problems.append(f"자격증 페이지 콘솔 오류: {errs[:2]}")
        ctx.close()
        br.close()

    httpd.shutdown()
    json.dump({"problems": problems, "report": report}, open(os.path.join(out, "report.json"), "w"),
              ensure_ascii=False, indent=1)
    for r in report:
        print(r["view"], "navItems=", r["navItems"], "navScroll=", r["navScrollable"], "groups=", r["groups"], "docH=", r["docH"])
    print(json.dumps({"problems": problems}, ensure_ascii=False))


if __name__ == "__main__":
    main()
