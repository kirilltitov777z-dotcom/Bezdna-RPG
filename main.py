# -*- coding: utf-8 -*-
"""Точка входа БЕЗДНЫ: ПК (python main.py) и Android (python-for-android).

Самое первое — crashlog: sys.excepthook и bezdna_error.log работают даже
если упал импорт pygame. Если игра не встала, показываем трейсбек на экране:
на телефоне файл лога недоступен, а скриншот — доступен.
"""
import crashlog


def show_error_screen(txt):
    """Красный экран с трейсбеком. Ничего не ломает, если и pygame не встал."""
    try:
        import pygame
        pygame.init()
        try:
            scr = pygame.display.set_mode((960, 540))
        except Exception:
            scr = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        big = pygame.font.Font(None, 30)
        small = pygame.font.Font(None, 17)
        lines = txt.strip().splitlines()
        clock = pygame.time.Clock()
        frames = 0
        while frames < 600:              # ~20 секунд или первый тап/клавиша
            frames += 1
            for ev in pygame.event.get():
                if ev.type in (pygame.QUIT, pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    frames = 600
            scr.fill((18, 9, 11))
            scr.blit(big.render("BEZDNA: oshibka zapuska", True, (255, 80, 80)), (20, 16))
            y = 58
            for ln in lines[:28]:
                scr.blit(small.render(ln[:120], True, (240, 240, 245)), (20, y))
                y += 15
            pygame.display.flip()
            clock.tick(30)
        pygame.quit()
    except Exception:
        pass


try:
    import game
except BaseException:
    txt = crashlog.format_exc()
    crashlog.write(txt)
    show_error_screen(txt)
    raise

game.main()
