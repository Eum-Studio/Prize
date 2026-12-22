#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""기출이음 공통 OG 이미지(1200×630) 생성.

2026-12-22 — 모든 자격증을 포괄하는 공통 썸네일로 교체.
  · 이전 이미지의 '공인중개사 1차 기출문제 · 제35·36·37회 240문항' 문구 제거
  · '국가자격 기출문제 CBT' + '공인중개사 · 주택관리사 · 감정평가사 외 다수'
  · 도메인 eum-studio.github.io/Prize, 브랜드 컬러·Pretendard 폰트 유지
실행: python3 tools/make_og.py
출력: assets/img/og.png
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1200, 630
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "assets", "img", "og.png")
FONT_DIR = os.path.join(BASE, "tools", "fonts")

# 브랜드 토큰(assets/css/site.css와 같은 계열)
TEAL_TOP = (8, 58, 54)
TEAL_BOTTOM = (13, 112, 104)
MINT = (143, 240, 226)
INK_WHITE = (255, 255, 255)
TEXT_SOFT = (214, 244, 238)
TEXT_DIM = (198, 236, 229)

SITE_URL = "eum-studio.github.io/Prize"
HEADLINE = "국가자격 기출문제 CBT"
CERTS = ("공인중개사", "주택관리사", "감정평가사")
CERT_TAIL = "외 다수"
BADGE = "전문자격 28종 · 기술자격 4종"
LINE1 = "문제 · 정답 · 문항별 해설 · 선지별 검토"
LINE2 = "실전 CBT · 자동 채점 · 오답노트 · 무료"


def font(weight, size):
    """Pretendard 폰트(tools/fonts)를 불러온다. weight: ExtraBold | Bold | Medium"""
    path = os.path.join(FONT_DIR, f"Pretendard-{weight}.otf")
    return ImageFont.truetype(path, size)


def gradient():
    """짙은 청록 세로 그라데이션 + 은은한 빛(왼쪽 위 흰빛, 오른쪽 아래 민트빛)."""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(TEAL_TOP[i] + (TEAL_BOTTOM[i] - TEAL_TOP[i]) * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    img = img.convert("RGBA")

    # 왼쪽 위 은은한 흰빛 (이전 이미지와 같은 결)
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse([-260, -340, 720, 380], fill=70)
    white = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    img = Image.composite(white, img, glow.point(lambda v: int(v * 0.16)))

    # 오른쪽 아래 민트빛 (카드에 은은한 입체감)
    glow2 = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow2).ellipse([760, 330, 1460, 850], fill=90)
    mint = Image.new("RGBA", (W, H), MINT + (255,))
    img = Image.composite(mint, img, glow2.point(lambda v: int(v * 0.10)))

    # 아주 옅은 대각선 광택 한 줄
    sheen = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sheen).polygon([(760, 0), (930, 0), (480, H), (310, H)],
                                  fill=(255, 255, 255, 8))
    img = Image.alpha_composite(img, sheen.filter(ImageFilter.GaussianBlur(2)))
    return img


