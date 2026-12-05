# -*- coding: utf-8 -*-
"""БЕЗДНА — action-RPG с видом сверху.
Python 3 + pygame. Процедурная графика и звук, без внешних ассетов.
Порт C++-версии: сюжет на 12 этажей, 3 сложности, 10 достижений,
4 прицельные способности, сундуки, 6 кубов-баффов, 10 сердец, зоны боссов.
"""

import os
import sys
import math
import random
import array
import pygame
from pygame.locals import QUIT, KEYDOWN, MOUSEBUTTONDOWN, MOUSEBUTTONUP, MOUSEMOTION

import crashlog                      # sys.excepthook + bezdna_error.log

write_crash_log = crashlog.write

SMOKE = os.environ.get("SMOKE") == "1"
MOBILE = sys.platform == "android" or os.environ.get("MOBILE") == "1"

W, H = 960, 540
FPS = 60
AW, AH = 2000, 1400
MAX_PARTS = 240
GAME_NAME = "БЕЗДНА"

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

# 6 кубов-баффов: у каждого есть и плюс, и минус
CUBES = [
    ("КУБ СИЛЫ", "+3 силы", "-1 броня", COL["red"]),
    ("КУБ ВЕТРА", "+25 скорости, +2 силы", "-4 сердца", COL["cyan"]),
    ("КУБ КАМНЯ", "+5 брони", "-15 скорости", COL["gray"]),
    ("КУБ ЖИЗНИ", "+3 сердца", "-2 силы", COL["green"]),
    ("КУБ КРОВИ", "+12% крита, +1 сила", "-1 сердце", COL["gold"]),
    ("КУБ ТЬМЫ", "+18% крита, +10 скорости", "-2 сердца", COL["purple"]),
]

ACHS = [
    ("Первая кровь", "убить 10 врагов"),
    ("Мясник", "убить 50 врагов"),
    ("Боссолом", "убить первого босса"),
    ("Кубоман", "собрать 5 кубов"),
    ("Открывашка", "открыть 10 сундуков"),
    ("Богач", "накопить 500 золота"),
    ("Опытный", "достичь 5 уровня"),
    ("Незаметный", "пройти этаж без единого урона"),
    ("Финал", "пройти всю башню (12 этажей)"),
    ("Хардкор", "пройти башню на харде"),
]

BOSS_NAMES = ["СТРАЖ ПОДЗЕМЕЛЬЯ", "ГОРЕЦ", "ПАВШИЙ РЫЦАРЬ", "ХОЗЯИН БАШНИ"]
DIFF_NAMES = ["ЛЁГКИЙ", "СРЕДНИЙ", "ХАРД"]

# сюжет: короткие разговоры перед этажом (этажи 1..12)
STORY = {
    1: [("ТЫ", "Где я? Стены... живые."),
        ("ХРАНИТЕЛЬ", "Подземелье под башней. Ты упал сюда — и тебе повезло."),
        ("ТЫ", "Повезло? Здесь темно и воняет плесенью."),
        ("ХРАНИТЕЛЬ", "Повезло, потому что ты ещё дышишь. Внизу — сокровище."),
        ("ТЫ", "Мне не до сокровищ. Мне надо выбраться."),
        ("ХРАНИТЕЛЬ", "Наверх не ведёт ни одна лестница. Только вниз.")],
    2: [("ХРАНИТЕЛЬ", "Ты уже убил десяток тварей. Неплохо для первого часа."),
        ("ТЫ", "Они сами лезли. Я лишь махал."),
        ("ХРАНИТЕЛЬ", "Осторожнее: вторые волны бьют больнее.")],
    3: [("ХРАНИТЕЛЬ", "Здесь бродили искатели, как ты. Остались их кости."),
        ("ТЫ", "Что у них забрали?"),
        ("ХРАНИТЕЛЬ", "Всё. Даже имена.")],
    4: [("ХРАНИТЕЛЬ", "Четвёртый этаж. Дальше вход ограничен сундуками."),
        ("ТЫ", "Сундуками?"),
        ("ХРАНИТЕЛЬ", "Каждый третий ящик — ловушка. Но один из них даёт куб силы.")],
    5: [("БОСС", "ОСТАНОВИСЬ, ЖИВОЙ."),
        ("ТЫ", "Ты кто?"),
        ("БОСС", "СТРАЖ ПЯТОГО ЭТАЖА. МОЙ УДЕЛ — ДЕРЖАТЬ."),
        ("ТЫ", "Тогда держи.")],
    6: [("ХРАНИТЕЛЬ", "Ты ранен. Зелья кончаются быстрее, чем золото."),
        ("ТЫ", "Значит, буду без зелий."),
        ("ХРАНИТЕЛЬ", "Храбро. И глупо.")],
    7: [("ХРАНИТЕЛЬ", "Слышал когда-нибудь про кубы?"),
        ("ТЫ", "Нет."),
        ("ХРАНИТЕЛЬ", "Шесть штук. Каждый даёт силу — и отнимает что-то другое."),
        ("ТЫ", "Цена всегда есть. Понятно.")],
    8: [("ТЫ", "Я устал. Руки гудят."),
        ("ХРАНИТЕЛЬ", "Двух боссов ты уже прошёл. Остались единицы."),
        ("ТЫ", "Сколько внизу?"),
        ("ХРАНИТЕЛЬ", "Один. И он не спит.")],
    9: [("ХРАНИТЕЛЬ", "Здесь закопаны те, кто дошёл до конца. Не добравшись."),
        ("ТЫ", "Они сдались?"),
        ("ХРАНИТЕЛЬ", "Они остановились. Это хуже.")],
    10: [("ТЫ", "Почти."),
         ("ХРАНИТЕЛЬ", "Не «почти». Два этажа. И последний — не просто страж."),
         ("ТЫ", "Кто он?"),
         ("ХРАНИТЕЛЬ", "Хозяин башни. Тот, кто сюда скидывал.")],
    11: [("БОСС", "ТЫ ДОШЁЛ ДАЛЬШЕ ВСЕХ."),
         ("ТЫ", "Значит, я не первый."),
         ("БОСС", "ПЕРВЫЕ ЛЕЖАТ ВНИЗУ. ТЫ БУДЕШЬ ПОСЛЕДНИМ."),
         ("ТЫ", "Нет. Я буду тем, кто выйдет.")],
    12: [("ХРАНИТЕЛЬ", "Последний этаж. Дальше — только выход."),
         ("ТЫ", "Если я вернусь — кто здесь останется?"),
         ("ХРАНИТЕЛЬ", "Никто. И в этом весь смысл."),
         ("ТЫ", "Тогда закончим.")],
}

pygame.init()
pygame.display.set_caption(GAME_NAME)

try:
    display = pygame.display.set_mode((W, H), pygame.RESIZABLE)
except Exception:
    # на Android/чужих драйверах RESIZABLE может не поддержаться
    try:
        display = pygame.display.set_mode((W, H))
    except Exception:
        # и это не вышло — берём весь экран как есть
        display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
canvas = pygame.Surface((W, H))
clock = pygame.time.Clock()
FONTS = {}
GLOWS = {}


# ---------------------------------------------------------------- helpers
def fnt(size):
    if size not in FONTS:
        try:
            FONTS[size] = pygame.font.SysFont(
                "DejaVu Sans,Arial,Tahoma,Liberation Sans,Verdana", size, bold=True)
        except Exception:
            # шрифт системы недоступен (Android) — берём встроенный
            try:
                FONTS[size] = pygame.font.Font(None, size)
            except Exception:
                FONTS[size] = pygame.font.Font(None, 16)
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


def resource_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


# лого титульного экрана (если файла нет — просто не рисуем)
LOGO = None
try:
    LOGO = pygame.image.load(resource_path(os.path.join("assets", "logo.png"))).convert_alpha()
    LOGO = pygame.transform.smoothscale(LOGO, (168, 168))
