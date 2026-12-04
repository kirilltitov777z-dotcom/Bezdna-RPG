#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор лого игры «БЕЗДНА»: чистый Python, без зависимостей (zlib + struct).

Рисует: тёмный фон, каменная башня, уходящая в светящуюся бездну, врата с
факелами, силуэт рыцаря, цепи, трещины с эхо-свечением. Выход: assets/logo.png.
"""

import math
import os
import random
import struct
import zlib

W = H = 512
SEED = 6767

BG_TOP = (9, 9, 13)
BG_BOT = (17, 15, 22)
STONE = (74, 68, 86)
STONE_HI = (104, 96, 120)
STONE_LO = (44, 40, 54)
BRICK = (58, 53, 68)
BLACK = (7, 7, 9)
ORANGE = (255, 150, 55)
GOLD = (255, 202, 72)
GREEN_GLOW = (140, 255, 175)
CHAIN = (128, 128, 140)
CHAIN_HI = (168, 168, 182)


def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


class Img:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def set(self, x, y, c, a=1.0):
        if x < 0 or y < 0 or x >= W or y >= H or a <= 0:
            return
        i = (y * W + x) * 3
        if a >= 1:
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]
        else:
            ia = 1.0 - a
            self.px[i] = int(self.px[i] * ia + c[0] * a)
            self.px[i + 1] = int(self.px[i + 1] * ia + c[1] * a)
            self.px[i + 2] = int(self.px[i + 2] * ia + c[2] * a)

    def get(self, x, y):
        i = (y * W + x) * 3
        return self.px[i], self.px[i + 1], self.px[i + 2]

    def add(self, x, y, c, v):
        """Аддитивное свечение (glow)."""
        if x < 0 or y < 0 or x >= W or y >= H or v <= 0:
            return
        i = (y * W + x) * 3
        self.px[i] = min(255, self.px[i] + int(c[0] * v))
        self.px[i + 1] = min(255, self.px[i + 1] + int(c[1] * v))
        self.px[i + 2] = min(255, self.px[i + 2] + int(c[2] * v))

    def fill(self, c):
        for i in range(0, W * H * 3, 3):
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def vgrad(self, top, bot):
        for y in range(H):
            t = y / (H - 1)
            c = (int(top[0] + (bot[0] - top[0]) * t),
                 int(top[1] + (bot[1] - top[1]) * t),
                 int(top[2] + (bot[2] - top[2]) * t))
            base = y * W * 3
            for x in range(W):
                i = base + x * 3
                self.px[i] = c[0]
                self.px[i + 1] = c[1]
                self.px[i + 2] = c[2]

    def rect(self, x0, y0, w, h, c, a=1.0):
        for y in range(int(y0), int(y0 + h)):
            for x in range(int(x0), int(x0 + w)):
                self.set(x, y, c, a)

    def rect_line(self, x0, y0, w, h, c, a=1.0):
        x1, y1 = int(x0 + w) - 1, int(y0 + h) - 1
        for x in range(int(x0), x1 + 1):
            self.set(x, int(y0), c, a)
            self.set(x, y1, c, a)
        for y in range(int(y0), y1 + 1):
            self.set(int(x0), y, c, a)
            self.set(x1, y, c, a)

    def circle(self, cx, cy, r, c, a=1.0):
        r2 = r * r
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
                    self.set(x, y, c, a)

    def circle_line(self, cx, cy, r, c, a=1.0, width=1):
        for w in range(width):
            rr = r - w
            if rr <= 0:
                break
            steps = max(24, int(rr * 6))
            for s in range(steps):
                ang = s * 2 * math.pi / steps
                self.set(int(cx + math.cos(ang) * rr), int(cy + math.sin(ang) * rr), c, a)

    def glow(self, cx, cy, r, c, intensity=1.0):
        """Радиальное аддитивное свечение: ядро ярче, к краям ноль."""
        r = int(r)
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                d = math.hypot(x - cx, y - cy)
                if d >= r:
                    continue
                f = 1.0 - d / r
                self.add(x, y, c, f * f * intensity)

    def line(self, x0, y0, x1, y1, c, a=1.0, width=1):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            for ox in range(-(width // 2), width - width // 2):
                for oy in range(-(width // 2), width - width // 2):
                    self.set(x0 + ox, y0 + oy, c, a)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def poly(self, pts, c, a=1.0):
        """Заливка полигона (scanline)."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= y < by) or (by <= y < ay):
                    t = (y - ay) / (by - ay)
                    xs.append(ax + (bx - ax) * t)
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(math.ceil(xs[i])), int(math.floor(xs[i + 1])) + 1):
                    self.set(x, y, c, a)

    def save(self, path):
        raw = bytearray()
        stride = W * 3
        for y in range(H):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data +
                    struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        png += chunk(b"IEND", b"")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(png)


