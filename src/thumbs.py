#!/usr/bin/env python3
"""分野ごとのサムネイル7枚を描く（物だけ・文字なし・細い線）。
使い方：python3 src/thumbs.py  → assets/img/cat-*.jpg（2400×1350）と ogp.jpg
2倍の大きさ（4800×2700）で描いてから縮める。
"""
import math
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "img")
W, H = 2400, 1350
S = 2  # 描くときの倍率
NAVY = (31, 58, 104)
NAVY_L = (214, 224, 239)
YEL = (232, 184, 32)
YEL_L = (250, 236, 190)
BG = (246, 242, 233)
WHITE = (255, 255, 255)
GRAY = (196, 204, 218)


def P(*v):
    return [x * S for x in v]


def base():
    im = Image.new("RGB", (W * S, H * S), BG)
    d = ImageDraw.Draw(im)
    d.ellipse(P(1200 - 520, 675 - 520, 1200 + 520, 675 + 520), fill=NAVY_L)
    # 遠くの小さな点（飾り）
    for (x, y, r) in [(420, 300, 18), (1960, 1040, 22), (1880, 260, 12), (520, 1060, 14)]:
        d.ellipse(P(x - r, y - r, x + r, y + r), fill=YEL_L)
    return im, d


def sparkle(d, cx, cy, r, color=YEL):
    pts = []
    for i in range(8):
        ang = math.pi / 4 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.28
        pts.append(((cx + rr * math.cos(ang)) * S, (cy + rr * math.sin(ang)) * S))
    d.polygon(pts, fill=color)


def save(im, name):
    im = im.resize((W, H), Image.LANCZOS)
    im.save(os.path.join(OUT, name), "JPEG", quality=90, optimize=True, progressive=True)


def model():
    im, d = base()
    cx, cy, s = 1200, 675, 300
    for i in range(5):
        off = -240 + i * 120
        for (x0, y0, x1, y1) in [
            (cx + off - 22, cy - s - 90, cx + off + 22, cy - s + 10),
            (cx + off - 22, cy + s - 10, cx + off + 22, cy + s + 90),
            (cx - s - 90, cy + off - 22, cx - s + 10, cy + off + 22),
            (cx + s - 10, cy + off - 22, cx + s + 90, cy + off + 22),
        ]:
            d.rounded_rectangle(P(x0, y0, x1, y1), radius=10 * S, fill=YEL)
    d.rounded_rectangle(P(cx - s, cy - s, cx + s, cy + s), radius=60 * S, fill=NAVY)
    d.rounded_rectangle(P(cx - 170, cy - 170, cx + 170, cy + 170), radius=36 * S, fill=WHITE)
    d.rounded_rectangle(P(cx - 170, cy - 170, cx + 170, cy + 170), radius=36 * S, outline=NAVY, width=6 * S)
    sparkle(d, cx, cy, 110, YEL)
    sparkle(d, cx + 420, cy - 380, 90)
    save(im, "cat-model.jpg")
    return im


def feature():
    im, d = base()
    x0, y0, x1, y1 = 1020, 250, 1380, 1100
    d.rounded_rectangle(P(x0, y0, x1, y1), radius=60 * S, fill=NAVY)
    d.rounded_rectangle(P(x0 + 26, y0 + 70, x1 - 26, y1 - 70), radius=24 * S, fill=WHITE)
    d.rounded_rectangle(P(1160, y0 + 28, 1240, y0 + 44), radius=8 * S, fill=NAVY_L)
    # 画面の中の吹き出し
    d.rounded_rectangle(P(1070, 400, 1290, 480), radius=30 * S, fill=NAVY_L)
    d.rounded_rectangle(P(1110, 520, 1330, 600), radius=30 * S, fill=YEL_L)
    d.rounded_rectangle(P(1070, 640, 1250, 720), radius=30 * S, fill=NAVY_L)
    for i in range(3):
        d.ellipse(P(1110 + i * 50, 830, 1140 + i * 50, 860), fill=GRAY)
    # 追加の印
    cx, cy, r = 1440, 330, 120
    d.ellipse(P(cx - r, cy - r, cx + r, cy + r), fill=YEL)
    d.rounded_rectangle(P(cx - 60, cy - 14, cx + 60, cy + 14), radius=10 * S, fill=WHITE)
    d.rounded_rectangle(P(cx - 14, cy - 60, cx + 14, cy + 60), radius=10 * S, fill=WHITE)
    sparkle(d, 860, 420, 80)
    save(im, "cat-feature.jpg")


