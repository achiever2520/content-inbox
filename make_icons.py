"""콘텐츠 인박스 앱 아이콘 생성 (PIL). 실행: python3 make_icons.py"""
from PIL import Image, ImageDraw
import math, os

HERE = os.path.dirname(os.path.abspath(__file__))
S = 1024
SS = 3
BIG = S * SS

TOP = (26, 32, 46)      # #1A202E
BOT = (8, 10, 14)       # #080A0E
SPARK = (245, 165, 36)  # #F5A524


def bg(size):
    img = Image.new("RGB", (size, size))
    px = img.load()
    for y in range(size):
        for x in range(size):
            t = (x * 0.35 + y * 0.65) / (size - 1)
            px[x, y] = (
                round(TOP[0] + (BOT[0] - TOP[0]) * t),
                round(TOP[1] + (BOT[1] - TOP[1]) * t),
                round(TOP[2] + (BOT[2] - TOP[2]) * t),
            )
    return img


def bulb_layer(size, scale=1.0):
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    k = size / S * scale
    cx = size / 2
    cy = size / 2

    def P(x, y):
        return (cx + (x - S / 2) * k, cy + (y - S / 2) * k)

    def W(v):
        return v * k

    # 전구 머리 (원)
    hr = W(163)
    hx, hy = P(512, 440)
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=(255, 255, 255, 255))
    # 목
    d.rounded_rectangle([P(448, 552)[0], P(448, 552)[1], P(576, 616)[0], P(576, 616)[1]],
                        radius=W(30), fill=(255, 255, 255, 255))
    # 나사산 (3줄)
    for i, y in enumerate((630, 664, 698)):
        d.rounded_rectangle([P(464, y)[0], P(464, y)[1], P(560, y + 18)[0], P(560, y + 18)[1]],
                            radius=W(9), fill=(255, 255, 255, 215 - i * 50))
    # 필라멘트 — 머리 안쪽 파란 점
    fr = W(50)
    fx, fy = P(512, 440)
    d.ellipse([fx - fr, fy - fr, fx + fr, fy + fr], fill=(46, 100, 254, 255))

    # 반짝임 (오른쪽 위)
    sx, sy = P(716, 300)
    r1, r2 = W(74), W(22)
    pts = []
    for i in range(8):
        a = math.radians(i * 45 - 90)
        r = r1 if i % 2 == 0 else r2
        pts.append((sx + math.cos(a) * r, sy + math.sin(a) * r))
    d.polygon(pts, fill=(SPARK[0], SPARK[1], SPARK[2], 255))
    return layer


def build(rounded=True, radius_ratio=0.225, scale=1.0):
    base = bg(BIG).convert("RGBA")
    base = Image.alpha_composite(base, bulb_layer(BIG, scale))
    if rounded:
        mask = Image.new("L", (BIG, BIG), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, BIG - 1, BIG - 1],
                                               radius=round(BIG * radius_ratio), fill=255)
        base.putalpha(mask)
    return base


def save(img, name, px):
    img.resize((px, px), Image.LANCZOS).save(os.path.join(HERE, name), optimize=True)
    print("wrote", name, px)


save(build(True), "icon-192.png", 192)
save(build(True), "icon-512.png", 512)
save(build(True), "favicon-32.png", 32)
save(build(False), "apple-touch-icon-180.png", 180)
save(build(False, scale=0.78), "icon-maskable-512.png", 512)