def chain(img, x0, y0, x1, y1, links=13):
    for i in range(links):
        t = i / (links - 1)
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        c = CHAIN_HI if i % 2 == 0 else CHAIN
        img.circle(x, y, 7, (30, 30, 36))
        img.circle(x, y, 5, c)
        if i % 2 == 0:
            img.circle(x, y, 2, (46, 46, 54))


def brick_lines(img, top_y, bot_y, top_x0, top_x1, bot_x0, bot_x1, rnd):
    y = top_y + 14
    while y < bot_y:
        t = (y - top_y) / max(1, (bot_y - top_y))
        x0 = top_x0 + (bot_x0 - top_x0) * t
        x1 = top_x1 + (bot_x1 - top_x1) * t
        img.line(x0, y, x1, y, BRICK, 0.85, 1)
        # вертикальные швы в шахматном порядке
        offset = 0 if (y // 14) % 2 == 0 else 26
        x = x0 + offset
        while x < x1:
            img.line(x, y, x, min(y + 14, bot_y), BRICK, 0.7, 1)
            x += 52
        y += 14


def window(img, x, y):
    """Арочная бойница с тёплым светом."""
    img.rect(x, y, 12, 22, BLACK)
    img.circle(x + 6, y, 6, BLACK)
    img.rect(x + 2, y + 4, 8, 16, (255, 176, 80))
    img.circle(x + 6, y + 4, 4, (255, 200, 120))
    img.glow(x + 6, y + 10, 26, ORANGE, 0.5)


def torch(img, x, y, t):
    img.line(x - 6, y + 16, x + 6, y + 16, (40, 36, 46))
    img.line(x, y + 4, x, y + 18, (120, 80, 45))
    fl = 10 + int(math.sin(t * 7 + x) * 3)
    img.glow(x, y, 46, ORANGE, 0.85)
    img.glow(x, y, 22, GOLD, 0.9)
    img.poly([(x - 6, y + 4), (x, y - fl), (x + 6, y + 4), (x, y + 8)], GOLD)
    img.poly([(x - 3, y + 4), (x, y - fl + 4), (x + 3, y + 4), (x, y + 7)], (255, 244, 200))


def crack(img, pts, green=True):
    for i in range(len(pts) - 1):
        img.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], (28, 26, 34), 1, 3)
    for i in range(len(pts) - 1):
        img.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                 GREEN_GLOW if green else ORANGE, 0.9, 1)
    for p in pts:
        img.glow(p[0], p[1], 14, GREEN_GLOW if green else ORANGE, 0.35)


def knight(img, cx, base_y):
    """Силуэт рыцаря с мечом у врат — чистый чёрный, контраст к свечению."""
    b = base_y
    # ноги
    img.rect(cx - 9, b - 26, 7, 26, BLACK)
    img.rect(cx + 2, b - 26, 7, 26, BLACK)
    # корпус
    img.rect(cx - 11, b - 52, 22, 28, BLACK)
    # плащ
    img.poly([(cx - 11, b - 50), (cx - 17, b - 4), (cx - 6, b - 6), (cx - 6, b - 48)], BLACK)
    # голова + шлем
    img.circle(cx, b - 60, 9, BLACK)
    img.rect(cx - 9, b - 66, 18, 7, BLACK)
    img.poly([(cx - 9, b - 66), (cx - 13, b - 74), (cx - 4, b - 67)], BLACK)
    # рука и меч
    img.line(cx + 8, b - 46, cx + 20, b - 56, BLACK, 1, 5)
    img.line(cx + 20, b - 56, cx + 44, b - 92, BLACK, 1, 4)
    img.line(cx + 16, b - 52, cx + 26, b - 62, BLACK, 1, 3)


