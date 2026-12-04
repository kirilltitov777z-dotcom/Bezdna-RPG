# -*- coding: utf-8 -*-
"""
ParkourRunner RPG — action-RPG с видом сверху.
Python 3 + pygame. Только процедурная графика и звук, без внешних ассетов.
"""

import os
import sys
import math
import random
import array
import pygame
from pygame.locals import QUIT, KEYDOWN, MOUSEBUTTONDOWN, MOUSEBUTTONUP, MOUSEMOTION

SMOKE = os.environ.get("SMOKE") == "1"
MOBILE = sys.platform == "android" or os.environ.get("MOBILE") == "1"

W, H = 960, 540
FPS = 60
AW, AH = 2000, 1400
MAX_PARTS = 240

COL = {
    "white": (240, 240, 245), "black": (12, 12, 16), "red": (225, 62, 62),
    "darkred": (110, 26, 30), "gold": (255, 202, 72), "green": (88, 220, 110),
    "blue": (92, 170, 255), "purple": (190, 110, 245), "orange": (250, 150, 55),
    "cyan": (100, 220, 230), "gray": (120, 122, 132), "shadow": (0, 0, 0),
    "floor": (46, 43, 53), "floor2": (54, 50, 60), "wall": (86, 78, 94),
    "wall_hi": (116, 106, 126),
}

RARITY = {
    "Обычный": (205, 205, 212), "Редкий": (90, 165, 255),
    "Эпический": (205, 110, 255), "Легендарный": (255, 175, 55),
}

pygame.init()
pygame.display.set_caption("ParkourRunner RPG")
display = pygame.display.set_mode((W, H), pygame.RESIZABLE)
canvas = pygame.Surface((W, H))
clock = pygame.time.Clock()
FONTS = {}
GLOWS = {}

# ---------------------------------------------------------------- helpers
def fnt(size):
    if size not in FONTS:
        FONTS[size] = pygame.font.SysFont(
            "DejaVu Sans,Arial,Tahoma,Liberation Sans,Verdana", size, bold=True)
    return FONTS[size]


def text(s, v, x, y, size=16, color=None, align="left"):
    img = fnt(size).render(str(v), True, color or COL["white"])
    if align == "center":
        x -= img.get_width() // 2
    elif align == "right":
        x -= img.get_width()
    s.blit(img, (int(x), int(y)))
    return img.get_width()


def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


