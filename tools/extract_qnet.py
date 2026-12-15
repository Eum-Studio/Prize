#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Q-Net 시험문제지 PDF → 줄 단위 텍스트 덤프 (전사 보조용)

문제지 PDF는 글자 사이 공백 문자를 담지 않는 경우가 많다. 이 스크립트는
  (1) 글자 좌표 간격이 폰트 크기의 0.33배를 넘으면 공백으로 복원하고,
  (2) 2단 조판을 열(column) 단위로 나눠 위→아래 순서로 줄을 합친다.
사용법: python3 tools/extract_qnet.py <pdf> [--pages 7-12] [--out dump.txt]
"""
import sys
import fitz  # PyMuPDF


def line_text(line):
    chars = []
    for span in line["spans"]:
        size = span["size"] or 10
        for ch in span["chars"]:
            chars.append((ch["bbox"][0], ch["bbox"][2], ch["c"], size))
    if not chars:
        return ""
    chars.sort()
    out, prev_x1, prev_size = [], None, chars[0][3]
    for x0, x1, c, size in chars:
        if prev_x1 is not None and (x0 - prev_x1) > prev_size * 0.33:
            out.append(" ")
        out.append(c)
        prev_x1, prev_size = x1, size
    return "".join(out).strip()


def page_lines(page):
    """(열, y, x, 텍스트) 목록. 2단 조판은 페이지 폭의 중앙을 기준으로 나눈다."""
    width = page.rect.width
    mid = width / 2
    items = []
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            txt = line_text(line)
            if not txt:
                continue
            bbox = line["bbox"]
            col = 0 if (bbox[0] + bbox[2]) / 2 < mid + 8 else 1
            items.append((col, round(bbox[1], 1), round(bbox[0], 1), txt))
    # 머리말(가로 전체를 차지하는 줄)은 열 판단이 어려우므로 y가 가장 위인 줄은 그대로 둔다
    items.sort(key=lambda t: (t[0], t[1], t[2]))
    return items


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    pdf = args[0]
    pages = None
    out_path = None
    if "--pages" in args:
        spec = args[args.index("--pages") + 1]
        a, _, b = spec.partition("-")
        pages = (int(a), int(b or a))
    if "--out" in args:
        out_path = args[args.index("--out") + 1]

    doc = fitz.open(pdf)
    chunks = []
    for i, page in enumerate(doc, start=1):
        if pages and not (pages[0] <= i <= pages[1]):
            continue
        chunks.append(f"===== PAGE {i} =====")
        cur_col = None
        for col, _y, _x, txt in page_lines(page):
            if col != cur_col:
                chunks.append(f"--- COLUMN {col + 1} ---")
                cur_col = col
            chunks.append(txt)
    text = "\n".join(chunks) + "\n"
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(text)
        print("wrote", out_path, len(text), "chars")
    else:
        print(text)


if __name__ == "__main__":
    main()