def main():
    rnd = random.Random(SEED)
    img = Img()
    img.vgrad(BG_TOP, BG_BOT)

    # холодная луна-подсветка за башней
    img.glow(256, 190, 230, (46, 58, 96), 0.55)
    img.glow(256, 170, 130, (70, 86, 130), 0.4)

    # бездна внизу: оранжевое ядро + зелёное эхо
    img.glow(256, 486, 240, ORANGE, 1.0)
    img.glow(256, 496, 150, (255, 120, 40), 1.0)
    img.glow(256, 500, 96, GREEN_GLOW, 0.55)

    # ---- башня: трапеция, сужается вниз
    tx0, tx1 = 112, 400          # верх
    bx0, bx1 = 196, 316          # низ
    ty, by = 78, 462
    tower = [(tx0, ty), (tx1, ty), (bx1, by), (bx0, by)]
    img.poly(tower, STONE)
    # левый свет / правая тень
    img.poly([(tx0, ty), (tx0 + 44, ty), (bx0 + 26, by), (bx0, by)], STONE_HI, 0.55)
    img.poly([(tx1 - 40, ty), (tx1, ty), (bx1, by), (bx1 - 24, by)], STONE_LO, 0.75)
    brick_lines(img, ty, by, tx0, tx1, bx0, bx1, rnd)

    # зубцы
    mer_w, gap = 34, 14
    x = tx0
    while x + mer_w <= tx1 + 1:
        img.rect(x, ty - 30, mer_w, 32, STONE)
        img.rect(x, ty - 30, mer_w, 5, STONE_HI)
        img.rect_line(x, ty - 30, mer_w, 32, STONE_LO, 0.9)
        x += mer_w + gap
    img.rect(tx0 - 6, ty - 4, (tx1 - tx0) + 12, 10, STONE_LO)

    # бойницы
    for wx, wy in [(166, 150), (334, 150), (186, 250), (314, 250), (250, 130)]:
        window(img, wx, wy)

    # трещины
    crack(img, [(124, 120), (156, 158), (144, 206), (178, 244)], True)
    crack(img, [(388, 170), (356, 214), (372, 262), (340, 300)], False)
    crack(img, [(256, 300), (240, 340), (258, 372)], True)

    # врата
    gx, gw = 256, 60
    gy_top, gy_bot = 388, 462
    img.rect(gx - gw // 2, gy_top, gw, gy_bot - gy_top, BLACK)
    img.circle(gx, gy_top, gw // 2, BLACK)
    img.glow(gx, gy_bot - 16, 74, ORANGE, 0.9)
    img.glow(gx, gy_bot - 10, 40, GOLD, 0.8)
    img.rect_line(gx - gw // 2 - 4, gy_top - 4, gw + 8, gy_bot - gy_top + 4, STONE_LO)
    # решётка ворот
    for i in range(1, 4):
        img.line(gx - gw // 2 + i * 15, gy_top + 6, gx - gw // 2 + i * 15, gy_bot - 4,
                 (34, 30, 40), 1, 2)

    # рыцарь-силуэт
    knight(img, gx, 470)

    # факелы по бокам врат
    torch(img, 172, 330, 0.0)
    torch(img, 340, 330, 1.7)

    # цепи сверху
    chain(img, 34, 24, 176, 210)
    chain(img, 478, 24, 336, 210)

    # искры/углёк вверх
    for _ in range(70):
        x = rnd.randint(40, 472)
        y = rnd.randint(60, 500)
        if 150 < x < 360 and 80 < y < 470:
            continue
        c = rnd.choice([ORANGE, GOLD, (255, 120, 60)])
        img.add(x, y, c, rnd.uniform(0.15, 0.6))
        if rnd.random() < 0.3:
            img.add(x + 1, y, c, 0.2)

    # виньетка
    for y in range(H):
        for x in range(W):
            d = math.hypot(x - 256, y - 256) / 360.0
            if d > 0.72:
                v = clamp((d - 0.72) / 0.55, 0, 1) * 0.88
                i = (y * W + x) * 3
                img.px[i] = int(img.px[i] * (1 - v))
                img.px[i + 1] = int(img.px[i + 1] * (1 - v))
                img.px[i + 2] = int(img.px[i + 2] * (1 - v))

    # каменная рамка
    img.rect(0, 0, W, 12, (52, 47, 62))
    img.rect(0, H - 12, W, 12, (52, 47, 62))
    img.rect(0, 0, 12, H, (52, 47, 62))
    img.rect(W - 12, 0, 12, H, (52, 47, 62))
    img.rect_line(14, 14, W - 28, H - 28, (96, 88, 110), 0.9)
    img.rect(0, 0, W, 4, (74, 68, 86))
    img.rect(0, H - 4, W, 4, (36, 33, 44))
    # угловые заклёпки
    for cx, cy in [(30, 30), (W - 30, 30), (30, H - 30), (W - 30, H - 30)]:
        img.circle(cx, cy, 7, (40, 36, 50))
        img.circle(cx, cy, 4, (120, 112, 134))
        img.circle(cx - 1, cy - 1, 2, (160, 152, 176))

    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "assets", "logo.png")
    img.save(out)
    print("logo ->", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
