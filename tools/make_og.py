#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""기출이음 OG 이미지(1200×630) 생성. python3 tools/make_og.py"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "img", "og.png")
FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
MINT = (143, 240, 226)
MINT_SOFT = (255, 255, 255, 90)


def font(size):
    return ImageFont.truetype(FONT, size)


def gradient():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    top, bottom = (8, 58, 54), (13, 112, 104)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    # 왼쪽 위 은은한 빛
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-260, -340, 720, 380], fill=70)
    white = Image.new("RGB", (W, H), (255, 255, 255))
    img = Image.composite(white, img, glow.point(lambda v: int(v * 0.16)))
    return img


def rounded(d, box, r, fill):
    d.rounded_rectangle(box, radius=r, fill=fill)


def mark(img, x, y, size):
    """로고 심볼: 타일 안 아치 + 체크 (헤더 SVG와 같은 모양)"""
    s = size / 32.0
    o = size  # 여유
    layer = Image.new("RGBA", (size * 3, size * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([o, o, o + 32 * s, o + 32 * s], radius=9 * s, fill=(255, 255, 255, 255))
    d.rectangle([o + 8.6 * s, o + 15 * s, o + 23.4 * s, o + 23.4 * s], fill=(11, 122, 113, 255))
    d.pieslice([o + 8.6 * s, o + 7.6 * s, o + 23.4 * s, o + 22.4 * s], 180, 360, fill=(11, 122, 113, 255))
    d.line([(o + 12.4 * s, o + 18.2 * s), (o + 15.0 * s, o + 20.7 * s), (o + 19.8 * s, o + 15.8 * s)],
           fill=(255, 255, 255, 255), width=max(2, int(2.45 * s)), joint="curve")
    img.alpha_composite(layer, (x - o, y - o))


def main():
    img = gradient().convert("RGBA")
    d = ImageDraw.Draw(img)

    # 상단: 심볼 + 워드마크
    mark(img, 76, 74, 74)
    f_word = font(44)
    wx = 76 + 74 + 18
    d.text((wx, 86), "기출", font=f_word, fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(255, 255, 255, 255))
    w1 = d.textlength("기출", font=f_word) + 2
    d.text((wx + w1, 86), "이음", font=f_word, fill=MINT + (255,), stroke_width=2, stroke_fill=MINT + (255,))
    w2 = d.textlength("이음", font=f_word) + 4
    d.line([(wx + w1, 146), (wx + w1 + w2, 146)], fill=(143, 240, 226, 110), width=4)

    # 헤드라인
    f_h = font(84)
    d.text((76, 214), "공인중개사 1차 기출문제", font=f_h, fill=(255, 255, 255, 255),
           stroke_width=2, stroke_fill=(255, 255, 255, 255))
    f_s = font(50)
    d.text((76, 340), "제35·36·37회 240문항", font=f_s, fill=(214, 244, 238, 255), stroke_width=1,
           stroke_fill=(214, 244, 238, 255))

    # 구분선 + 특징
    d.line([(78, 440), (420, 440)], fill=(255, 255, 255, 80), width=2)
    f_f = font(31)
    d.text((76, 476), "문제 · 정답 · 문항별 해설 · 선지별 검토", font=f_f, fill=(226, 247, 243, 255))
    f_g = font(27)
    d.text((76, 536), "실전 CBT 100분 · OMR 자동채점 · 오답노트", font=f_g, fill=(198, 236, 229, 210))

    d.text((1124, 560), "prize7777777.github.io/Prize", font=font(24), fill=(255, 255, 255, 130), anchor="rs")

    img.convert("RGB").save(OUT, "PNG", optimize=True)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