def price():
    im, d = base()
    # 値札
    pts = [(900, 380), (1300, 380), (1500, 600), (1300, 820), (900, 820)]
    d.polygon([(x * S, y * S) for x, y in pts], fill=YEL)
    d.ellipse(P(1330, 570, 1390, 630), fill=BG)
    d.rounded_rectangle(P(980, 520, 1220, 560), radius=16 * S, fill=WHITE)
    d.rounded_rectangle(P(980, 640, 1160, 680), radius=16 * S, fill=WHITE)
    d.line(P(1360, 600, 1560, 470), fill=NAVY, width=6 * S)
    # 硬貨の山
    for i in range(4):
        y = 1020 - i * 56
        d.ellipse(P(1460, y - 40, 1720, y + 40), fill=NAVY)
        d.ellipse(P(1460, y - 52, 1720, y + 28), fill=NAVY if i < 3 else YEL)
        d.ellipse(P(1460, y - 52, 1720, y + 28), outline=WHITE if i < 3 else NAVY, width=4 * S)
    d.ellipse(P(700, 900, 900, 1040), fill=NAVY)
    d.ellipse(P(700, 880, 900, 1020), fill=YEL)
    d.ellipse(P(700, 880, 900, 1020), outline=NAVY, width=4 * S)
    save(im, "cat-price.jpg")


def japan():
    im, d = base()
    cx, cy, r = 1150, 700, 360
    d.ellipse(P(cx - r, cy - r, cx + r, cy + r), fill=WHITE)
    d.ellipse(P(cx - r, cy - r, cx + r, cy + r), outline=NAVY, width=7 * S)
    for k in [0.35, 0.7]:
        d.ellipse(P(cx - r * k, cy - r, cx + r * k, cy + r), outline=NAVY, width=5 * S)
    d.line(P(cx, cy - r, cx, cy + r), fill=NAVY, width=5 * S)
    for dy in [-0.5, 0, 0.5]:
        half = r * math.sqrt(1 - dy * dy)
        d.line(P(cx - half, cy + r * dy, cx + half, cy + r * dy), fill=NAVY, width=5 * S)
    # 目印のピン
    px, py = 1480, 440
    d.ellipse(P(px - 130, py - 130, px + 130, py + 130), fill=YEL)
    d.polygon([((px - 112) * S, (py + 60) * S), ((px + 112) * S, (py + 60) * S), (px * S, (py + 290) * S)], fill=YEL)
    d.ellipse(P(px - 52, py - 52, px + 52, py + 52), fill=WHITE)
    d.ellipse(P(px - 70, py + 300, px + 70, py + 330), fill=GRAY)
    save(im, "cat-japan.jpg")