def dst(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


def angle_diff(a, b):
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


def glow(color, size):
    key = (color, size)
    if key not in GLOWS:
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2
        for r in range(c, 0, -1):
            a = int(46 * (r / c) ** 2)
            pygame.draw.circle(surf, (color[0], color[1], color[2], a), (c, c), r)
        GLOWS[key] = surf
    return GLOWS[key]


# ---------------------------------------------------------------- sound
SOUND_OK = False
try:
    pygame.mixer.init(22050, -16, 1, 512)
    SOUND_OK = True
except Exception:
    SOUND_OK = False


def make_sound(freq, dur, vol=0.2, kind="sine"):
    n = int(22050 * dur)
    buf = array.array("h")
    for i in range(n):
        t = i / 22050
        env = max(0.0, 1.0 - t / dur)
        if kind == "noise":
            v = random.uniform(-1, 1)
        elif kind == "square":
            v = 1.0 if math.sin(2 * math.pi * freq * t) > 0 else -1.0
        else:
            v = math.sin(2 * math.pi * freq * (1 - 0.3 * t / dur) * t)
        buf.append(int(max(-1.0, min(1.0, v * env * vol)) * 32767))
    return pygame.mixer.Sound(buffer=buf.tobytes())


SFX = {}
if SOUND_OK:
    try:
        SFX = {
            "hit": make_sound(380, 0.10, 0.18, "square"),
            "crit": make_sound(880, 0.16, 0.20),
            "shoot": make_sound(160, 0.07, 0.14, "noise"),
            "kill": make_sound(540, 0.20, 0.18),
            "hurt": make_sound(95, 0.18, 0.22, "square"),
            "level": make_sound(720, 0.35, 0.20),
            "loot": make_sound(1050, 0.18, 0.16),
            "dash": make_sound(240, 0.09, 0.12, "noise"),
            "skill": make_sound(320, 0.30, 0.20),
        }
    except Exception:
        SFX = {}


def sfx(name):
    if SOUND_OK and name in SFX:
        try:
            SFX[name].play()
        except Exception:
            pass


# ---------------------------------------------------------------- items
def make_item(floor, slot=None):
    slots = ["weapon", "armor", "ring"]
    slot = slot or random.choice(slots)
    r = random.random()
    if r < 0.55 + min(0.2, floor * 0.02):
        rar = "Обычный"
    elif r < 0.85:
        rar = "Редкий"
    elif r < 0.97:
        rar = "Эпический"
    else:
        rar = "Легендарный"
    mult = {"Обычный": 1.0, "Редкий": 1.45, "Эпический": 2.0, "Легендарный": 2.8}[rar]
    k = 1.0 + floor * 0.16
    names = {
        "weapon": ["ржавый меч", "железный меч", "стальной топор", "рунический посох", "клинок рассвета"],
        "armor": ["тряпичная куртка", "кожаная броня", "железная броня", "драконий панцирь"],
        "ring": ["кольцо удачи", "кольцо вампира", "кольцо скорости", "кольцо берсерка"],
    }
    name = random.choice(names[slot])
    it = {"slot": slot, "name": name, "rarity": rar, "color": RARITY[rar],
          "dmg": 0, "armor": 0, "hp": 0, "crit": 0, "spd": 0}
    if slot == "weapon":
        it["dmg"] = round(random.uniform(2.5, 5.5) * mult * k, 1)
        it["crit"] = round(random.uniform(0.01, 0.05) * mult, 3)
    elif slot == "armor":
        it["armor"] = round(random.uniform(1.5, 3.5) * mult * k, 1)
        it["hp"] = round(random.uniform(5, 12) * mult * k)
    else:
        b = random.choice(["crit", "hp", "spd", "dmg"])
        if b == "crit":
            it["crit"] = round(0.03 * mult, 3)
        elif b == "hp":
            it["hp"] = round(8 * mult * k)
        elif b == "spd":
            it["spd"] = round(12 * mult)
        else:
            it["dmg"] = round(2 * mult * k, 1)
    it["score"] = (it["dmg"] * 3 + it["armor"] * 3 + it["hp"] * 0.5 +
                   it["crit"] * 120 + it["spd"] * 0.5)
    return it


def default_items():
    return {
        "weapon": {"slot": "weapon", "name": "ржавый меч", "rarity": "Обычный",
                   "color": RARITY["Обычный"], "dmg": 3, "armor": 0, "hp": 0,
                   "crit": 0.02, "spd": 0, "score": 0},
        "armor": {"slot": "armor", "name": "тряпичная куртка", "rarity": "Обычный",
                  "color": RARITY["Обычный"], "dmg": 0, "armor": 1, "hp": 4,
                  "crit": 0, "spd": 0, "score": 0},
        "ring": {"slot": "ring", "name": "пустое кольцо", "rarity": "Обычный",
                 "color": RARITY["Обычный"], "dmg": 0, "armor": 0, "hp": 0,
                 "crit": 0, "spd": 0, "score": 0},
    }


# ---------------------------------------------------------------- entities
class Player:
    def __init__(self, cls):
        self.cls = cls
        self.x = AW / 2
        self.y = AH / 2
        self.vx = self.vy = 0.0
        self.r = 13
        self.kbx = self.kby = 0.0
        base = [
            {"name": "ВОИН", "hp": 70, "dmg": 8, "armor": 4, "crit": 0.06, "spd": 205, "mana": 30},
            {"name": "ЛУЧНИК", "hp": 52, "dmg": 7, "armor": 2, "crit": 0.20, "spd": 225, "mana": 50},
            {"name": "МАГ", "hp": 46, "dmg": 6, "armor": 1, "crit": 0.08, "spd": 200, "mana": 100},
        ][cls]
        self.cls_name = base["name"]
        self.bhp, self.bdmg, self.barm = base["hp"], base["dmg"], base["armor"]
        self.bcrit, self.bspd, self.bmana = base["crit"], base["spd"], base["mana"]
        self.level = 1
        self.xp = 0
        self.gold = 30
        self.equip = default_items()
        self.potions = 2
        self.apples = 1
        self.atk_cd = 0.0
        self.dash_cd = 0.0
        self.dash = 0.0
        self.skill_cd = 0.0
        self.potion_cd = 0.0
        self.hurt = 0.0
        self.face = 0.0
        self.anim = 0.0
        self.moving = False
        self.dead = False
        self.hp = self.bhp
        self.mana = self.bmana
        self.recalc()
        self.hp = self.maxhp
        self.mana = self.maxmana
        self.stam = 100.0

    def recalc(self):
        e = self.equip
        self.maxhp = self.bhp + (self.level - 1) * 7 + e["armor"]["hp"] + e["ring"]["hp"]
        self.maxmana = self.bmana + (self.level - 1) * 4
        self.dmg = self.bdmg + e["weapon"]["dmg"] + e["ring"]["dmg"] + (self.level - 1) * 1.3
        self.armor = self.barm + e["armor"]["armor"] + e["ring"]["armor"]
        self.crit = self.bcrit + e["weapon"]["crit"] + e["ring"]["crit"]
        self.speed = self.bspd + e["ring"]["spd"]
        self.hp = min(getattr(self, "hp", self.maxhp), self.maxhp)
        self.mana = min(getattr(self, "mana", self.maxmana), self.maxmana)


class Enemy:
    def __init__(self, kind, x, y, floor, boss=False):
        self.kind = kind
        self.boss = boss
        self.x, self.y = x, y
        self.vx = self.vy = 0.0
        self.kbx = self.kby = 0.0
        self.dead = False
        self.anim = random.random() * 6
        self.cd = random.uniform(0.3, 1.2)
        self.hit = 0.0
        self.burn = 0.0
        k = 1 + (floor - 1) * 0.22
        data = {
            "slime": (20, 62, 5, 15, 0, (95, 205, 110)),
            "skeleton": (16, 92, 5, 15, 260, (225, 225, 235)),
            "orc": (42, 70, 9, 19, 0, (110, 175, 95)),
            "mage": (22, 82, 7, 14, 300, (185, 110, 240)),
            "boss": (170, 66, 15, 30, 250, (240, 80, 70)),
        }[kind]
        self.maxhp = data[0] * k * (1.0 if not boss else 1.0 + floor * 0.05)
        self.hp = self.maxhp
        self.speed = data[1] * (1 + (floor - 1) * 0.012)
        self.dmg = data[2] * k
        self.r = data[3]
        self.range = data[4]
        self.color = data[5]
        self.gold = int((3 + floor * 1.3) * (3 if boss else 1))
        self.xp = int((9 + floor * 3) * (4 if boss else 1))


class Proj:
    def __init__(self, x, y, ang, speed, dmg, friendly, color, kind="arrow", life=1.8, crit=False):
        self.x, self.y = x, y
        self.vx = math.cos(ang) * speed
        self.vy = math.sin(ang) * speed
        self.dmg = dmg
        self.friendly = friendly
        self.color = color
        self.kind = kind
        self.life = life
        self.crit = crit
        self.r = 8 if kind == "fire" else 3
        self.dead = False


class Pickup:
    def __init__(self, x, y, kind, item=None, amount=1):
        self.x, self.y = x, y
        self.kind = kind
        self.item = item
        self.amount = amount
        self.life = 22.0
        self.dead = False
        self.anim = random.random() * 6


class Part:
    def __init__(self, x, y, color, speed=130, size=3):
        a = random.random() * 6.283
        v = speed * (0.3 + random.random())
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(a) * v, math.sin(a) * v
        self.life = 0.25 + random.random() * 0.4
        self.max = self.life
        self.color = color
        self.size = size


class FloatText:
    def __init__(self, x, y, v, color, size=15):
        self.x, self.y, self.v = x, y, str(v)
        self.color = color
        self.size = size
        self.life = 0.9


# ---------------------------------------------------------------- state
class_state = 0
P = None
enemies = []
projs = []
pickups = []
parts = []
texts = []
toasts = []
walls = []
torches = []
BG = None
floor_no = 1
kills = 0
floor_kills = 0
floor_goal = 8
banner = 0.0
banner_text = ""
shake = 0.0
hitmark = 0.0
game_over = False
paused = False
shop_open = False
state = "title"
smoke_frame = 0

CLASSES = ["ВОИН", "ЛУЧНИК", "МАГ"]

# сенсорное управление
joy_id = None
joy_origin = (0.0, 0.0)
joy_vec = (0.0, 0.0)
aim_id = None
aim_origin = (0.0, 0.0)
attack_hold = False
BTN = {
    "dash": (W - 250, H - 74, 58, 58),
    "skill": (W - 182, H - 74, 58, 58),
    "potion": (W - 114, H - 74, 58, 58),
    "apple": (W - 46, H - 74, 58, 58),
    "shop": (12, H - 62, 66, 44),
}


def to_canvas(pos):
    x, y = pos
    if display.get_size() != (W, H):
        x *= W / display.get_width()
        y *= H / display.get_height()
    return x, y


def in_rect(p, r):
    return r[0] <= p[0] <= r[0] + r[2] and r[1] <= p[1] <= r[1] + r[3]


def parts_add(x, y, color, n=7, speed=130):
    n = min(n, MAX_PARTS - len(parts))
    for _ in range(n):
        parts.append(Part(x, y, color, speed))


def toast(msg, color=None):
    toasts.append({"m": msg, "c": color or COL["white"], "t": 3.2})
    if len(toasts) > 5:
        toasts.pop(0)


def float_text(x, y, v, color=None, size=15):
    texts.append(FloatText(x, y, v, color or COL["white"], size))


# ---------------------------------------------------------------- floor
def make_floor(n):
    global walls, torches, BG
    walls = []
    torches = []
    rnd = random.Random(n * 7919 + 13)
    bg = pygame.Surface((AW, AH))
    bg.fill(COL["floor"])
    for i in range(1800):
        x = rnd.randrange(AW)
        y = rnd.randrange(AH)
        pygame.draw.rect(bg, COL["floor2"], (x, y, rnd.choice([10, 16, 22]), rnd.choice([10, 16])))
    step = 120
    for gy in range(1, AH // step - 1):
        for gx in range(1, AW // step - 1):
            cx = gx * step + step // 2
            cy = gy * step + step // 2
            if dst(cx, cy, AW / 2, AH / 2) < 250:
                continue
            if rnd.random() < 0.30:
                r = pygame.Rect(cx - 30, cy - 30, 60, 60)
                walls.append(r)
                pygame.draw.rect(bg, COL["black"], (r.x + 3, r.y + 4, r.w, r.h))
                pygame.draw.rect(bg, COL["wall"], r)
                pygame.draw.rect(bg, COL["wall_hi"], (r.x + 4, r.y + 4, r.w - 8, 8))
                pygame.draw.rect(bg, (60, 54, 68), (r.x + 4, r.y + r.h - 12, r.w - 8, 8))
                if rnd.random() < 0.22:
                    torches.append((r.x + 30, r.y - 10))
    pygame.draw.rect(bg, (70, 62, 76), (0, 0, AW, 8))
    pygame.draw.rect(bg, (70, 62, 76), (0, AH - 8, AW, 8))
    pygame.draw.rect(bg, (70, 62, 76), (0, 0, 8, AH))
    pygame.draw.rect(bg, (70, 62, 76), (AW - 8, 0, 8, AH))
    BG = bg


def blocked(x, y, r, ignore=False):
    if x - r < 8 or y - r < 8 or x + r > AW - 8 or y + r > AH - 8:
        return True
    if ignore:
        return False
    for w in walls:
        nx = clamp(x, w.x, w.x + w.w)
        ny = clamp(y, w.y, w.y + w.h)
        if (x - nx) ** 2 + (y - ny) ** 2 < r * r:
            return True
    return False


def move(e, dx, dy, ignore=False):
    if not blocked(e.x + dx, e.y, e.r, ignore):
        e.x += dx
    if not blocked(e.x, e.y + dy, e.r, ignore):
        e.y += dy


def spawn_point():
    for _ in range(40):
        x = random.randrange(70, AW - 70)
        y = random.randrange(70, AH - 70)
        if dst(x, y, P.x, P.y) > 330 and not blocked(x, y, 22):
            return x, y
    return 80, 80


def spawn_wave(n):
    global floor_goal
    floor_goal = 6 + n * 2
    cnt = min(16, 3 + n * 2)
    for i in range(cnt):
        kind = random.choices(["slime", "skeleton", "orc", "mage"], [40, 25, 20, 15])[0]
        x, y = spawn_point()
        enemies.append(Enemy(kind, x, y, n))
    if n % 5 == 0:
        x, y = spawn_point()
        enemies.append(Enemy("boss", x, y, n, True))
        banner_msg("БОСС: ГОРЕЦ", COL["red"])
    else:
        banner_msg("ЭТАЖ " + str(n), COL["gold"])


def banner_msg(v, color):
    global banner, banner_text
    banner = 2.4
    banner_text = v
    toast(v, color)


# ---------------------------------------------------------------- combat
def hurt_enemy(e, dmg, crit=False, fire=False, kx=0.0, ky=0.0):
    if e.dead:
        return
    dmg = max(1, dmg)
    e.hp -= dmg
    e.hit = 0.13
    e.kbx += kx * (12 if crit else 7)
    e.kby += ky * (12 if crit else 7)
    if fire:
        e.burn = 3.0
    if crit:
        sfx("crit")
    float_text(e.x, e.y - e.r - 12, ("КРИТ " if crit else "") + str(int(dmg)),
               COL["gold"] if crit else COL["white"], 17 if crit else 14)
    parts_add(e.x, e.y, COL["gold"] if crit else e.color, 9 if crit else 5)
    if e.hp <= 0:
        kill_enemy(e)


def kill_enemy(e):
    if e.dead:
        return
    e.dead = True
    sfx("kill")
    global kills, floor_kills
    kills += 1
    floor_kills += 1
    P.gold += e.gold
    P.xp += e.xp
    parts_add(e.x, e.y, e.color, 18, 210)
    float_text(e.x, e.y - 30, "+" + str(e.xp) + " XP", COL["cyan"], 13)
    pickups.append(Pickup(e.x, e.y, "gold", amount=e.gold))
    r = random.random()
    if r < 0.26:
        pickups.append(Pickup(e.x + 16, e.y, "potion"))
    elif r < 0.34:
        pickups.append(Pickup(e.x + 16, e.y, "apple"))
    if random.random() < 0.20 or e.boss:
        pickups.append(Pickup(e.x - 16, e.y, "item", make_item(floor_no)))
    if P.level * 100 <= P.xp:
        level_up()


def level_up():
    global banner, banner_text
    while P.level * 100 <= P.xp:
        P.level += 1
        P.hp = P.maxhp
        P.mana = P.maxmana
        P.recalc()
        P.hp = P.maxhp
        P.mana = P.maxmana
    banner = 1.8
    banner_text = "УРОВЕНЬ " + str(P.level)
    toast("Новый уровень! +HP +урон", COL["green"])
    sfx("level")
    parts_add(P.x, P.y, COL["gold"], 24, 220)


def hurt_player(dmg, kx=0.0, ky=0.0):
    global shake, game_over
    if P.dead or game_over or shop_open or paused:
        return
    dmg = max(1.0, dmg * (1 - min(0.6, P.armor * 0.035)))
    P.hp -= dmg
    P.hurt = 0.3
    P.kbx += kx * 5
    P.kby += ky * 5
    shake = 6
    sfx("hurt")
    float_text(P.x, P.y - 28, "-" + str(int(dmg)), COL["red"], 16)
    parts_add(P.x, P.y, COL["red"], 5)
    if P.hp <= 0:
        P.hp = 0
        P.dead = True
        game_over = True
        toast("ТЫ ПОГИБ", COL["red"])


def shoot_proj(x, y, ang, speed, dmg, friendly, color, kind="arrow", crit=False):
    projs.append(Proj(x, y, ang, speed, dmg, friendly, color, kind, 1.8, crit))


def attack():
    global hitmark
    if P.atk_cd > 0 or P.dead:
        return
    P.atk_cd = 0.34 if P.cls == 0 else (0.28 if P.cls == 1 else 0.5)
    face = P.face
    crit = random.random() < min(0.7, P.crit + (0.4 if P.dash > 0 else 0))
    dmg = P.dmg * (1.5 if crit else 1.0)
    if P.cls == 2:
        if P.mana < 8:
            float_text(P.x, P.y - 26, "НЕТ МАНЫ", COL["blue"], 12)
            return
        P.mana -= 8
        sfx("shoot")
        shoot_proj(P.x, P.y, face, 430, dmg, True, COL["purple"], "fire", crit)
        parts_add(P.x + math.cos(face) * 20, P.y + math.sin(face) * 20, COL["purple"], 3, 80)
        return
    if P.cls == 1:
        sfx("shoot")
        shoot_proj(P.x, P.y, face, 620, dmg, True, COL["white"], "arrow", crit)
        return
    sfx("hit")
    hit = False
    for e in list(enemies):
        if e.dead:
            continue
        d = dst(P.x, P.y, e.x, e.y)
        if d > 62 + e.r:
            continue
        a = math.atan2(e.y - P.y, e.x - P.x)
        if angle_diff(a, face) < 1.2:
            hurt_enemy(e, dmg, crit, False, math.cos(a), math.sin(a))
            hit = True
    if hit:
        hitmark = 0.18


def skill():
    if P.skill_cd > 0 or P.dead:
        return
    cost = 25 if P.cls != 2 else 35
    if P.stam < cost and P.cls != 2:
        float_text(P.x, P.y - 26, "НЕТ СИЛЫ", COL["gold"], 12)
        return
    if P.mana < cost and P.cls == 2:
        float_text(P.x, P.y - 26, "НЕТ МАНЫ", COL["blue"], 12)
        return
    if P.cls == 2:
        P.mana -= cost
    else:
        P.stam -= cost
    P.skill_cd = 6.0
    sfx("skill")
    if P.cls == 0:
        for e in list(enemies):
            if e.dead:
                continue
            if dst(P.x, P.y, e.x, e.y) < 125:
                a = math.atan2(e.y - P.y, e.x - P.x)
                hurt_enemy(e, P.dmg * 1.8, True, True, math.cos(a), math.sin(a))
        parts_add(P.x, P.y, COL["orange"], 30, 260)
    elif P.cls == 1:
        for i in range(-2, 3):
            shoot_proj(P.x, P.y, P.face + i * 0.16, 600, P.dmg * 0.9, True, COL["gold"], "arrow", True)
    else:
        for i in range(6):
            a = i * math.pi / 3 + random.random() * 0.2
            shoot_proj(P.x, P.y, a, 330, P.dmg * 1.2, True, COL["purple"], "fire", True)
    banner_msg("СПОСОБНОСТЬ!", COL["cyan"])


def equip_item(it):
    cur = P.equip[it["slot"]]
    if it["score"] > cur["score"]:
        P.equip[it["slot"]] = it
        P.recalc()
        toast("Экипировано: " + it["name"] + " [" + it["rarity"] + "]", it["color"])
        sfx("loot")
    else:
        P.gold += 8
        toast("Продано: " + it["name"] + " (+8з)", COL["gold"])


# ---------------------------------------------------------------- update
def update(dt):
    global shake, hitmark, banner, floor_no, floor_kills
    shake = max(0, shake - dt * 26)
    hitmark = max(0, hitmark - dt)
    banner = max(0, banner - dt)
    P.atk_cd = max(0, P.atk_cd - dt)
    P.dash_cd = max(0, P.dash_cd - dt)
    P.skill_cd = max(0, P.skill_cd - dt)
    P.potion_cd = max(0, P.potion_cd - dt)
    P.dash = max(0, P.dash - dt)
    P.hurt = max(0, P.hurt - dt)
    P.stam = min(100, P.stam + dt * 14)
    P.mana = min(P.maxmana, P.mana + dt * 3.5)
    P.anim += dt

    keys = pygame.key.get_pressed()
    mx, my = pygame.mouse.get_pos()
    if display.get_width() != W or display.get_height() != H:
        mx *= W / display.get_width()
        my *= H / display.get_height()
    if not MOBILE:
        P.face = math.atan2(my - H / 2, mx - W / 2)

    vx = vy = 0.0
    if MOBILE:
        vx, vy = joy_vec
    else:
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            vy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            vy += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            vx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            vx += 1
    P.moving = bool(vx or vy)
    if P.moving:
        n = math.hypot(vx, vy)
        vx /= n
        vy /= n
    sp = P.speed * (2.6 if P.dash > 0 else 1.0)
    P.vx += (vx * sp - P.vx) * min(1, dt * 14)
    P.vy += (vy * sp - P.vy) * min(1, dt * 14)
    move(P, (P.vx + P.kbx) * dt, (P.vy + P.kby) * dt, ignore=P.dash > 0)
    P.kbx *= 0.86
    P.kby *= 0.86

    if attack_hold or (not MOBILE and pygame.mouse.get_pressed()[0]):
        attack()

    for e in list(enemies):
        if e.dead:
            continue
        e.anim += dt
        e.cd -= dt
        e.hit = max(0, e.hit - dt)
        if e.burn > 0:
            e.burn -= dt
            e.hp -= 3 * dt
            if random.random() < dt * 7:
                parts_add(e.x, e.y, COL["orange"], 1, 40)
            if e.hp <= 0:
                kill_enemy(e)
                continue
        dx, dy = P.x - e.x, P.y - e.y
        d = max(1, math.hypot(dx, dy))
        ux, uy = dx / d, dy / d
        ex, ey = ux, uy
        if e.range:
            if d < 190:
                ex, ey = -ux, -uy
            elif d < 300:
                ex, ey = -uy * 0.7, ux * 0.7
        else:
            ex = ux * 0.85 + (-uy) * math.sin(e.anim * 2 + e.r) * 0.25
            ey = uy * 0.85 + ux * math.sin(e.anim * 2 + e.r) * 0.25
        move(e, (ex * e.speed + e.kbx) * dt, (ey * e.speed + e.kby) * dt)
        e.kbx *= 0.85
        e.kby *= 0.85
        if e.cd <= 0:
            if e.range and d < e.range:
                e.cd = 1.55 if e.kind != "boss" else 0.85
                c = COL["purple"] if e.kind == "mage" else (COL["red"] if e.boss else COL["white"])
                shoot_proj(e.x, e.y, math.atan2(dy, dx) + random.uniform(-0.09, 0.09),
                           320, e.dmg, False, c, "fire" if e.kind == "mage" or e.boss else "arrow")
            elif not e.range and d < e.r + P.r + 12:
                e.cd = 1.0
                hurt_player(e.dmg, ux, uy)
        for o in enemies:
            if o is e or o.dead:
                continue
            dd = dst(e.x, e.y, o.x, o.y)
            if 0 < dd < e.r + o.r + 4:
                f = (e.r + o.r + 4 - dd) * 0.4
                move(e, (e.x - o.x) / dd * f, (e.y - o.y) / dd * f, True)

    for i in range(len(projs) - 1, -1, -1):
        p = projs[i]
        p.x += p.vx * dt
        p.y += p.vy * dt
        p.life -= dt
        gone = p.life <= 0 or blocked(p.x, p.y, p.r)
        if not gone and p.friendly:
            for e in enemies:
                if e.dead:
                    continue
                if dst(p.x, p.y, e.x, e.y) < e.r + p.r:
                    a = math.atan2(p.vy, p.vx)
                    hurt_enemy(e, p.dmg, p.crit, p.kind == "fire", math.cos(a), math.sin(a))
                    hitmark = 0.18
                    gone = True
                    break
        elif not gone:
            if dst(p.x, p.y, P.x, P.y) < P.r + p.r:
                hurt_player(p.dmg, p.vx / 400, p.vy / 400)
                gone = True
        if gone:
            if p.kind == "fire":
                parts_add(p.x, p.y, p.color, 8, 120)
            projs.pop(i)

    for i in range(len(parts) - 1, -1, -1):
        p = parts[i]
        p.x += p.vx * dt
        p.y += p.vy * dt
        p.vx *= 0.94
        p.vy *= 0.94
        p.life -= dt
        if p.life <= 0:
            parts.pop(i)
    for i in range(len(texts) - 1, -1, -1):
        t = texts[i]
        t.y -= 32 * dt
        t.life -= dt
        if t.life <= 0:
            texts.pop(i)
    for i in range(len(pickups) - 1, -1, -1):
        pk = pickups[i]
        pk.life -= dt
        pk.anim += dt
        if dst(pk.x, pk.y, P.x, P.y) < 28:
            if pk.kind == "gold":
                P.gold += pk.amount
            elif pk.kind == "potion":
                P.potions += 1
            elif pk.kind == "apple":
                P.apples += 1
            elif pk.kind == "item":
                equip_item(pk.item)
            sfx("loot")
            pickups.pop(i)
        elif pk.life <= 0:
            pickups.pop(i)
    for i in range(len(toasts) - 1, -1, -1):
        toasts[i]["t"] -= dt
        if toasts[i]["t"] <= 0:
            toasts.pop(i)

    enemies[:] = [e for e in enemies if not e.dead]
    if floor_kills >= floor_goal and not any(e.boss for e in enemies):
        floor_no += 1
        floor_kills = 0
        P.hp = min(P.maxhp, P.hp + P.maxhp * 0.3)
        P.mana = P.maxmana
        enemies.clear()
        projs.clear()
        make_floor(floor_no)
        P.x, P.y = AW / 2, AH / 2
        spawn_wave(floor_no)


# ---------------------------------------------------------------- draw models
def draw_shadow(s, x, y, w):
    pygame.draw.ellipse(s, (22, 20, 26), (x - w, y + 9, w * 2, 11))


def draw_player(s, p, cx, cy):
    x, y = int(p.x - cx), int(p.y - cy)
    bob = int(math.sin(p.anim * 11) * 2) if p.moving else 0
    draw_shadow(s, x, y, 16)
    ac = p.equip["armor"]["color"]
    wc = p.equip["weapon"]["color"]
    if p.dash > 0:
        s.blit(glow(COL["cyan"], 70), (x - 35, y - 35))
    # плащ
    pygame.draw.polygon(s, (70, 55, 95) if p.cls != 0 else (120, 60, 55),
                        [(x - 12, y - 8 + bob), (x + 12, y - 8 + bob),
                         (x + 9, y + 14 + bob), (x - 9, y + 14 + bob)])
    # тело
    pygame.draw.rect(s, COL["black"], (x - 11, y - 10 + bob, 22, 22))
    pygame.draw.rect(s, ac, (x - 9, y - 8 + bob, 18, 18))
    pygame.draw.rect(s, (min(255, ac[0] + 35), min(255, ac[1] + 35), min(255, ac[2] + 35)),
                     (x - 7, y - 6 + bob, 14, 5))
    # голова
    pygame.draw.rect(s, COL["black"], (x - 8, y - 18 + bob, 16, 12))
    pygame.draw.rect(s, (225, 190, 155), (x - 6, y - 16 + bob, 12, 9))
    pygame.draw.rect(s, (45, 40, 50), (x - 6, y - 17 + bob, 12, 4))
    # глаза по направлению
    gx = int(math.cos(p.face) * 2)
    gy = int(math.sin(p.face) * 1.5)
    pygame.draw.rect(s, COL["black"], (x - 4 + gx, y - 13 + gy + bob, 2, 2))
    pygame.draw.rect(s, COL["black"], (x + 2 + gx, y - 13 + gy + bob, 2, 2))
    # оружие
    ax = x + math.cos(p.face) * 17
    ay = y + math.sin(p.face) * 17
    if p.cls == 2:
        pygame.draw.line(s, (110, 80, 60), (ax, ay + 8), (ax, ay - 12), 3)
        pygame.draw.circle(s, COL["purple"], (int(ax), int(ay - 13)), 5)
    elif p.cls == 1:
        pygame.draw.line(s, (150, 120, 90), (ax - math.cos(p.face) * 8, ay - math.sin(p.face) * 8),
                         (ax + math.cos(p.face) * 10, ay + math.sin(p.face) * 10), 3)
    else:
        pygame.draw.line(s, wc, (ax, ay), (ax + math.cos(p.face) * 20, ay + math.sin(p.face) * 20), 4)
    if p.hurt > 0:
        s.blit(glow(COL["red"], 56), (x - 28, y - 28))


def draw_enemy(s, e, cx, cy):
    x, y = int(e.x - cx), int(e.y - cy)
    r = e.r
    bob = int(math.sin(e.anim * 6) * 2)
    col = COL["white"] if e.hit > 0 else e.color
    draw_shadow(s, x, y, r)
    if e.boss:
        s.blit(glow(COL["red"], 120), (x - 60, y - 60))
    if e.kind == "slime":
        sq = 2 if int(e.anim * 6) % 2 == 0 else -1
        pygame.draw.ellipse(s, COL["black"], (x - r - 1, y - r + 2 + bob, r * 2 + 2, r * 2 - 2 - sq))
        pygame.draw.ellipse(s, col, (x - r, y - r + bob, r * 2, r * 2 - sq))
        pygame.draw.ellipse(s, (180, 255, 190), (x - r + 3, y - r + 3 + bob, r, 6))
        pygame.draw.rect(s, COL["black"], (x - 6, y - 2 + bob, 3, 4))
        pygame.draw.rect(s, COL["black"], (x + 3, y - 2 + bob, 3, 4))
    elif e.kind == "skeleton":
        pygame.draw.rect(s, COL["black"], (x - 9, y - 12 + bob, 18, 24))
        pygame.draw.rect(s, col, (x - 7, y - 10 + bob, 14, 20))
        for i in range(3):
            pygame.draw.rect(s, (120, 120, 130), (x - 5, y - 6 + i * 5 + bob, 10, 2))
        pygame.draw.rect(s, col, (x - 7, y - 19 + bob, 14, 11))
        pygame.draw.rect(s, COL["black"], (x - 5, y - 15 + bob, 3, 3))
        pygame.draw.rect(s, COL["black"], (x + 2, y - 15 + bob, 3, 3))
        pygame.draw.line(s, (150, 110, 80), (x + 9, y - 8 + bob), (x + 15, y + 10 + bob), 3)
    elif e.kind == "mage":
        s.blit(glow(COL["purple"], 60), (x - 30, y - 30))
        pygame.draw.polygon(s, COL["black"], [(x, y - 18 + bob), (x + 12, y + 13 + bob), (x - 12, y + 13 + bob)])
        pygame.draw.polygon(s, col, [(x, y - 16 + bob), (x + 10, y + 11 + bob), (x - 10, y + 11 + bob)])
        pygame.draw.rect(s, (35, 25, 45), (x - 5, y - 13 + bob, 10, 6))
        pygame.draw.line(s, (110, 80, 60), (x + 10, y + 10 + bob), (x + 13, y - 12 + bob), 3)
        pygame.draw.circle(s, COL["cyan"], (x + 13, y - 13 + bob), 4)
    else:
        w = 26 if e.boss else 20
        pygame.draw.rect(s, COL["black"], (x - w / 2, y - w / 2 + bob, w, w))
        pygame.draw.rect(s, col, (x - w / 2 + 2, y - w / 2 + 2 + bob, w - 4, w - 4))
        pygame.draw.rect(s, (max(0, col[0] - 40), max(0, col[1] - 40), max(0, col[2] - 40)),
                         (x - w / 2 + 4, y + 2 + bob, w - 8, w / 2 - 6))
        pygame.draw.rect(s, (240, 220, 180), (x - 7, y - 7 + bob, 4, 4))
        pygame.draw.rect(s, (240, 220, 180), (x + 3, y - 7 + bob, 4, 4))
        if e.kind == "boss":
            pygame.draw.polygon(s, (250, 210, 120), [(x - 12, y - 12), (x - 18, y - 26), (x - 5, y - 14)])
            pygame.draw.polygon(s, (250, 210, 120), [(x + 12, y - 12), (x + 18, y - 26), (x + 5, y - 14)])
            pygame.draw.rect(s, (90, 60, 55), (x + 13, y - 4 + bob, 24, 7))
    # полоска hp
    if e.hp < e.maxhp:
        pygame.draw.rect(s, COL["black"], (x - r, y - r - 11, r * 2, 4))
        pygame.draw.rect(s, COL["red"], (x - r, y - r - 11, int(r * 2 * clamp(e.hp / e.maxhp, 0, 1)), 4))


# ---------------------------------------------------------------- hud
def bar(s, x, y, w, h, val, maxv, color, label=""):
    pygame.draw.rect(s, COL["black"], (x - 2, y - 2, w + 4, h + 4))
    pygame.draw.rect(s, (48, 44, 54), (x, y, w, h))
    pygame.draw.rect(s, color, (x, y, int(w * clamp(val / maxv, 0, 1)), h))
    if label:
        text(s, label, x + 5, y - 1, 11, COL["white"])


def draw_hud(s):
    bar(s, 12, 12, 210, 14, P.hp, P.maxhp, COL["red"],
        "HP " + str(int(P.hp)) + "/" + str(int(P.maxhp)))
    bar(s, 12, 32, 210, 10, P.mana, P.maxmana, COL["blue"])
    bar(s, 12, 46, 210, 8, P.stam, 100, COL["gold"])
    need = P.level * 100
    bar(s, 12, 60, 210, 8, P.xp % need, need, COL["green"], "LVL " + str(P.level))

    text(s, "ЭТАЖ " + str(floor_no), W / 2, 10, 20, COL["gold"], "center")
    text(s, "УБИЙСТВ " + str(kills) + "   ЗОЛОТО " + str(P.gold),
         W / 2, 34, 14, COL["white"], "center")
    text(s, "ЦЕЛЬ ЭТАЖА: " + str(min(floor_kills, floor_goal)) + "/" + str(floor_goal),
         W / 2, 54, 13, COL["cyan"], "center")
    text(s, P.cls_name, W - 14, 12, 16, COL["gold"], "right")

    # мини-карта
    mw, mh = 150, 105
    mx, my = W - mw - 12, 76
    pygame.draw.rect(s, COL["black"], (mx - 2, my - 2, mw + 4, mh + 4))
    pygame.draw.rect(s, (28, 26, 34), (mx, my, mw, mh))
    sx, sy = mw / AW, mh / AH
    for w in walls:
        pygame.draw.rect(s, (90, 84, 100), (mx + w.x * sx, my + w.y * sy, max(2, w.w * sx), max(2, w.h * sy)))
    for e in enemies:
        if e.dead:
            continue
        pygame.draw.rect(s, COL["red"] if not e.boss else COL["orange"],
                         (mx + e.x * sx - 2, my + e.y * sy - 2, 4, 4))
    pygame.draw.rect(s, COL["green"], (mx + P.x * sx - 2, my + P.y * sy - 2, 4, 4))

    # хотбар
    bw = 62
    bx, by = W / 2 - bw * 1.5, H - 68
    slots = [
        ("УДАР", "ЛКМ", P.equip["weapon"]["color"]),
        ("ЗЕЛЬЕ x" + str(P.potions), "R", COL["green"]),
        ("ЯБЛОКО x" + str(P.apples), "E", COL["gold"]),
        ("НАВЫК", "Q", COL["cyan"]),
    ]
    for i, (lab, key, col) in enumerate(slots):
        x = bx + i * bw
        pygame.draw.rect(s, COL["black"], (x - 2, by - 2, bw + 4, bw + 4))
        pygame.draw.rect(s, (56, 52, 64), (x, by, bw, bw))
        pygame.draw.rect(s, col, (x + 6, by + 8, bw - 12, bw - 12))
        pygame.draw.rect(s, (30, 28, 36), (x + 8, by + 10, bw - 16, bw - 16))
        text(s, key, x + bw / 2, by + 20, 18, COL["white"], "center")
        text(s, lab, x + bw / 2, by + 42, 10, COL["white"], "center")
    if P.skill_cd > 0:
        text(s, "КД " + str(round(P.skill_cd, 1)), W / 2, by - 20, 13, COL["cyan"], "center")
    if P.potion_cd > 0:
        text(s, "КД зелий " + str(round(P.potion_cd, 1)), W / 2, by - 38, 12, COL["green"], "center")

    # экипировка
    yy = 80
    text(s, "ЭКИПИРОВКА", 12, yy, 12, COL["gray"])
    yy += 17
    for k in ["weapon", "armor", "ring"]:
        it = P.equip[k]
        text(s, it["name"], 12, yy, 12, it["color"])
        yy += 15

    # тосты
    for i, t in enumerate(toasts):
        a = clamp(t["t"], 0, 1)
        col = (int(t["c"][0] * a), int(t["c"][1] * a), int(t["c"][2] * a))
        text(s, t["m"], 12, H - 130 - i * 18, 13, col)

    # прицел
    cx, cy = W / 2, H / 2
    pygame.draw.line(s, COL["white"], (cx - 13, cy), (cx - 5, cy), 2)
    pygame.draw.line(s, COL["white"], (cx + 5, cy), (cx + 13, cy), 2)
    pygame.draw.line(s, COL["white"], (cx, cy - 13), (cx, cy - 5), 2)
    pygame.draw.line(s, COL["white"], (cx, cy + 5), (cx, cy + 13), 2)
    if hitmark > 0:
        pygame.draw.line(s, COL["red"], (cx - 8, cy - 8), (cx - 3, cy - 3), 2)
        pygame.draw.line(s, COL["red"], (cx + 8, cy + 8), (cx + 3, cy + 3), 2)
    if P.dash_cd > 0:
        pygame.draw.rect(s, COL["black"], (cx - 28, cy + 24, 56, 4))
        pygame.draw.rect(s, COL["cyan"], (cx - 28, cy + 24, int(56 * (1 - P.dash_cd / 1.6)), 4))

    if banner > 0:
        a = clamp(banner, 0, 1)
        big = fnt(38).render(banner_text, True, (255, int(210 * a), int(90 * a)))
        s.blit(big, (W / 2 - big.get_width() / 2, 110))


def draw_touch(s):
    if not MOBILE:
        return
    ox, oy = joy_origin if joy_id is not None else (95, H - 105)
    pygame.draw.circle(s, (60, 60, 70), (int(ox), int(oy)), 50, 3)
    jx = ox + joy_vec[0] * 32
    jy = oy + joy_vec[1] * 32
    pygame.draw.circle(s, (150, 150, 165), (int(jx), int(jy)), 20)
    labels = {
        "dash": ("РЫВОК", COL["cyan"]), "skill": ("НАВЫК", COL["purple"]),
        "potion": ("ЗЕЛЬЕ", COL["green"]), "apple": ("ЯБЛОКО", COL["gold"]),
        "shop": ("МАГ", COL["white"]),
    }
    for k, r in BTN.items():
        lab, col = labels[k]
        pygame.draw.rect(s, COL["black"], (r[0] - 2, r[1] - 2, r[2] + 4, r[3] + 4))
        pygame.draw.rect(s, (55, 52, 64), r)
        pygame.draw.rect(s, col, (r[0] + 4, r[1] + 4, r[2] - 8, r[3] - 8))
        pygame.draw.rect(s, (32, 30, 38), (r[0] + 6, r[1] + 6, r[2] - 12, r[3] - 12))
        text(s, lab, r[0] + r[2] / 2, r[1] + r[3] / 2 - 7, 10, COL["white"], "center")
    ax, ay = W - 215, H - 160
    pygame.draw.circle(s, COL["black"], (ax, ay), 42)
    pygame.draw.circle(s, (150, 50, 50), (ax, ay), 38)
    pygame.draw.circle(s, (220, 90, 80), (ax, ay), 30)
    text(s, "АТАКА", ax, ay - 8, 13, COL["white"], "center")
    text(s, "палец слева — ходьба, справа — прицел", W / 2, H - 16, 11, COL["gray"], "center")


def render():
    camx = clamp(P.x - W / 2, 0, AW - W)
    camy = clamp(P.y - H / 2, 0, AH - H)
    if shake > 0:
        camx += random.uniform(-shake, shake)
        camy += random.uniform(-shake, shake)
    camx = clamp(camx, 0, AW - W)
    camy = clamp(camy, 0, AH - H)
    canvas.blit(BG, (0, 0), (int(camx), int(camy), W, H))
    for tx, ty in torches:
        x, y = int(tx - camx), int(ty - camy)
        if -60 < x < W + 60 and -60 < y < H + 60:
            canvas.blit(glow(COL["orange"], 72), (x - 36, y - 36))
            pygame.draw.rect(canvas, (120, 80, 45), (x - 3, y, 6, 12))
            pygame.draw.circle(canvas, COL["gold"], (x, y - 3), 4 + int(math.sin(P.anim * 8 + tx) * 2))
    for pk in pickups:
        x, y = int(pk.x - camx), int(pk.y - camy)
        b = 1 + 0.18 * math.sin(pk.anim * 5)
        if pk.kind == "item":
            c = pk.item["color"] if pk.item else COL["white"]
        else:
            c = {"gold": COL["gold"], "potion": COL["green"], "apple": COL["red"]}[pk.kind]
        canvas.blit(glow(c, 44), (x - 22, y - 22))
        pygame.draw.rect(canvas, c, (int(x - 6 * b), int(y - 6 * b), int(12 * b), int(12 * b)))
        pygame.draw.rect(canvas, (35, 30, 40), (int(x - 4 * b), int(y - 4 * b), int(8 * b), int(8 * b)))
        lab = {"gold": "$", "potion": "+", "apple": "Я", "item": "★"}[pk.kind]
        text(canvas, lab, x, y - 18, 12, c, "center")
    for e in enemies:
        if not e.dead:
            draw_enemy(canvas, e, camx, camy)
    for p in projs:
        x, y = int(p.x - camx), int(p.y - camy)
        if p.kind == "fire":
            canvas.blit(glow(p.color, 34), (x - 17, y - 17))
        pygame.draw.circle(canvas, p.color, (x, y), p.r)
    draw_player(canvas, P, camx, camy)
    for pa in parts:
        a = clamp(pa.life / pa.max, 0, 1)
        c = (int(pa.color[0] * a), int(pa.color[1] * a), int(pa.color[2] * a))
        pygame.draw.rect(canvas, c, (int(pa.x - camx), int(pa.y - camy), pa.size, pa.size))
    for t in texts:
        alpha = clamp(t.life / 0.9, 0, 1)
        c = (int(t.color[0] * alpha), int(t.color[1] * alpha), int(t.color[2] * alpha))
        text(canvas, t.v, t.x - camx, t.y - camy, t.size, c, "center")
    draw_hud(canvas)
    draw_touch(canvas)

    if shop_open:
        ov = pygame.Surface((W, H))
        ov.set_alpha(215)
        ov.fill(COL["black"])
        canvas.blit(ov, (0, 0))
        text(canvas, "МАГАЗИН", W / 2, 100, 40, COL["gold"], "center")
        text(canvas, "Золото: " + str(P.gold), W / 2, 150, 20, COL["white"], "center")
        items = [
            ("1", "Зелье лечения", 18),
            ("2", "Золотое яблоко", 35),
            ("3", "Лучшее оружие", 70),
            ("4", "Лучшая броня", 70),
            ("5", "Полное лечение", 25),
        ]
        for i, (k, name, price) in enumerate(items):
            y = 210 + i * 46
            text(canvas, k + "  " + name + " — " + str(price) + "з", W / 2 - 160, y, 18,
                 COL["green"] if P.gold >= price else COL["gray"])
        if MOBILE:
            pygame.draw.rect(canvas, (60, 55, 68), (W / 2 - 100, 470, 200, 40))
        text(canvas, "ЗАКРЫТЬ", W / 2, 479, 16, COL["white"], "center")
    if paused and not shop_open:
        ov = pygame.Surface((W, H))
        ov.set_alpha(170)
        ov.fill(COL["black"])
        canvas.blit(ov, (0, 0))
        text(canvas, "ПАУЗА", W / 2, H / 2 - 30, 44, COL["white"], "center")
        text(canvas, "Esc — продолжить", W / 2, H / 2 + 25, 18, COL["gold"], "center")
    if game_over:
        ov = pygame.Surface((W, H))
        ov.set_alpha(210)
        ov.fill(COL["black"])
        canvas.blit(ov, (0, 0))
        text(canvas, "ТЫ ПОГИБ", W / 2, 120, 50, COL["red"], "center")
        text(canvas, "Этаж " + str(floor_no) + " · убийств " + str(kills) + " · уровень " + str(P.level),
             W / 2, 195, 20, COL["white"], "center")
        if MOBILE:
            pygame.draw.rect(canvas, (60, 55, 68), (W / 2 - 130, 270, 260, 60))
            pygame.draw.rect(canvas, COL["gold"], (W / 2 - 130, 270, 260, 3))
        text(canvas, "НОВАЯ ИГРА", W / 2, 288, 22, COL["gold"], "center")


_SCALED = None
_SIZE = None


def present():
    global _SCALED, _SIZE
    size = display.get_size()
    if size == (W, H):
        display.blit(canvas, (0, 0))
    else:
        if _SIZE != size:
            _SCALED = pygame.Surface(size)
            _SIZE = size
        pygame.transform.scale(canvas, size, _SCALED)
        display.blit(_SCALED, (0, 0))
    pygame.display.flip()


def new_game(cls):
    global P, enemies, projs, pickups, parts, texts, toasts, floor_no, kills
    global floor_kills, banner, game_over, paused, shop_open, state
    P = Player(cls)
    enemies, projs, pickups, parts, texts, toasts = [], [], [], [], [], []
    floor_no, kills, floor_kills = 1, 0, 0
    banner = 0
    game_over = paused = shop_open = False
    state = "play"
    make_floor(1)
    spawn_wave(1)


def aim_nearest():
    best = None
    bd = 1e9
    for e in enemies:
        if e.dead:
            continue
        d = dst(P.x, P.y, e.x, e.y)
        if d < bd:
            bd = d
            best = e
    if best:
        P.face = math.atan2(best.y - P.y, best.x - P.x)


def use_potion():
    if P.potions > 0 and P.potion_cd <= 0 and P.hp < P.maxhp:
        P.potions -= 1
        P.potion_cd = 2.0
        P.hp = min(P.maxhp, P.hp + 22)
        sfx("apple")
        parts_add(P.x, P.y, COL["green"], 10)


def use_apple():
    if P.apples > 0 and P.potion_cd <= 0:
        P.apples -= 1
        P.potion_cd = 3.0
        P.hp = min(P.maxhp, P.hp + 16)
        P.mana = P.maxmana
        sfx("apple")
        parts_add(P.x, P.y, COL["gold"], 12)


def shop_buy(k):
    price = [18, 35, 70, 70, 25][k - 1]
    if P.gold < price:
        toast("Мало золота", COL["red"])
        return
    P.gold -= price
    if k == 1 and P.potions < 9:
        P.potions += 1
    elif k == 2:
        P.apples += 1
    elif k == 3:
        it = make_item(floor_no + 2, "weapon")
        P.equip["weapon"] = it
        P.recalc()
        toast("Оружие: " + it["name"], it["color"])
    elif k == 4:
        it = make_item(floor_no + 2, "armor")
        P.equip["armor"] = it
        P.recalc()
        toast("Броня: " + it["name"], it["color"])
    elif k == 5:
        P.hp = P.maxhp
        P.mana = P.maxmana
    sfx("loot")


if SMOKE:
    new_game(0)
    state = "play"
    attack_hold = True

running = True
while running:
    dt = min(0.05, clock.tick(FPS) / 1000.0)
    for ev in pygame.event.get():
        if ev.type == QUIT:
            running = False
        elif ev.type == KEYDOWN:
            if state == "title":
                if ev.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    new_game(ev.key - pygame.K_1)
            elif game_over:
                if ev.key == pygame.K_RETURN:
                    new_game(P.cls)
            elif ev.key == pygame.K_ESCAPE:
                if shop_open:
                    shop_open = False
                else:
                    paused = not paused
            elif ev.key == pygame.K_b:
                shop_open = not shop_open
                paused = False
            elif shop_open:
                if ev.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                    shop_buy(ev.key - pygame.K_1)
            elif ev.key == pygame.K_f and not paused:
                try:
                    pygame.display.toggle_fullscreen()
                except Exception:
                    pass
            elif not paused:
                if ev.key == pygame.K_SPACE and P.dash_cd <= 0:
                    P.dash = 0.22
                    P.dash_cd = 1.6
                    sfx("dash")
                    parts_add(P.x, P.y, COL["cyan"], 8, 100)
                elif ev.key == pygame.K_q:
                    skill()
                elif ev.key == pygame.K_r:
                    use_potion()
                elif ev.key == pygame.K_e:
                    use_apple()

        elif ev.type == MOUSEBUTTONDOWN and MOBILE:
            p = to_canvas(ev.pos)
            if state == "title":
                for i in range(3):
                    if in_rect(p, (W / 2 - 250, 260 + i * 52, 220, 44)):
                        new_game(i)
                        break
            elif game_over:
                if in_rect(p, (W / 2 - 130, 270, 260, 60)):
                    new_game(P.cls)
            elif shop_open:
                for i in range(5):
                    if in_rect(p, (W / 2 - 170, 200 + i * 46, 340, 40)):
                        shop_buy(i + 1)
                        break
                if in_rect(p, (W / 2 - 100, 470, 200, 40)):
                    shop_open = False
            elif not paused:
                hit = False
                for k, r in BTN.items():
                    if in_rect(p, r):
                        hit = True
                        if k == "dash" and P.dash_cd <= 0:
                            P.dash = 0.22
                            P.dash_cd = 1.6
                            sfx("dash")
                            parts_add(P.x, P.y, COL["cyan"], 8, 100)
                        elif k == "skill":
                            skill()
                        elif k == "potion":
                            use_potion()
                        elif k == "apple":
                            use_apple()
                        elif k == "shop":
                            shop_open = True
                            paused = False
                        break
                if not hit:
                    if dst(p[0], p[1], W - 215, H - 160) < 45:
                        attack_hold = True
                        aim_nearest()
                    elif p[0] < W * 0.45:
                        joy_id = ev.button
                        joy_origin = p
                        joy_vec = (0.0, 0.0)
                    else:
                        aim_id = ev.button
                        aim_origin = p
                        attack_hold = True
                        aim_nearest()
        elif ev.type == MOUSEMOTION and MOBILE:
            p = to_canvas(ev.pos)
            if joy_id is not None:
                dx, dy = p[0] - joy_origin[0], p[1] - joy_origin[1]
                d = math.hypot(dx, dy)
                if d > 50:
                    dx, dy = dx * 50 / d, dy * 50 / d
                joy_vec = (dx / 50, dy / 50)
            if aim_id is not None:
                dx, dy = p[0] - aim_origin[0], p[1] - aim_origin[1]
                if math.hypot(dx, dy) > 12:
                    P.face = math.atan2(dy, dx)
        elif ev.type == MOUSEBUTTONUP and MOBILE:
            joy_id = None
            aim_id = None
            joy_vec = (0.0, 0.0)
            attack_hold = False

    if SMOKE:
        smoke_frame += 1
        if smoke_frame % 25 == 0 and enemies:
            hurt_enemy(enemies[0], 999, True)
        if smoke_frame % 40 == 0:
            skill()
        if smoke_frame % 55 == 0:
            hurt_player(4)
        if smoke_frame > 320:
            break

    if state == "title":
        canvas.fill(COL["black"])
        text(canvas, "PARKOURRUNNER RPG", W / 2, 90, 44, COL["gold"], "center")
        text(canvas, "подземелье · 3 класса · лут и прокачка", W / 2, 145, 15, COL["gray"], "center")
        text(canvas, "Выбери класс:", W / 2, 210, 22, COL["white"], "center")
        cls = [
            ("1  ВОИН", "много HP, меч, урон вокруг", COL["red"]),
            ("2  ЛУЧНИК", "стрелы, криты, быстрый бег", COL["green"]),
            ("3  МАГ", "огненные шары, много маны", COL["purple"]),
        ]
        for i, (a, b, c) in enumerate(cls):
            if MOBILE:
                pygame.draw.rect(canvas, (55, 52, 64), (W / 2 - 258, 256 + i * 52, 460, 44))
                pygame.draw.rect(canvas, c, (W / 2 - 258, 256 + i * 52, 4, 44))
            text(canvas, a, W / 2 - 250, 260 + i * 52, 22, c)
            text(canvas, b, W / 2 - 110, 265 + i * 52, 14, COL["white"])
        text(canvas, "WASD — ходьба · ЛКМ — атака · Space — рывок", W / 2, 450, 14, COL["cyan"], "center")
        text(canvas, "R — зелье · E — яблоко · Q — навык · B — магазин · F — фуллскрин",
             W / 2, 476, 13, COL["cyan"], "center")
        present()
        continue

    if not paused and not shop_open and not game_over:
        update(dt)
    render()
    present()

pygame.quit()
sys.exit()
