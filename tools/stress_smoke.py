# -*- coding: utf-8 -*-
"""Стресс-тест БЕЗДНЫ: реальные события, все этажи, боссы, диалоги, краши.

Запуск:  python3 tools/stress_smoke.py [кадров]
"""
import os
import sys
import random
import traceback

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ.pop("SMOKE", None)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.argv = ["game.py"]

import importlib.util

spec = importlib.util.spec_from_file_location("game", os.path.join(ROOT, "game.py"))
game = importlib.util.module_from_spec(spec)
spec.loader.exec_module(game)   # main() больше не запускается при импорте

import pygame

FRAMES = int(sys.argv[1]) if len(sys.argv) > 1 else 60000
random.seed(1234)

KEYS = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_e, pygame.K_r,
        pygame.K_SPACE, pygame.K_q, pygame.K_b, pygame.K_TAB, pygame.K_ESCAPE,
        pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_5, pygame.K_9]


def post_key(k):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0))


def post_mouse(btn, pos):
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=btn, pos=pos))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, button=btn, pos=pos))


def post_motion(pos):
    pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0), buttons=(0, 0, 0)))


def step():
    """Один кадр: события -> обновление -> отрисовка."""
    if not game.process_events():
        return False
    if game.state == "dialog":
        game.dlg_t += 1 / 60.0
    elif game.state == "play":
        if not (game.paused or game.shop_open or game.game_over):
            game.update(1 / 60.0)
        elif game.game_over:
            game.win_t += 1 / 60.0
    game.draw_current()
    game.present()
    return True


def skip_dialog(maxn=40):
    for _ in range(maxn):
        if game.state != "dialog":
            return
        post_key(pygame.K_e)
        step()


def kill_all():
    """Убить всех врагов — проверяет kill/level_up/переход этажа/босса."""
    if game.P is not None:
        game.P.hp = game.P.maxhp          # тест не должен умирать по пути
        game.P.mana = game.P.maxmana
    for e in list(game.enemies):
        if not e.dead:
            game.hurt_enemy(e, 999999, True)


failures = 0
frame = 0

try:
    # --- титул -> класс -> игра (диалог стартового этажа)
    post_key(pygame.K_RETURN)
    step()
    assert game.state == "class", game.state
    post_key(pygame.K_RETURN)
    step()
    skip_dialog()
    assert game.state == "play", game.state

    while frame < FRAMES:
        frame += 1

        # реальные события: способности, предметы, магазин, пауза, ачивки
        if frame % 3 == 0:
            post_key(random.choice(KEYS))
        if frame % 5 == 0:
            post_motion((random.randrange(960), random.randrange(540)))
        if frame % 11 == 0:
            post_mouse(random.choice((1, 3)), (random.randrange(960), random.randrange(540)))

        if not step():
            print("break: QUIT на кадре", frame)
            break

        # закрыть магазин/паузу/ачивки, чтобы кадр шёл дальше
        if game.P is not None and frame % 100 == 0:
            game.P.hp = game.P.maxhp      # держимся в живых ради длинного прогона
        if game.shop_open or game.paused or game.state in ("ach", "win", "class", "title"):
            post_key(pygame.K_ESCAPE)
            if game.state in ("ach", "win"):
                post_key(pygame.K_ESCAPE)
            if game.state == "title":
                post_key(pygame.K_RETURN)
                post_key(pygame.K_RETURN)
            step()
        if game.state == "dialog":
            skip_dialog()
        if game.game_over:
            post_key(pygame.K_RETURN)   # рестарт
            step()
            skip_dialog()

        # время от времени валить всех — переходы этажей 1..12, боссы, сюжет
        if frame % 400 == 0:
            kill_all()
            for _ in range(6):
                step()
                if game.state == "dialog":
                    skip_dialog()
                if game.game_over:
                    break

        # принудительно: всё по несколько раз на каждом этаже
        if frame % 97 == 0:
            for i in range(4):
                game.use_ability(i)
            game.attack()
            game.do_dash()
            game.use_potion()
            game.use_apple()
            if game.chests:
                game.open_chest(game.chests[0])
            for _ in range(4):
                step()

    # --- финал: 11-й этаж -> 12-й -> экран победы
    if game.state == "play":
        for target in (11, 12):
            game.floor_no = target
            game.floor_kills = 0
            kill_all()
            for _ in range(8):
                step()
                if game.state == "dialog":
                    skip_dialog()
                if game.state == "win":
                    break
        assert game.state == "win", "нет экрана победы, state=" + game.state
        post_key(pygame.K_RETURN)      # победа -> титул
        step()
        assert game.state == "title", game.state

    print("frames:", frame, "floor:", game.floor_no, "state:", game.state,
          "kills:", game.kills, "ach:", game.ach_count())
    print("STRESS PASS")
except Exception:
    traceback.print_exc()
    print("STRESS FAIL at frame", frame)
    failures = 1

pygame.quit()
sys.exit(failures)