def mark(img, x, y, size):
    """로고 심볼: 흰 타일 안에 청록 아치 + 체크 (헤더 SVG와 같은 모양)."""
    s = size / 32.0
    o = size  # 여유
    layer = Image.new("RGBA", (size * 3, size * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([o, o, o + 32 * s, o + 32 * s], radius=9 * s, fill=(255, 255, 255, 255))
    d.rectangle([o + 8.6 * s, o + 15 * s, o + 23.4 * s, o + 23.4 * s], fill=(11, 122, 113, 255))
    d.pieslice([o + 8.6 * s, o + 7.6 * s, o + 23.4 * s, o + 22.4 * s], 180, 360,
               fill=(11, 122, 113, 255))
    d.line([(o + 12.4 * s, o + 18.2 * s), (o + 15.0 * s, o + 20.7 * s),
            (o + 19.8 * s, o + 15.8 * s)],
           fill=(255, 255, 255, 255), width=max(2, int(2.45 * s)), joint="curve")
    img.alpha_composite(layer, (x - o, y - o))


def text_w(d, s, f):
    b = d.textbbox((0, 0), s, font=f, anchor="ls")
    return b[2] - b[0]


def main():
    img = gradient()
    d = ImageDraw.Draw(img)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    LEFT = 76
    RIGHT = W - 76

    # ── 상단: 심볼 + 워드마크 ──────────────────────────────
    mark(img, LEFT, 56, 68)
    f_word = font("ExtraBold", 42)
    wx = LEFT + 68 + 18
    wy = 90  # 가운데 정렬 기준선
    d.text((wx, wy), "기출", font=f_word, fill=INK_WHITE, anchor="lm")
    w1 = text_w(d, "기출", f_word)
    d.text((wx + w1 + 2, wy), "이음", font=f_word, fill=MINT, anchor="lm")
    w2 = text_w(d, "이음", f_word)
    ux0, ux1 = wx + w1 + 2, wx + w1 + 2 + w2
    od.line([(ux0, wy + 27), (ux1, wy + 27)], fill=MINT + (150,), width=4)

    # 오른쪽 위: 전문자격·기술자격 수 배지 (유리 카드 느낌)
    f_badge = font("Medium", 24)
    bw = int(d.textlength("전문자격 28종 · 기술자격 4종", font=f_badge))
    pad_x, bh = 20, 46
    bx1 = RIGHT
    bx0 = bx1 - bw - pad_x * 2
    by0 = wy - bh // 2
    od.rounded_rectangle([bx0, by0, bx1, by0 + bh], radius=bh // 2,
                         fill=(255, 255, 255, 24),
                         outline=(143, 240, 226, 130), width=2)
    img.alpha_composite(overlay)
    d = ImageDraw.Draw(img)
    d.text(((bx0 + bx1) // 2, wy), BADGE, font=f_badge, fill=TEXT_SOFT, anchor="mm")

    # ── 헤드라인: 국가자격 기출문제 CBT ───────────────────
    f_h = font("ExtraBold", 92)
    d.text((LEFT, 268), HEADLINE, font=f_h, fill=INK_WHITE, anchor="ls")

    # ── 자격증 칩: 공인중개사 · 주택관리사 · 감정평가사 · 외 다수 ──
    f_chip = font("Bold", 38)
    chip_h = 64
    chip_y = 322
    gap = 12
    cx = LEFT
    for name in CERTS + (CERT_TAIL,):
        tw = int(d.textlength(name, font=f_chip))
        cw = tw + 46
        is_tail = (name == CERT_TAIL)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.rounded_rectangle([cx, chip_y, cx + cw, chip_y + chip_h], radius=18,
                             fill=(255, 255, 255, 20 if not is_tail else 10),
                             outline=(143, 240, 226, 165 if not is_tail else 100), width=2)
        img.alpha_composite(layer)
        d = ImageDraw.Draw(img)
        d.text((cx + cw // 2, chip_y + chip_h // 2 - 1), name, font=f_chip,
               fill=(255, 255, 255, 255) if not is_tail else MINT, anchor="mm")
        cx += cw + gap

    # ── 구분선 ────────────────────────────────────────────
    od = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od_d = ImageDraw.Draw(od)
    od_d.line([(LEFT + 2, 432), (LEFT + 420, 432)], fill=(255, 255, 255, 86), width=2)
    img.alpha_composite(od)
    d = ImageDraw.Draw(img)

    # ── 특징 두 줄 ─────────────────────────────────────────
    d.text((LEFT, 486), LINE1, font=font("Medium", 30), fill=TEXT_SOFT, anchor="ls")
    d.text((LEFT, 536), LINE2, font=font("Medium", 25), fill=TEXT_DIM, anchor="ls")

    # ── 주소 ──────────────────────────────────────────────
    d.text((RIGHT, 572), SITE_URL, font=font("Medium", 24),
           fill=(178, 214, 208), anchor="rs")

    img.convert("RGB").save(OUT, "PNG", optimize=True)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