except Exception:
    LOGO = None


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
            {"name": "ВОИН", "dmg": 8, "armor": 4, "crit": 0.06, "spd": 205},
            {"name": "ЛУЧНИК", "dmg": 7, "armor": 2, "crit": 0.20, "spd": 225},
            {"name": "МАГ", "dmg": 6, "armor": 1, "crit": 0.08, "spd": 200},
        ][cls]
        self.cls_name = base["name"]
        self.bdmg, self.barm = base["dmg"], base["armor"]
        self.bcrit, self.bspd = base["crit"], base["spd"]
        self.level = 1
        self.xp = 0
        self.gold = 30
        self.equip = default_items()
        self.potions = 2
        self.apples = 1
        self.atk_cd = 0.0
        self.dash_cd = 0.0
        self.dash = 0.0
        self.potion_cd = 0.0
        self.hurt = 0.0
        self.face = 0.0
        self.anim = 0.0
        self.moving = False
        self.dead = False
        # сердца (база 10), кубы меняют в обе стороны
        self.c_hearts = 0
        self.c_dmg = 0
        self.c_arm = 0
        self.c_spd = 0
        self.c_crit = 0.0
        self.buff_dmg = 0.0
        self.ab_cd = [0.0, 0.0, 0.0, 0.0]
        self.hp = 100.0
        self.mana = 30.0
        self.stam = 100.0
        self.recalc()
        self.hp = self.maxhp
        self.mana = self.maxmana

    def recalc(self):
        e = self.equip
        self.hearts = max(3, min(25, 10 + self.c_hearts))
        self.maxhp = self.hearts * 10 + e["armor"]["hp"] + e["ring"]["hp"] + (self.level - 1) * 4
        self.maxmana = 30 + (self.level - 1) * 4 + (70 if self.cls == 2 else 0)
        self.dmg = (self.bdmg + e["weapon"]["dmg"] + e["ring"]["dmg"] +
                    (self.level - 1) * 1.3 + self.c_dmg + self.buff_dmg)
        self.armor = self.barm + e["armor"]["armor"] + e["ring"]["armor"] + self.c_arm
        self.crit = min(0.75, self.bcrit + e["weapon"]["crit"] + e["ring"]["crit"] + self.c_crit)
        self.speed = max(120.0, self.bspd + e["ring"]["spd"] + self.c_spd)
        self.hp = min(getattr(self, "hp", self.maxhp), self.maxhp)
        self.mana = min(getattr(self, "mana", self.maxmana), self.maxmana)


class Enemy:
    def __init__(self, kind, x, y, floor, boss=False, e_hp=1.0, e_dmg=1.0):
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
        self.slow = 0.0
        # боссовые способности: телеграф -> исполнение
        self.pattern = 0
        self.tell = 0.0
        self.charge = 0.0
        self.charge_dmg = 0.0
        self.ab_cd = 2.5 if boss else 0.0
        k = 1 + (floor - 1) * 0.22
        data = {
            "slime": (20, 62, 5, 15, 0, (95, 205, 110)),
            "skeleton": (16, 92, 5, 15, 260, (225, 225, 235)),
            "orc": (42, 70, 9, 19, 0, (110, 175, 95)),
            "mage": (22, 82, 7, 14, 300, (185, 110, 240)),
            "boss": (170, 66, 15, 30, 250, (240, 80, 70)),
        }[kind]
        if boss:
            self.maxhp = (170 + floor * 8) * (1.0 + floor * 0.05) * e_hp
            self.dmg = 15 * (1 + floor * 0.22) * e_dmg
            self.speed = 66
        else:
            self.maxhp = data[0] * k * e_hp
            self.dmg = data[2] * k * e_dmg
            self.speed = data[1]
        self.hp = self.maxhp
        self.r = data[3]
        self.range = data[4]
        self.color = data[5]
        self.gold = int((3 + floor * 1.3) * (3 if boss else 1))
        self.xp = int((9 + floor * 3) * (4 if boss else 1))


class Proj:
    def __init__(self, x, y, ang, speed, dmg, friendly, color, kind="arrow",
                 life=1.8, crit=False, pierce=0, slow_t=0.0):
        self.x, self.y = x, y
        self.vx = math.cos(ang) * speed
        self.vy = math.sin(ang) * speed
        self.dmg = dmg
        self.friendly = friendly
        self.color = color
        self.kind = kind
        self.life = life
        self.crit = crit
        self.pierce = pierce
        self.slow_t = slow_t
        self.hit_t = 0.0
        self.r = 8 if kind == "fire" else 3
        self.dead = False


class Pickup:
    def __init__(self, x, y, kind, item=None, amount=1, life=22.0):
        self.x, self.y = x, y
        self.kind = kind  # gold / potion / apple / item / cube
        self.item = item
        self.amount = amount
        self.life = life
        self.dead = False
        self.anim = random.random() * 6


class Chest:
    def __init__(self, x, y, tier):
        self.x, self.y = x, y
        self.tier = tier  # 0 обычный, 1 редкий, 2 легендарный
        self.opened = False
        self.anim = random.random() * 6


class Zone:
    def __init__(self, x, y, r, life, kind):
        self.x, self.y, self.r = x, y, r
        self.life = life
        self.kind = kind  # 0 метеор, 1 шипы, 2 огненная волна
        self.tick = 0.0
        self.hit = False
        self.dead = False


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
P = None
enemies = []
projs = []
pickups = []
parts = []
texts = []
toasts = []
walls = []
torches = []
chests = []
zones = []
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
state = "title"  # title / class / ach / play / dialog / win
smoke_frame = 0

# сложность: 0 лёгкий, 1 средний, 2 хард
diff = 1
sel_cls = 0

# сюжет и разговоры
dlg = []
dlg_i = 0
dlg_t = 0.0
story_step = 1
npc_name = ""
after_dialog = "play"

# достижения
ach = [False] * 10
cubes_got = 0
chests_got = 0
no_hit_floor = True
ach_popup = 0.0
ach_popup_name = ""

# финал
win_t = 0.0

# способности и баффы
AB_MAX = [4.0, 5.0, 7.0, 15.0]
buff_t = 0.0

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


def view_fit():
    """Вписывает логическое поле 960x540 в экран без искажений.

    Возвращает (масштаб, смещение_x, смещение_y). На телефоне с экраном
    20:9 картинка больше не растягивается — по краям чёрные поля.
    """
    dw, dh = display.get_size()
    if (dw, dh) == (W, H):
        return 1.0, 0.0, 0.0
    s = min(dw / float(W), dh / float(H))
    return s, (dw - W * s) / 2.0, (dh - H * s) / 2.0


