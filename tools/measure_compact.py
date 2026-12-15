#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""객체 간 여백 실측 — 허브(index.html)·자격증 페이지(broker/)의 주요 여백과 화면 길이를 잰다.

사용: LD_LIBRARY_PATH=<chromium libs> python3 tools/measure_compact.py --out ../../downloads/cbt-compact/before.json

390×844 · 768×1024 · 1280×800에서
  1) hero·section·flow·stage-row·card의 padding / margin / gap
  2) h1·lead·sec-sub의 글자 크기와 아래 여백
  3) 문서 전체 높이(한 화면에 얼마나 더 들어오는지)
를 기록한다. 값은 CSS 픽셀.
"""
import argparse, functools, http.server, json, os, socketserver, threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZES = [("mobile", 390, 844), ("tablet", 768, 1024), ("desktop", 1280, 800)]
PAGES = [("hub", "/"), ("broker", "/broker/")]

JS = r"""
() => {
  const px = (el, prop) => el ? parseFloat(getComputedStyle(el)[prop]) || 0 : null;
  const pick = (sel, props) => {
    const el = document.querySelector(sel);
    if (!el) return null;
    const o = {};
    props.forEach(p => o[p] = px(el, p));
    const r = el.getBoundingClientRect();
    o.h = Math.round(r.height);
    return o;
  };
  const gapOf = (sel) => { const el = document.querySelector(sel); return el ? getComputedStyle(el).rowGap : null; };
  const out = {
    docHeight: document.documentElement.scrollHeight,
    hero: pick('.hero', ['paddingTop', 'paddingBottom']),
    heroFirstSection: (() => {
      const el = document.querySelector('main section:nth-of-type(2)') || document.querySelector('main section');
      return el ? parseFloat(getComputedStyle(el).paddingTop) : null;
    })(),
    sectionPad: (() => {
      const els = [...document.querySelectorAll('main section')];
      const last = els[els.length - 1];
      return last ? parseFloat(getComputedStyle(last).paddingTop) : null;
    })(),
    h1: pick('h1', ['marginTop', 'marginBottom', 'fontSize']),
    lead: pick('.hero p.lead', ['marginBottom', 'fontSize']),
    heroCard: pick('.hero-card', ['paddingTop', 'paddingBottom']),
    stats: pick('.stats', ['marginTop', 'rowGap', 'columnGap']),
    secTitle: pick('.sec-title', ['marginBottom', 'fontSize']),
    secSub: pick('.sec-sub', ['marginBottom', 'fontSize']),
    cardsGap: gapOf('.cards'),
    card: pick('.card', ['paddingTop', 'paddingBottom']),
    flow: pick('.flow', ['paddingTop', 'paddingBottom']),
    flowStepsGap: gapOf('.flow-steps'),
    flowRow: pick('.flow-row', ['paddingTop', 'paddingBottom', 'marginTop']),
    flowChipsGap: gapOf('.flow-chips'),
    stageRow: pick('.stage-row', ['paddingTop', 'paddingBottom', 'marginBottom']),
    srSubjGap: gapOf('.sr-subj'),
    heroActions: pick('.hero-actions', ['rowGap', 'columnGap']),
    footer: pick('.site-footer', ['paddingTop', 'marginTop']),
    ctaTexts: [...document.querySelectorAll('main a.btn, main button.btn')].map(b => b.innerText.trim())
  };
  return out;
}
"""


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    httpd, port = serve()
    base = f"http://127.0.0.1:{port}"
    report = {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for tag, w, h in SIZES:
                for name, path in PAGES:
                    page = browser.new_page(viewport={"width": w, "height": h})
                    page.goto(base + path, wait_until="networkidle")
                    page.wait_for_timeout(250)
                    key = f"{name}-{tag}"
                    report[key] = page.evaluate(JS)
                    page.close()
            browser.close()
    finally:
        httpd.shutdown()
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    for key, v in report.items():
        print(key, "| 문서 높이", v["docHeight"], "| hero", v["hero"], "| section", v["heroFirstSection"],
              "| flow", v["flow"], "| stage", v["stageRow"])
    print("saved", out_path)


if __name__ == "__main__":
    main()