def change():
    im, d = base()
    x0, y0, x1, y1 = 820, 330, 1460, 1040
    d.rounded_rectangle(P(x0, y0, x1, y1), radius=40 * S, fill=WHITE)
    d.rounded_rectangle(P(x0, y0, x1, y0 + 150), radius=40 * S, fill=NAVY)
    d.rectangle(P(x0, y0 + 110, x1, y0 + 150), fill=NAVY)
    d.rounded_rectangle(P(x0, y0, x1, y1), radius=40 * S, outline=NAVY, width=6 * S)
    for x in [960, 1320]:
        d.rounded_rectangle(P(x - 18, y0 - 60, x + 18, y0 + 40), radius=12 * S, fill=YEL)
    for row in range(3):
        for col in range(4):
            gx = x0 + 80 + col * 135
            gy = y0 + 220 + row * 150
            fill = YEL_L if (row, col) == (1, 2) else NAVY_L
            d.rounded_rectangle(P(gx, gy, gx + 90, gy + 90), radius=14 * S, fill=fill)
    # 回る矢印
    cx, cy, r = 1560, 880, 170
    d.arc(P(cx - r, cy - r, cx + r, cy + r), start=200, end=500, fill=YEL, width=34 * S)
    ang = math.radians(500 - 360)
    ex, ey = cx + r * math.cos(ang), cy + r * math.sin(ang)
    d.polygon([((ex - 60) * S, (ey - 20) * S), ((ex + 50) * S, (ey - 50) * S), ((ex + 10) * S, (ey + 60) * S)], fill=YEL)
    save(im, "cat-change.jpg")


def safety():
    im, d = base()
    cx = 1200
    pts = [(cx, 250), (cx + 360, 380), (cx + 330, 760), (cx, 1100), (cx - 330, 760), (cx - 360, 380)]
    d.polygon([(x * S, y * S) for x, y in pts], fill=NAVY)
    inner = [(cx, 330), (cx + 290, 435), (cx + 264, 740), (cx, 1010), (cx - 264, 740), (cx - 290, 435)]
    d.polygon([(x * S, y * S) for x, y in inner], outline=NAVY_L, width=6 * S)
    d.line(P(cx - 150, 670, cx - 40, 790), fill=YEL, width=56 * S, joint="curve")
    d.line(P(cx - 40, 790, cx + 170, 540), fill=YEL, width=56 * S, joint="curve")
    for (x, y) in [(cx - 150, 670), (cx - 40, 790), (cx + 170, 540)]:
        d.ellipse(P(x - 28, y - 28, x + 28, y + 28), fill=YEL)
    sparkle(d, 1640, 360, 80)
    save(im, "cat-safety.jpg")


def incident():
    im, d = base()
    # サーバーの棚（3段）
    x0, x1 = 860, 1380
    for i in range(3):
        y0 = 330 + i * 240
        d.rounded_rectangle(P(x0, y0, x1, y0 + 200), radius=30 * S, fill=NAVY)
        d.rounded_rectangle(P(x0 + 50, y0 + 80, x0 + 300, y0 + 120), radius=14 * S, fill=NAVY_L)
        for k in range(2):
            cx = x1 - 140 + k * 60
            d.ellipse(P(cx - 18, y0 + 82, cx + 18, y0 + 118), fill=YEL if (i == 1 and k == 1) else NAVY_L)
    # 注意の三角
    tx, ty = 1500, 760
    tri = [(tx, ty - 300), (tx + 280, ty + 180), (tx - 280, ty + 180)]
    d.polygon([(x * S, y * S) for x, y in tri], fill=YEL)
    inner = [(tx, ty - 220), (tx + 212, ty + 140), (tx - 212, ty + 140)]
    d.polygon([(x * S, y * S) for x, y in inner], outline=WHITE, width=8 * S)
    d.rounded_rectangle(P(tx - 22, ty - 110, tx + 22, ty + 40), radius=18 * S, fill=NAVY)
    d.ellipse(P(tx - 26, ty + 70, tx + 26, ty + 122), fill=NAVY)
    sparkle(d, 760, 300, 70)
    save(im, "cat-incident.jpg")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    m = model()
    feature(); price(); japan(); change(); safety(); incident()
    # OGP（トップ用）は新モデルの絵を使う
    m.resize((W, H), Image.LANCZOS).save(os.path.join(OUT, "ogp.jpg"), "JPEG", quality=90, optimize=True, progressive=True)
    print("7枚とogp.jpgを書き出しました")