def to_canvas(pos):
    """Экранные координаты (мышь/палец) -> координаты игрового поля."""
    s, ox, oy = view_fit()
    if s == 1.0:
        return pos
    x, y = pos
    return (x - ox) / s, (y - oy) / s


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
    global walls, torches, BG, chests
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

    # сундуки: 2-4 штуки на этаж, шанс редкости при генерации
    chests = []
    for _ in range(2 + rnd.randrange(3)):
        for _t in range(60):
            x = random.uniform(90, AW - 90)
            y = random.uniform(90, AH - 90)
            if blocked(x, y, 26):
                continue
            if dst(x, y, AW / 2, AH / 2) < 200:
                continue
            q = random.random()
            tier = 2 if q > 0.90 else (1 if q > 0.68 else 0)
            chests.append(Chest(x, y, tier))
            break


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
    cnt = min(16, 3 + n * 2)
    e_hp = [0.75, 1.0, 1.45][diff]
    e_dmg = [0.65, 1.0, 1.40][diff]
    if diff == 0:
        cnt = max(3, cnt - 2)
    if diff == 2:
        cnt = min(20, cnt + 2)
    boss_floor = (n % 5 == 0)
    # цель достижима: убийств меньше, чем спавнится (+1 за босса)
    floor_goal = max(4, cnt - 2) + (1 if boss_floor else 0)
    for i in range(cnt):
        kind = random.choices(["slime", "skeleton", "orc", "mage"], [40, 25, 20, 15])[0]
        x, y = spawn_point()
        enemies.append(Enemy(kind, x, y, n, False, e_hp, e_dmg))
    if boss_floor:
        x, y = spawn_point()
        boss = Enemy("boss", x, y, n, True, e_hp, e_dmg)
        boss.gold = 40 + n * 4
        boss.xp = 60 + n * 12
        enemies.append(boss)
        banner_msg("БОСС: " + BOSS_NAMES[(n // 5 - 1) % 4], COL["red"])
    else:
        banner_msg("ЭТАЖ " + str(n), COL["gold"])


def banner_msg(v, color):
    global banner, banner_text
    banner = 2.4
    banner_text = v
    toast(v, color)


# ---------------------------------------------------------------- сюжет
def start_dlg(lines, npc, after):
    global dlg, dlg_i, dlg_t, npc_name, after_dialog, state
    if not lines:
        return
    dlg = list(lines)
    dlg_i = 0
    dlg_t = 0.0
    npc_name = npc
    after_dialog = after
    state = "dialog"


# ---------------------------------------------------------------- ачивки
def unlock_ach(i):
    global ach_popup, ach_popup_name
    if i < 0 or i >= 10 or ach[i]:
        return
    ach[i] = True
    ach_popup = 4.0
    ach_popup_name = ACHS[i][0]
    toast("АЧИВКА: " + ACHS[i][0], COL["gold"])
    sfx("level")


def ach_count():
    return sum(1 for a in ach if a)


def check_ach():
    if kills >= 10:
        unlock_ach(0)
    if kills >= 50:
        unlock_ach(1)
    if cubes_got >= 5:
        unlock_ach(3)
    if chests_got >= 10:
        unlock_ach(4)
    if P.gold >= 500:
        unlock_ach(5)
    if P.level >= 5:
        unlock_ach(6)


# ---------------------------------------------------------------- кубы
def apply_cube(idx):
    global cubes_got
    if idx < 0 or idx >= 6:
        return
    cubes_got += 1
    if idx == 0:
        P.c_dmg += 3
        P.c_arm -= 1
    elif idx == 1:
        P.c_spd += 25
        P.c_dmg += 2
        P.c_hearts -= 4
    elif idx == 2:
        P.c_arm += 5
        P.c_spd -= 15
    elif idx == 3:
        P.c_hearts += 3
        P.c_dmg -= 2
    elif idx == 4:
        P.c_crit += 0.12
        P.c_dmg += 1
        P.c_hearts -= 1
    else:
        P.c_crit += 0.18
        P.c_spd += 10
        P.c_hearts -= 2
    P.recalc()
    P.hp = min(P.maxhp, P.hp + 10)
    name, good, bad, col = CUBES[idx]
    toast(name + ": " + good + " / " + bad, col)
    float_text(P.x, P.y - 34, good, col, 16)
    float_text(P.x, P.y - 52, bad, COL["red"], 14)
    sfx("level")
    parts_add(P.x, P.y, col, 26, 240)
    check_ach()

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
    if e.boss:
        unlock_ach(2)
        pickups.append(Pickup(e.x + 22, e.y, "cube", amount=random.randrange(6), life=40.0))
        toast("БОСС ПАЛ — КУБ ВЫПАЛ", COL["gold"])
    if P.level * 100 <= P.xp:
        level_up()


def level_up():
    global banner, banner_text
    while P.level * 100 <= P.xp:
        P.level += 1
        P.recalc()
        P.hp = P.maxhp
        P.mana = P.maxmana
    banner = 1.8
    banner_text = "УРОВЕНЬ " + str(P.level)
    toast("Новый уровень! +HP +урон", COL["green"])
    sfx("level")
    parts_add(P.x, P.y, COL["gold"], 24, 220)
    check_ach()


def hurt_player(dmg, kx=0.0, ky=0.0):
    global shake, game_over, no_hit_floor
    if P.dead or game_over or shop_open or paused or state != "play":
        return
    dmg = max(1.0, dmg * (1 - min(0.6, P.armor * 0.035)))
    P.hp -= dmg
    P.hurt = 0.3
    no_hit_floor = False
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


def shoot(x, y, ang, speed, dmg, friendly, color, kind="arrow",
          crit=False, pierce=0, slow_t=0.0):
    projs.append(Proj(x, y, ang, speed, dmg, friendly, color, kind, 1.8, crit, pierce, slow_t))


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
        shoot(P.x, P.y, face, 430, dmg, True, COL["purple"], "fire", crit)
        parts_add(P.x + math.cos(face) * 20, P.y + math.sin(face) * 20, COL["purple"], 3, 80)
        return
    if P.cls == 1:
        sfx("shoot")
        shoot(P.x, P.y, face, 620, dmg, True, COL["white"], "arrow", crit)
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


# ---------------------------------- способности: 4 прицельные, без телепорта
# Целятся туда, куда смотрит игрок (P.face). Стоимость — стамина, у мага мана.
def use_ability(i):
    global hitmark, buff_t
    if i < 0 or i > 3 or P.dead or P.ab_cd[i] > 0:
        return
    mage = (P.cls == 2)
    cost = [18, 22, 26, 0][i]
    if cost > 0:
        if mage:
            if P.mana < cost:
                float_text(P.x, P.y - 26, "НЕТ МАНЫ", COL["blue"], 12)
                return
            P.mana -= cost
        else:
            if P.stam < cost:
                float_text(P.x, P.y - 26, "НЕТ СИЛЫ", COL["gold"], 12)
                return
            P.stam -= cost
    P.ab_cd[i] = AB_MAX[i]
    sfx("skill")
    a = P.face

    if i == 0:
        # ВЕЕР: конус рубки перед собой, попадает по всем в угле
        rng, half = 150, 1.15
        any_hit = False
        for e in enemies:
            if e.dead:
                continue
            d = dst(P.x, P.y, e.x, e.y)
            if d > rng + e.r:
                continue
            ea = math.atan2(e.y - P.y, e.x - P.x)
            if angle_diff(ea, a) > half:
                continue
            hurt_enemy(e, P.dmg * 1.7, False, False, math.cos(ea), math.sin(ea))
            any_hit = True
        for k in range(12):
            sa = a + random.uniform(-half, half)
            sd = random.uniform(30, rng)
            parts_add(P.x + math.cos(sa) * sd, P.y + math.sin(sa) * sd, COL["white"], 1, 30)
        if any_hit:
            hitmark = 0.2
        float_text(P.x, P.y - 34, "ВЕЕР", COL["white"], 15)
    elif i == 1:
        # ЗАЛП: три стрелы по курсору, пробивают по 2 врагов
        for k in range(-1, 2):
            shoot(P.x, P.y, a + k * 0.14, 640, P.dmg * 1.15, True, COL["gold"], "arrow", True, 2)
        sfx("shoot")
        float_text(P.x, P.y - 34, "ЗАЛП", COL["gold"], 15)
    elif i == 2:
        # ГРАНАТА: снаряд по курсору, при попадании вешает замедление
        shoot(P.x, P.y, a, 460, P.dmg * 0.9, True, COL["cyan"], "fire", False, 0, 3.5)
        sfx("shoot")
        float_text(P.x, P.y - 34, "ГРАНАТА", COL["cyan"], 15)
    else:
        # КЛИЧ: бафф силы на 6 сек + лечение
        P.buff_dmg = 6
        P.recalc()
        buff_t = 6.0
        P.hp = min(P.maxhp, P.hp + P.maxhp * 0.12)
        parts_add(P.x, P.y, COL["orange"], 26, 220)
        float_text(P.x, P.y - 34, "КЛИЧ +6 СИЛЫ", COL["orange"], 16)


# ---------------------------------------------------------------- сундуки
def open_chest(c):
    global chests_got
    if c.opened:
        return
    c.opened = True
    chests_got += 1
    sfx("loot")
    col = COL["gold"] if c.tier == 2 else (COL["blue"] if c.tier == 1 else COL["gray"])
    parts_add(c.x, c.y, col, 18, 180)
    # таблица шансов по тиру: золото, зелье, яблоко, предмет, куб
    tbl = [[45, 25, 15, 10, 5],
           [35, 25, 15, 15, 10],
           [25, 20, 15, 25, 15]]
    roll = random.randrange(100)
    acc = 0
    pick = 0
    for k in range(5):
        acc += tbl[c.tier][k]
        if roll < acc:
            pick = k
            break
    if pick == 0:
        g = (14 + floor_no * 5) * (c.tier + 1)
        P.gold += g
        float_text(c.x, c.y - 26, "+" + str(g) + " золота", COL["gold"], 16)
    elif pick == 1:
        pickups.append(Pickup(c.x - 14, c.y, "potion", life=25.0))
        float_text(c.x, c.y - 26, "зелье", COL["green"], 16)
    elif pick == 2:
        pickups.append(Pickup(c.x + 14, c.y, "apple", life=25.0))
        float_text(c.x, c.y - 26, "яблоко", COL["gold"], 16)
    elif pick == 3:
        it = make_item(floor_no + c.tier)
        pickups.append(Pickup(c.x, c.y - 14, "item", it, life=25.0))
        float_text(c.x, c.y - 26, it["name"], it["color"], 15)
    else:
        cube = random.randrange(6)
        pickups.append(Pickup(c.x, c.y - 14, "cube", amount=cube, life=40.0))
        float_text(c.x, c.y - 26, CUBES[cube][0], CUBES[cube][3], 15)
    tier_name = ["ОБЫЧНЫЙ", "РЕДКИЙ", "ЛЕГЕНДАРНЫЙ"][c.tier]
    toast("Сундук [" + tier_name + "]", col)
    check_ach()


def near_chest():
    best = None
    bd = 48
    for c in chests:
        if c.opened:
            continue
        d = dst(P.x, P.y, c.x, c.y)
        if d < bd:
            bd = d
            best = c
    return best

def use_potion():
    if P.potions > 0 and P.potion_cd <= 0 and P.hp < P.maxhp:
        P.potions -= 1
        P.potion_cd = 2.0
        P.hp = min(P.maxhp, P.hp + 22)
        sfx("loot")
        parts_add(P.x, P.y, COL["green"], 10)


def use_apple():
    if P.apples > 0 and P.potion_cd <= 0:
        P.apples -= 1
        P.potion_cd = 3.0
        P.hp = min(P.maxhp, P.hp + 16)
        P.mana = P.maxmana
        sfx("loot")
        parts_add(P.x, P.y, COL["gold"], 12)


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


def do_dash():
    P.dash = 0.22
    P.dash_cd = 1.6
    sfx("dash")
    parts_add(P.x, P.y, COL["cyan"], 8, 100)


# ---------------------------------------------------------------- update
def update(dt):
    global shake, hitmark, banner, floor_no, floor_kills, buff_t
    global state, win_t, ach_popup, no_hit_floor, story_step
    shake = max(0, shake - dt * 26)
    hitmark = max(0, hitmark - dt)
    banner = max(0, banner - dt)
    ach_popup = max(0, ach_popup - dt)
    P.atk_cd = max(0, P.atk_cd - dt)
    P.dash_cd = max(0, P.dash_cd - dt)
    for i in range(4):
        P.ab_cd[i] = max(0, P.ab_cd[i] - dt)
    if buff_t > 0:
        buff_t -= dt
        if buff_t <= 0:
            P.buff_dmg = 0
            P.recalc()
            float_text(P.x, P.y - 34, "клич кончился", COL["gray"], 13)
    P.potion_cd = max(0, P.potion_cd - dt)
    P.dash = max(0, P.dash - dt)
    P.hurt = max(0, P.hurt - dt)
    P.stam = min(100, P.stam + dt * 14)
    P.mana = min(P.maxmana, P.mana + dt * 3.5)
    P.anim += dt

    keys = pygame.key.get_pressed()
    mx, my = to_canvas(pygame.mouse.get_pos())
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
        if e.slow > 0:
            e.slow -= dt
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
        espeed = e.speed * (0.45 if e.slow > 0 else 1.0)

        # --- боссовые паттерны: телеграф -> исполнение
        if e.boss:
            e.ab_cd -= dt
            if e.tell > 0:
                e.tell -= dt
                espeed = 0  # во время телеграфа замирает
                if e.tell <= 0:
                    e.tell = 0
                    if e.pattern == 0:
                        # метеор: зона под игроком, через 0.9с взрыв
                        zx = clamp(P.x + random.uniform(-20, 20), 60, AW - 60)
                        zy = clamp(P.y + random.uniform(-20, 20), 60, AH - 60)
                        zones.append(Zone(zx, zy, 75, 0.9, 0))
                    elif e.pattern == 1:
                        # веер снарядов
                        for k in range(-3, 4):
                            shoot(e.x, e.y, math.atan2(dy, dx) + k * 0.22, 300,
                                  e.dmg * 0.8, False, COL["red"])
                    else:
                        # рывок на игрока
                        e.charge = 0.55
                        e.charge_dmg = e.dmg * 1.4
                    sfx("shoot")
                    e.ab_cd = 4.5
            elif e.charge > 0:
                e.charge -= dt
                espeed = e.speed * 3.6
                ex, ey = ux, uy
                if d < e.r + P.r + 8:
                    hurt_player(e.charge_dmg, ux, uy)
                    e.charge = 0
                    e.ab_cd = 4.5
                if random.random() < dt * 20:
                    parts_add(e.x, e.y, COL["red"], 1, 60)
            elif e.ab_cd <= 0:
                e.pattern = random.randrange(3)
                e.tell = 0.75
                float_text(e.x, e.y - e.r - 24, "!", COL["gold"], 26)

        if e.range and not (e.boss and e.charge > 0):
            if d < 190:
                ex, ey = -ux, -uy
            elif d < 300:
                ex, ey = -uy * 0.7, ux * 0.7
        elif not (e.boss and (e.tell > 0 or e.charge > 0)):
            ex = ux * 0.85 + (-uy) * math.sin(e.anim * 2 + e.r) * 0.25
            ey = uy * 0.85 + ux * math.sin(e.anim * 2 + e.r) * 0.25
        move(e, (ex * espeed + e.kbx) * dt, (ey * espeed + e.kby) * dt)
        e.kbx *= 0.85
        e.kby *= 0.85
        if e.cd <= 0:
            if e.range and d < e.range:
                e.cd = 0.85 if e.boss else 1.55
                c = COL["purple"] if e.kind == "mage" else (COL["red"] if e.boss else COL["white"])
                shoot(e.x, e.y, math.atan2(dy, dx) + random.uniform(-0.09, 0.09),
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

    # снаряды
    for i in range(len(projs) - 1, -1, -1):
        p = projs[i]
        p.x += p.vx * dt
        p.y += p.vy * dt
        p.life -= dt
        p.hit_t = max(0, p.hit_t - dt)
        gone = p.life <= 0 or blocked(p.x, p.y, p.r)
        if not gone and p.friendly:
            for e in enemies:
                if e.dead:
                    continue
                if dst(p.x, p.y, e.x, e.y) < e.r + p.r:
                    a = math.atan2(p.vy, p.vx)
                    hurt_enemy(e, p.dmg, p.crit, p.kind == "fire", math.cos(a), math.sin(a))
                    if p.slow_t > 0 and not e.dead:
                        e.slow = max(e.slow, p.slow_t)
                        float_text(e.x, e.y - e.r - 16, "замедлен", COL["cyan"], 13)
                        parts_add(e.x, e.y, COL["cyan"], 6, 90)
                    hitmark = 0.18
                    if p.pierce > 0 and p.hit_t <= 0:
                        p.pierce -= 1
                        p.hit_t = 0.12
                    else:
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

    # зоны боссов: метеоры, шипы, огненная волна
    for z in list(zones):
        z.life -= dt
        z.tick -= dt
        if z.kind == 0:
            if z.life <= 0:
                z.dead = True
                parts_add(z.x, z.y, COL["orange"], 34, 300)
                shake = max(shake, 7)
                sfx("hurt")
                if dst(P.x, P.y, z.x, z.y) < z.r + P.r:
                    hurt_player(16 + floor_no * 1.5)
        elif z.kind == 1:
            if dst(P.x, P.y, z.x, z.y) < z.r + P.r and z.tick <= 0:
                z.tick = 0.6
                hurt_player(5 + floor_no * 0.6)
            if z.life <= 0:
                z.dead = True
        elif z.kind == 2:
            z.r += 140 * dt
            if not z.hit and dst(P.x, P.y, z.x, z.y) < z.r + P.r:
                z.hit = True
                hurt_player(12 + floor_no)
            if z.life <= 0:
                z.dead = True
        if z.dead:
            zones.remove(z)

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
            elif pk.kind == "cube":
                apply_cube(pk.amount)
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
        if no_hit_floor:
            unlock_ach(7)
        check_ach()
        if floor_no >= 12:
            unlock_ach(8)
            if diff == 2:
                unlock_ach(9)
            state = "win"
            win_t = 0.0
            return
        floor_no += 1
        floor_kills = 0
        no_hit_floor = True
        P.hp = min(P.maxhp, P.hp + P.maxhp * 0.3)
        P.mana = P.maxmana
        enemies.clear()
        projs.clear()
        zones.clear()
        make_floor(floor_no)
        P.x, P.y = AW / 2, AH / 2
        spawn_wave(floor_no)
        s = STORY.get(floor_no, [])
        if s and floor_no > story_step:
            story_step = floor_no
            start_dlg(s, "ЭТАЖ " + str(floor_no), "play")
    check_ach()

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
        pygame.draw.line(s, (110, 80, 60), (x + 10, y + 10 + bob, ), (x + 13, y - 12 + bob), 3)
        pygame.draw.circle(s, COL["cyan"], (x + 13, y - 13 + bob), 4)
    else:
        w = 26 if e.boss else 20
        pygame.draw.rect(s, COL["black"], (x - w // 2, y - w // 2 + bob, w, w))
        pygame.draw.rect(s, col, (x - w // 2 + 2, y - w // 2 + 2 + bob, w - 4, w - 4))
        pygame.draw.rect(s, (max(0, col[0] - 40), max(0, col[1] - 40), max(0, col[2] - 40)),
                         (x - w // 2 + 4, y + 2 + bob, w - 8, w // 2 - 6))
        pygame.draw.rect(s, (240, 220, 180), (x - 7, y - 7 + bob, 4, 4))
        pygame.draw.rect(s, (240, 220, 180), (x + 3, y - 7 + bob, 4, 4))
        if e.boss:
            pygame.draw.polygon(s, (250, 210, 120), [(x - 12, y - 12), (x - 18, y - 26), (x - 5, y - 14)])
            pygame.draw.polygon(s, (250, 210, 120), [(x + 12, y - 12), (x + 18, y - 26), (x + 5, y - 14)])
            pygame.draw.rect(s, (90, 60, 55), (x + 13, y - 4 + bob, 24, 7))
    # замедление
    if e.slow > 0:
        pygame.draw.circle(s, COL["cyan"], (x, y), r + 4, 1)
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


def draw_heart(s, x, y, fill, size):
    # fill 0..1 — целое/половинчатое сердце
    c = COL["red"] if fill >= 1.0 else ((150, 55, 60) if fill > 0 else (58, 40, 46))
    pygame.draw.circle(s, c, (int(x - size * 0.35), int(y - size * 0.25)), int(size * 0.42))
    pygame.draw.circle(s, c, (int(x + size * 0.35), int(y - size * 0.25)), int(size * 0.42))
    pygame.draw.polygon(s, c, [(x - size * 0.78, y), (x + size * 0.78, y), (x, y + size * 0.85)])
    if 0.0 < fill < 1.0:
        # половинка: правая часть тёмная
        dk = (58, 40, 46)
        pygame.draw.circle(s, dk, (int(x + size * 0.35), int(y - size * 0.25)), int(size * 0.42))
        pygame.draw.polygon(s, dk, [(x, y - size * 0.05), (x + size * 0.78, y), (x, y + size * 0.85)])


def draw_hud(s):
    # сердца
    for i in range(P.hearts):
        fill = clamp((P.hp - i * 10) / 10.0, 0, 1)
        draw_heart(s, 22 + i * 24, 20, fill, 16)
    text(s, str(int(P.hp)) + "/" + str(int(P.maxhp)), 12, 34, 12, COL["white"])
    bar(s, 12, 50, 210, 10, P.mana, P.maxmana, COL["blue"])
    bar(s, 12, 64, 210, 8, P.stam, 100, COL["gold"])
    need = P.level * 100
    bar(s, 12, 78, 210, 8, P.xp % need, need, COL["green"], "LVL " + str(P.level))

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
    for c in chests:
        if not c.opened:
            pygame.draw.rect(s, COL["gold"], (mx + c.x * sx - 1, my + c.y * sy - 1, 3, 3))
    for e in enemies:
        if e.dead:
            continue
        pygame.draw.rect(s, COL["red"] if not e.boss else COL["orange"],
                         (mx + e.x * sx - 2, my + e.y * sy - 2, 4, 4))
    pygame.draw.rect(s, COL["green"], (mx + P.x * sx - 2, my + P.y * sy - 2, 4, 4))

    # хотбар способностей 1-4
    bw = 62
    bx, by = W / 2 - bw * 2 - 40, H - 68
    slots = [("ВЕЕР", "1", COL["white"], "18ст"),
             ("ЗАЛП", "2", COL["gold"], "22ст"),
             ("ГРАНАТА", "3", COL["cyan"], "26ст"),
             ("КЛИЧ", "4", COL["orange"], "беспл")]
    for i, (lab, key, col, cost) in enumerate(slots):
        x = bx + i * bw
        pygame.draw.rect(s, COL["black"], (x - 2, by - 2, bw + 4, bw + 4))
        pygame.draw.rect(s, (56, 52, 64), (x, by, bw, bw))
        pygame.draw.rect(s, col, (x + 6, by + 8, bw - 12, bw - 12))
        pygame.draw.rect(s, (30, 28, 36), (x + 8, by + 10, bw - 16, bw - 16))
        text(s, key, x + bw / 2, by + 16, 18, COL["white"], "center")
        text(s, lab, x + bw / 2, by + 38, 9, COL["white"], "center")
        text(s, cost, x + bw / 2, by + 50, 9, COL["gray"], "center")
        if P.ab_cd[i] > 0:
            f = clamp(P.ab_cd[i] / AB_MAX[i], 0, 1)
            ov = pygame.Surface((bw, int(bw * f)), pygame.SRCALPHA)
            ov.fill((12, 12, 16, 200))
            s.blit(ov, (x, by))
            text(s, str(round(P.ab_cd[i], 1)), x + bw / 2, by + 22, 15, COL["cyan"], "center")
    tx = bx + bw * 4 + 14
    text(s, "R  ЗЕЛЬЕ x" + str(P.potions), tx, by + 8, 13, COL["green"])
    text(s, "E  ЯБЛОКО x" + str(P.apples), tx, by + 26, 13, COL["gold"])
    text(s, "SPACE  РЫВОК", tx, by + 44, 13, COL["cyan"])
    if P.dash_cd > 0:
        text(s, str(round(P.dash_cd, 1)), tx + 130, by + 44, 13, COL["gray"])
    if buff_t > 0:
        text(s, "КЛИЧ " + str(int(buff_t)) + "с", W / 2, by - 20, 14, COL["orange"], "center")

    # экипировка
    text(s, "ЭКИПИРОВКА", 12, 96, 12, COL["gray"])
    yy = 113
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
        "dash": ("РЫВОК", COL["cyan"]), "skill": ("ВЕЕР", COL["white"]),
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


def overlay(s, alpha):
    ov = pygame.Surface((W, H))
    ov.set_alpha(alpha)
    ov.fill(COL["black"])
    s.blit(ov, (0, 0))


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

    # сундуки
    for c in chests:
        x, y = int(c.x - camx), int(c.y - camy)
        if x < -50 or x > W + 50 or y < -50 or y > H + 50:
            continue
        tc = COL["gold"] if c.tier == 2 else (COL["blue"] if c.tier == 1 else (150, 110, 70))
        if not c.opened and c.tier > 0:
            gl = 0.5 + 0.5 * math.sin(P.anim * 3 + c.x)
            srf = pygame.Surface((56, 56), pygame.SRCALPHA)
            col_a = (tc[0], tc[1], tc[2], int(40 * gl))
            pygame.draw.circle(srf, col_a, (28, 28), 24)
            canvas.blit(srf, (x - 28, y - 28))
        pygame.draw.rect(canvas, COL["black"], (x - 16, y - 4, 32, 20))
        pygame.draw.rect(canvas, (70, 60, 50) if c.opened else tc, (x - 14, y - 2, 28, 16))
        pygame.draw.rect(canvas, (55, 48, 42) if c.opened else tc, (x - 14, y - 12, 28, 12))
        pygame.draw.rect(canvas, COL["black"], (x - 16, y - 14, 32, 32), 1)
        if not c.opened:
            pygame.draw.rect(canvas, COL["gold"], (x - 3, y - 6, 6, 8))
            if dst(P.x, P.y, c.x, c.y) < 48:
                text(canvas, "E", x, y - 34, 16, COL["gold"], "center")
                text(canvas, "сундук", x, y - 50, 11, COL["white"], "center")

    # зоны боссов
    for z in zones:
        x, y = int(z.x - camx), int(z.y - camy)
        if z.kind == 0:
            f = clamp(1.0 - z.life / 0.9, 0, 1)
            srf = pygame.Surface((z.r * 2, z.r * 2), pygame.SRCALPHA)
            pygame.draw.circle(srf, (250, 150, 55, 60), (z.r, z.r), int(z.r * f))
            canvas.blit(srf, (x - z.r, y - z.r))
            pygame.draw.circle(canvas, (250, 150, 55), (x, y), z.r, 1)
            pygame.draw.circle(canvas, COL["white"], (x, y), int(z.r * f), 1)
        elif z.kind == 1:
            srf = pygame.Surface((z.r * 2, z.r * 2), pygame.SRCALPHA)
            pygame.draw.circle(srf, (120, 122, 132, 45), (z.r, z.r), z.r)
            canvas.blit(srf, (x - z.r, y - z.r))
            for i in range(8):
                a = i * 0.785
                sx = x + int(math.cos(a) * z.r * 0.6)
                sy = y + int(math.sin(a) * z.r * 0.6)
                pygame.draw.polygon(canvas, (170, 172, 182),
                                    [(sx - 5, sy + 5), (sx + 5, sy + 5), (sx, sy - 8)])
        else:
            pygame.draw.circle(canvas, COL["orange"], (x, y), z.r, 2)
            srf = pygame.Surface((z.r * 2, z.r * 2), pygame.SRCALPHA)
            pygame.draw.circle(srf, (250, 150, 55, 35), (z.r, z.r), z.r)
            canvas.blit(srf, (x - z.r, y - z.r))

    # лут
    for pk in pickups:
        x, y = int(pk.x - camx), int(pk.y - camy)
        b = 1 + 0.18 * math.sin(pk.anim * 5)
        if pk.kind == "cube":
            c = CUBES[clamp(pk.amount, 0, 5)][3]
        elif pk.kind == "item":
            c = pk.item["color"] if pk.item else COL["white"]
        else:
            c = {"gold": COL["gold"], "potion": COL["green"], "apple": COL["red"]}[pk.kind]
        canvas.blit(glow(c, 44), (x - 22, y - 22))
        pygame.draw.rect(canvas, c, (int(x - 6 * b), int(y - 6 * b), int(12 * b), int(12 * b)))
        pygame.draw.rect(canvas, (35, 30, 40), (int(x - 4 * b), int(y - 4 * b), int(8 * b), int(8 * b)))
        lab = {"gold": "$", "potion": "+", "apple": "Я", "item": "★", "cube": "К"}[pk.kind]
        text(canvas, lab, x, y - 18, 12, c, "center")
        if pk.kind == "cube":
            text(canvas, CUBES[clamp(pk.amount, 0, 5)][0], x, y - 32, 10, c, "center")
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
        overlay(canvas, 215)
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
        overlay(canvas, 170)
        text(canvas, "ПАУЗА", W / 2, H / 2 - 30, 44, COL["white"], "center")
        text(canvas, "Esc — продолжить", W / 2, H / 2 + 25, 18, COL["gold"], "center")
    if game_over:
        overlay(canvas, 210)
        text(canvas, "ТЫ ПОГИБ", W / 2, 120, 50, COL["red"], "center")
        text(canvas, "Этаж " + str(floor_no) + " · убийств " + str(kills) + " · уровень " + str(P.level),
             W / 2, 195, 20, COL["white"], "center")
        text(canvas, "Режим: " + DIFF_NAMES[diff], W / 2, 228, 16, COL["gray"], "center")
        if MOBILE:
            pygame.draw.rect(canvas, (60, 55, 68), (W / 2 - 130, 270, 260, 60))
            pygame.draw.rect(canvas, COL["gold"], (W / 2 - 130, 270, 260, 3))
        text(canvas, "НОВАЯ ИГРА" if MOBILE else "Enter — новая игра",
             W / 2, 288, 22, COL["gold"], "center")

    # диалог: плашка снизу, текст печатается по буквам
    if state == "dialog" and dlg_i < len(dlg):
        bx, by = 60, H - 150
        bw2, bh2 = W - 120, 118
        pygame.draw.rect(canvas, COL["black"], (bx - 4, by - 4, bw2 + 8, bh2 + 8))
        pygame.draw.rect(canvas, (22, 20, 28), (bx, by, bw2, bh2))
        pygame.draw.rect(canvas, COL["gold"], (bx, by, bw2, bh2), 1)
        who, line = dlg[dlg_i]
        wc = COL["cyan"] if who == "ТЫ" else (COL["red"] if who == "БОСС" else COL["gold"])
        pygame.draw.rect(canvas, (35, 32, 42), (bx + 10, by + 10, 150, 30))
        text(canvas, who, bx + 20, by + 16, 16, wc)
        nchars = int(dlg_t * 42)
        shown = line[:min(nchars, len(line))]
        text(canvas, shown, bx + 175, by + 16, 17, COL["white"])
        if nchars >= len(line):
            if int(pygame.time.get_ticks() / 500) % 2 == 0:
                text(canvas, "E / Пробел / клик — дальше", bx + bw2 - 260, by + bh2 - 26, 13, COL["gray"])
            text(canvas, str(dlg_i + 1) + "/" + str(len(dlg)), bx + bw2 - 50, by + 10, 13, COL["gray"])

    # попап ачивки
    if ach_popup > 0:
        a = clamp(ach_popup, 0, 1)
        pw = 340
        px, py = W - pw - 14, 14
        srf = pygame.Surface((pw, 54), pygame.SRCALPHA)
        srf.fill((40, 34, 20, int(230 * a)))
        canvas.blit(srf, (px, py))
        pygame.draw.rect(canvas, COL["gold"], (px, py, pw, 54), 1)
        ca = lambda c: (c[0], c[1], int(c[2] * a))
        text(canvas, "ДОСТИЖЕНИЕ!", px + 14, py + 8, 13, (255, 202, int(72 * a)))
        text(canvas, ach_popup_name, px + 14, py + 26, 17,
             (int(240 * a), int(240 * a), int(245 * a)))

# ---------------------------------------------------------------- new game
def new_game(cls):
    global P, enemies, projs, pickups, parts, texts, toasts, zones, chests
    global floor_no, kills, floor_kills, floor_goal, banner, banner_text, shake
    global game_over, paused, shop_open, state, story_step, no_hit_floor
    global ach, cubes_got, chests_got, win_t, buff_t, dlg, dlg_i, dlg_t, after_dialog
    P = Player(cls)
    enemies = []
    projs = []
    pickups = []
    parts = []
    texts = []
    toasts = []
    zones = []
    floor_no = 1
    kills = 0
    floor_kills = 0
    floor_goal = 8
    banner = 0.0
    banner_text = ""
    shake = 0.0
    game_over = False
    paused = False
    shop_open = False
    story_step = 0
    no_hit_floor = True
    ach = [False] * 10
    cubes_got = 0
    chests_got = 0
    win_t = 0.0
    buff_t = 0.0
    dlg = []
    dlg_i = 0
    dlg_t = 0.0
    make_floor(1)
    spawn_wave(1)
    state = "dialog"
    start_dlg(STORY[1], "ЭТАЖ 1", "play")
    story_step = 1


# ---------------------------------------------------------------- screens
def draw_title(s):
    s.fill((16, 14, 20))
    # фон: рисованные стены и огоньки
    for i in range(40):
        x = (i * 137) % W
        y = (i * 71) % H
        pygame.draw.rect(s, (26, 24, 32), (x, y, 26, 26))
    s.blit(glow(COL["orange"], 300), (W / 2 - 150, 40))
    if LOGO:
        s.blit(LOGO, (W / 2 - 84, 44))
    big = fnt(64).render(GAME_NAME, True, COL["gold"])
    s.blit(big, (W / 2 - big.get_width() / 2, 220 if LOGO else 110))
    sub = fnt(17).render("башня, из которой не возвращаются", True, COL["gray"])
    s.blit(sub, (W / 2 - sub.get_width() / 2, 292 if LOGO else 185))

    # сложность
    text(s, "СЛОЖНОСТЬ", W / 2, 330, 16, COL["white"], "center")
    for i, name in enumerate(DIFF_NAMES):
        x = W / 2 - 270 + i * 190
        r = (x, 356, 170, 44)
        sel = (i == diff)
        pygame.draw.rect(s, COL["gold"] if sel else (60, 56, 70), (r[0] - 2, r[1] - 2, r[2] + 4, r[3] + 4))
        pygame.draw.rect(s, (24, 22, 30) if sel else (40, 38, 48), r)
        text(s, name, x + 85, 368, 17, COL["gold"] if sel else COL["white"], "center")
    diff_hint = ["враги слабее, меньше их", "как задумано", "враги злее, их больше"][diff]
    text(s, diff_hint, W / 2, 412, 13, COL["gray"], "center")

    bl = "ENTER / клик — НАЧАТЬ" if not MOBILE else "НАЖМИ ЧТОБЫ НАЧАТЬ"
    if int(pygame.time.get_ticks() / 500) % 2 == 0:
        text(s, bl, W / 2, 456, 20, COL["green"], "center")
    text(s, "WASD — ходьба · мышь — прицел · ЛКМ — удар · 1-4 способности", W / 2, H - 46, 13, COL["gray"], "center")
    text(s, "E — сундук · R — зелье · Space — рывок · B — магазин · Esc — пауза", W / 2, H - 26, 13, COL["gray"], "center")
    text(s, "Достижения: " + str(ach_count()) + "/10", W - 16, 16, 14, COL["gold"], "right")


def draw_class(s):
    s.fill((16, 14, 20))
    text(s, "ВЫБЕРИ ПУТЬ", W / 2, 46, 40, COL["gold"], "center")
    info = [
        ("ВОИН", "урон 8 · броня 4 · крит 6%", "рубка в ближнем бою, держит удар", COL["orange"]),
        ("ЛУЧНИК", "урон 7 · броня 2 · крит 20%", "дальний бой, частые криты", COL["green"]),
        ("МАГ", "урон 6 · броня 1 · крит 8%", "огненные шары, много маны", COL["purple"]),
    ]
    for i, (name, stats, desc, col) in enumerate(info):
        x = 90 + i * 275
        r = (x, 120, 240, 260)
        sel = (i == sel_cls)
        pygame.draw.rect(s, COL["gold"] if sel else (56, 52, 66), (r[0] - 3, r[1] - 3, r[2] + 6, r[3] + 6))
        pygame.draw.rect(s, (24, 22, 32), r)
        pygame.draw.rect(s, col, (r[0] + 8, r[1] + 8, r[2] - 16, 6))
        # фигурка класса
        cx, cy = x + 120, 210
        pygame.draw.rect(s, (60, 52, 70), (cx - 34, cy + 34, 68, 8))
        pygame.draw.rect(s, COL["black"], (cx - 22, cy - 16, 44, 52))
        pygame.draw.rect(s, col, (cx - 19, cy - 13, 38, 46))
        pygame.draw.rect(s, COL["black"], (cx - 16, cy - 38, 32, 24))
        pygame.draw.rect(s, (225, 190, 155), (cx - 13, cy - 34, 26, 17))
        pygame.draw.rect(s, COL["black"], (cx - 8, cy - 28, 5, 5))
        pygame.draw.rect(s, COL["black"], (cx + 3, cy - 28, 5, 5))
        if i == 0:
            pygame.draw.line(s, COL["white"], (cx + 24, cy + 10), (cx + 44, cy - 34), 5)
        elif i == 1:
            pygame.draw.arc(s, (150, 120, 90), (cx + 16, cy - 34, 44, 66), -1.4, 1.4, 4)
        else:
            pygame.draw.line(s, (110, 80, 60), (cx + 28, cy + 24), (cx + 34, cy - 34), 4)
            pygame.draw.circle(s, COL["purple"], (cx + 34, cy - 40), 8)
        text(s, name, x + 120, 140, 22, col, "center")
        text(s, stats, x + 120, 292, 12, COL["white"], "center")
        # перенос desc
        words = desc.split(" ")
        line = ""
        yy = 314
        for w in words:
            if len(line + " " + w) > 26:
                text(s, line, x + 120, yy, 12, COL["gray"], "center")
                line = w
                yy += 16
            else:
                line = (line + " " + w).strip()
        text(s, line, x + 120, yy, 12, COL["gray"], "center")
        if sel:
            text(s, "◄ ВЫБРАНО", x + 120, 352, 13, COL["gold"], "center")
    text(s, "1/2/3 или стрелки — выбор · ENTER — войти · Esc — назад", W / 2, 430, 15, COL["white"], "center")
    text(s, "Сложность: " + DIFF_NAMES[diff], W / 2, 462, 14, COL["gray"], "center")


ach_back = "title"


def draw_ach(s):
    s.fill((16, 14, 20))
    text(s, "ДОСТИЖЕНИЯ", W / 2, 40, 36, COL["gold"], "center")
    text(s, str(ach_count()) + " / 10", W / 2, 88, 18, COL["white"], "center")
    for i, (name, desc) in enumerate(ACHS):
        col_i, row_i = i % 2, i // 2
        x = 70 + col_i * 430
        y = 130 + row_i * 62
        got = ach[i]
        pygame.draw.rect(s, (40, 36, 48) if got else (26, 24, 32), (x, y, 410, 52))
        pygame.draw.rect(s, COL["gold"] if got else (56, 52, 66), (x, y, 410, 52), 1)
        mark = "✔" if got else "—"
        text(s, mark, x + 20, y + 15, 20, COL["gold"] if got else COL["gray"])
        text(s, name, x + 50, y + 8, 16, COL["gold"] if got else COL["white"])
        text(s, desc, x + 50, y + 28, 12, COL["gray"])
    text(s, "Esc / ENTER — назад", W / 2, H - 40, 15, COL["white"], "center")


def draw_win(s):
    s.fill((16, 14, 20))
    s.blit(glow(COL["gold"], 460), (W / 2 - 230, H / 2 - 260))
    t = "ТЫ ВЫШЕЛ"
    big = fnt(64).render(t, True, COL["gold"])
    s.blit(big, (W / 2 - big.get_width() / 2, 90))
    text(s, "Башня позади. Внизу — кости всех, кто остановился.", W / 2, 180, 18, COL["white"], "center")
    text(s, "Режим: " + DIFF_NAMES[diff] + " · класс: " + CLASSES[sel_cls], W / 2, 232, 17, COL["gray"], "center")
    text(s, "Убийств: " + str(kills) + " · уровень: " + str(P.level) + " · золото: " + str(P.gold),
         W / 2, 262, 17, COL["white"], "center")
    text(s, "Кубов: " + str(cubes_got) + " · сундуков: " + str(chests_got) +
         " · ачивок: " + str(ach_count()) + "/10", W / 2, 292, 17, COL["white"], "center")
    # звёзды по сложности
    for i in range(3):
        c = COL["gold"] if i <= diff else (50, 46, 58)
        x = W / 2 - 40 + i * 40
        pts = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5
            rr = 16 if k % 2 == 0 else 7
            pts.append((x + math.cos(a) * rr, 350 + math.sin(a) * rr))
        pygame.draw.polygon(s, c, pts)
    if int(pygame.time.get_ticks() / 500) % 2 == 0:
        text(s, "ENTER — на титул", W / 2, 430, 18, COL["green"], "center")
    text(s, GAME_NAME + " · 12 этажей пройдено", W / 2, H - 40, 13, COL["gray"], "center")


def present():
    s, ox, oy = view_fit()
    if s == 1.0:
        display.blit(canvas, (0, 0))
    else:
        display.fill(COL["black"])
        nw = max(1, int(round(W * s)))
        nh = max(1, int(round(H * s)))
        display.blit(pygame.transform.scale(canvas, (nw, nh)),
                     (int(round(ox)), int(round(oy))))
    pygame.display.flip()


# ---------------------------------------------------------------- input
def to_title():
    global state, paused, shop_open, game_over
    state = "title"
    paused = False
    shop_open = False
    game_over = False


def handle_menu_click(pos):
    global diff, sel_cls, state, ach_back
    x, y = to_canvas(pos)
    if state == "title":
        for i in range(3):
            rx = W / 2 - 270 + i * 190
            if rx <= x <= rx + 170 and 350 <= y <= 410:
                diff = i
                sfx("loot")
                return
        new_game(sel_cls)
    elif state == "class":
        for i in range(3):
            rx = 90 + i * 275
            if rx <= x <= rx + 240 and 110 <= y <= 390:
                sel_cls = i
                sfx("loot")
                return
        new_game(sel_cls)
    elif state == "win":
        to_title()
    elif state == "ach":
        if ach_back == "play":
            state = "play"
        else:
            to_title()
    elif state == "play" and game_over:
        new_game(sel_cls)


# ---------------------------------------------------------------- events
def handle_key(k, mod):
    global state, paused, shop_open, game_over, dlg_i, dlg_t, sel_cls, diff, ach_back
    if state == "title":
        if k in (pygame.K_LEFT, pygame.K_a):
            diff = max(0, diff - 1); sfx("loot")
        elif k in (pygame.K_RIGHT, pygame.K_d):
            diff = min(2, diff + 1); sfx("loot")
        elif k in (pygame.K_RETURN, pygame.K_SPACE):
            state = "class"; sfx("loot")
        elif k == pygame.K_F1 or k == pygame.K_F4 or k == pygame.K_TAB:
            ach_back = "title"
            state = "ach"
        elif k == pygame.K_ESCAPE:
            pass
        return
    if state == "class":
        if k in (pygame.K_LEFT, pygame.K_a):
            sel_cls = (sel_cls + 2) % 3; sfx("loot")
        elif k in (pygame.K_RIGHT, pygame.K_d):
            sel_cls = (sel_cls + 1) % 3; sfx("loot")
        elif k == pygame.K_1:
            sel_cls = 0; sfx("loot")
        elif k == pygame.K_2:
            sel_cls = 1; sfx("loot")
        elif k == pygame.K_3:
            sel_cls = 2; sfx("loot")
        elif k in (pygame.K_RETURN, pygame.K_SPACE):
            new_game(sel_cls)
        elif k == pygame.K_ESCAPE:
            to_title()
        return
    if state == "ach":
        if k in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE, pygame.K_F4, pygame.K_TAB):
            st = ach_back
            if st == "play":
                state = "play"
            else:
                to_title()
        return
    if state == "win":
        if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
            to_title()
        return
    if state == "dialog":
        if k in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN, pygame.K_RCTRL):
            dlg_i += 1
            dlg_t = 0.0
            sfx("loot")
            if dlg_i >= len(dlg):
                state = after_dialog
        return
    # ---- play
    if k == pygame.K_ESCAPE:
        if game_over:
            return
        if shop_open:
            shop_open = False
        else:
            paused = not paused
        return
    if game_over:
        if k in (pygame.K_RETURN, pygame.K_SPACE):
            new_game(sel_cls)
        elif k == pygame.K_ESCAPE:
            to_title()
        return
    if paused or shop_open:
        if k == pygame.K_b and shop_open:
            shop_open = False
        elif shop_open and k in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
            shop_buy(int(k - pygame.K_0))
        return
    if k == pygame.K_1:
        use_ability(0)
    elif k == pygame.K_2:
        use_ability(1)
    elif k == pygame.K_3:
        use_ability(2)
    elif k == pygame.K_4:
        use_ability(3)
    elif k == pygame.K_e:
        c = near_chest()
        if c:
            open_chest(c)
        else:
            use_apple()
    elif k == pygame.K_r:
        use_potion()
    elif k in (pygame.K_SPACE, pygame.K_LSHIFT, pygame.K_RSHIFT):
        if P.dash_cd <= 0:
            do_dash()
    elif k == pygame.K_b:
        shop_open = True
        paused = False
    elif k == pygame.K_F1 or k == pygame.K_TAB or k == pygame.K_F4:
        ach_back = "play"
        state = "ach"
    elif k == pygame.K_q:
        # быстрая смена цели — бьём по ближайшему
        aim_nearest()


def process_events():
    global state, dlg_i, dlg_t, attack_hold, joy_id, joy_vec, joy_origin
    global aim_id, aim_origin, shop_open, paused, game_over
    for ev in pygame.event.get():
        if ev.type == QUIT:
            return False
        if ev.type == pygame.VIDEORESIZE:
            display.fill(COL["black"])
            continue
        if ev.type == KEYDOWN:
            handle_key(ev.key, ev.mod)
        elif ev.type == MOUSEBUTTONDOWN:
            p = to_canvas(ev.pos)
            if state != "play":
                if ev.button == 1:
                    handle_menu_click(ev.pos)
                continue
            if game_over:
                if ev.button == 1:
                    new_game(sel_cls)
                continue
            if shop_open:
                if ev.button == 1:
                    if 460 <= p[1] <= 520:
                        shop_open = False
                    else:
                        for i in range(5):
                            if 205 + i * 46 <= p[1] <= 205 + i * 46 + 40 and W / 2 - 170 <= p[0] <= W / 2 + 170:
                                shop_buy(i + 1)
                continue
            if paused:
                paused = False
                continue
            if MOBILE:
                # кнопки правой части
                if ev.button in (1, 3):
                    hit_btn = False
                    for k, r in BTN.items():
                        if in_rect(p, r):
                            hit_btn = True
                            if k == "dash" and P.dash_cd <= 0:
                                do_dash()
                            elif k == "skill":
                                use_ability(0)
                            elif k == "potion":
                                use_potion()
                            elif k == "apple":
                                use_apple()
                            elif k == "shop":
                                shop_open = not shop_open
                    if hit_btn:
                        continue
                    if p[0] > W - 260 and p[1] > H - 210:
                        aim_origin = p
                        aim_id = ev.button
                        continue
                    attack_hold = True
                if p[0] < W / 2 and p[1] > H - 240 and joy_id is None:
                    joy_id = ev.button
                    joy_origin = p
                    joy_vec = (0.0, 0.0)
            else:
                if ev.button == 3:
                    c = near_chest()
                    if c:
                        open_chest(c)
        elif ev.type == MOUSEBUTTONUP:
            if ev.button == aim_id:
                aim_id = None
            if ev.button == joy_id:
                joy_id = None
                joy_vec = (0.0, 0.0)
            if ev.button == 1:
                attack_hold = False
        elif ev.type == MOUSEMOTION:
            p = to_canvas(ev.pos)
            if joy_id is not None:
                dx = p[0] - joy_origin[0]
                dy = p[1] - joy_origin[1]
                n = math.hypot(dx, dy)
                if n > 4:
                    m = min(1.0, n / 60.0)
                    joy_vec = (dx / n * m, dy / n * m)
                else:
                    joy_vec = (0.0, 0.0)
            if aim_id is not None:
                dx = p[0] - aim_origin[0]
                dy = p[1] - aim_origin[1]
                if math.hypot(dx, dy) > 8:
                    P.face = math.atan2(dy, dx)
    return True


# ---------------------------------------------------------------- main
def draw_current():
    if state == "title":
        draw_title(canvas)
    elif state == "class":
        draw_class(canvas)
    elif state == "ach":
        draw_ach(canvas)
    elif state == "win":
        draw_win(canvas)
    else:
        render()


def show_crash_screen():
    """Красный экран с трейсбеком: вместо тихого вылета — что именно упало.
    Держится до 15 секунд или до первого нажатия; трейсбек дублируется в лог."""
    import traceback
    txt = "".join(traceback.format_exc())
    path = write_crash_log(txt + "\n")
    lines = txt.strip().splitlines()
    frames = 0
    try:
        while frames < 450:
            frames += 1
            for ev in pygame.event.get():
                if ev.type == QUIT or ev.type == KEYDOWN or ev.type == MOUSEBUTTONDOWN:
                    return
            display.fill((18, 9, 11))
            text(display, "БЕЗДНА упала с ошибкой", 22, 18, 26, COL["red"])
            if path:
                text(display, "лог: " + path, 22, 52, 14, COL["gray"])
            y = 78
            for ln in lines[:24]:
                text(display, ln[:118], 22, y, 13, COL["white"])
                y += 15
            if y < H - 30:
                text(display, "скриншот этого экрана — и я починю",
                     22, H - 26, 14, COL["gold"])
            pygame.display.flip()
            clock.tick(30)
    except Exception:
        pass


def _run():
    global state, dlg_i, dlg_t, paused, shop_open, game_over, win_t
    running = True
    smoke_frame = 0
    if SMOKE:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    while running:
        dt = min(0.05, clock.tick(FPS) / 1000.0)
        if not process_events():
            break

        if state == "dialog":
            dlg_t += dt
            for i in range(len(toasts) - 1, -1, -1):
                toasts[i]["t"] -= dt
                if toasts[i]["t"] <= 0:
                    toasts.pop(i)
        elif state == "play":
            if not (paused or shop_open or game_over):
                update(dt)
            elif game_over:
                win_t += dt

        draw_current()
        present()
        smoke_frame += 1

        # --- smoke: снимок кадров для визуальной проверки
        if SMOKE and os.environ.get("SHOT") == "1":
            if smoke_frame in (5, 15, 45, 75, 145, 165, 185):
                try:
                    out = os.environ.get("SHOT_DIR", "/tmp") + "/shot_%s_%d.png" % (state, smoke_frame)
                    pygame.image.save(display, out)
                except Exception:
                    pass

        # --- smoke: автопрогон состояний для CI
        if SMOKE:
            if smoke_frame == 10:
                state = "class"
            elif smoke_frame == 20:
                new_game(0)
            elif smoke_frame == 40:
                dlg_i = len(dlg)
                state = "play"
            elif smoke_frame == 55:
                use_ability(0)
                use_ability(3)
                attack()
            elif smoke_frame == 70:
                if chests:
                    open_chest(chests[0])
            elif smoke_frame == 80:
                paused = True
            elif smoke_frame == 90:
                paused = False
                shop_open = True
            elif smoke_frame == 100:
                shop_open = False
                use_potion()
                use_apple()
                do_dash()
            elif smoke_frame == 115:
                hurt_player(9999)   # смерть + экран
            elif smoke_frame == 135:
                new_game(1)         # маг, рестарт
                state = "play"
                use_ability(2)
                attack()
            elif smoke_frame == 155:
                state = "ach"
            elif smoke_frame == 175:
                state = "win"
            elif smoke_frame >= 200:
                running = False

    pygame.quit()


def main():
    """Точка входа: ловит любое падение, показывает экран ошибки и пишет лог."""
    try:
        _run()
    except Exception:
        if SMOKE:
            raise          # в CI падение должно валить сборку, а не прятаться
        show_crash_screen()
    finally:
        try:
            pygame.quit()
        except Exception:
            pass


if __name__ == "__main__":
    main()

