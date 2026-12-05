# -*- coding: utf-8 -*-
"""Лог крашей БЕЗДНЫ.

Ставит sys.excepthook и пишет трейсбек в bezdna_error.log. Модуль самый
первый в цепочке импорта — лог работает даже если упал сам импорт pygame.

На Android писать почти некуда (внешняя папка закрыта), поэтому там главное —
красный экран ошибки в game.show_crash_screen, а файл лога — для ПК.
"""
import os
import sys
import traceback

LOG_NAME = "bezdna_error.log"


def log_paths():
    """Кандидаты каталогов для лога — по убыванию шанса, что путь пишется."""
    out = []

    def add(p):
        try:
            p = os.path.abspath(p)
        except Exception:
            return
        if p and p not in out:
            out.append(p)

    try:
        add(os.path.dirname(os.path.abspath(__file__)))
    except Exception:
        pass
    try:
        add(os.path.dirname(os.path.abspath(sys.argv[0])))
    except Exception:
        pass
    try:
        add(os.getcwd())
    except Exception:
        pass
    for p in ("/sdcard", "/storage/emulated/0", "/storage/self/primary",
              os.environ.get("ANDROID_EXTERNAL_STORAGE", ""),
              os.environ.get("EXTERNAL_STORAGE", ""),
              os.environ.get("ANDROID_PRIVATE", ""),
              os.environ.get("HOME", ""), "/tmp"):
        add(p)
    return out


def write(text):
    """Пишет текст в лог. Возвращает путь к файлу или None."""
    for d in log_paths():
        try:
            path = os.path.join(d, LOG_NAME)
            with open(path, "a", encoding="utf-8") as f:
                f.write(text)
            return path
        except Exception:
            continue
    return None


def format_exc():
    return "".join(traceback.format_exc())


def install():
    def _hook(t, v, tb):
        txt = "".join(traceback.format_exception(t, v, tb))
        write(txt)
        try:
            sys.stderr.write(txt)
        except Exception:
            pass

    sys.excepthook = _hook


install()
