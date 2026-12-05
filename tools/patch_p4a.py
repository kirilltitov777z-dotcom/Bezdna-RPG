#!/usr/bin/env python3
"""Патч python-for-android для сборки pygame 2.6.1.

Две проблемы в дефолтных рецептах p4a:
1. Рецепт pygame не зависит от cython, поэтому pygame собирается раньше
   и падает с "You need cython".
2. Рецепт cython даёт 0.29.36, а pygame 2.6.1 требует cython>=3.0.

Запускается внутри docker-контейнера buildozer; аргумент — каталог
заранее склонированного p4a (p4a.source_dir в buildozer.spec).
"""
import os
import re
import sys

root = sys.argv[1] if len(sys.argv) > 1 else "p4a-src"

# 1. cython: 0.29.36 -> 3.0.11 (pygame 2.6.1 требует cython>=3.0)
cython_path = os.path.join(root, "pythonforandroid", "recipes", "cython", "__init__.py")
src = open(cython_path, encoding="utf-8").read()
if "version = '3.0.11'" in src:
    print("cython recipe already patched")
else:
    new_src, n = re.subn(r"version = '0\.29\.36'", "version = '3.0.11'", src, count=1)
    if n != 1:
        print("CYTHON VERSION PATTERN NOT FOUND in", cython_path)
        sys.exit(1)
    open(cython_path, "w", encoding="utf-8").write(new_src)
    print("cython recipe -> 3.0.11")

# 2. pygame: добавить cython в depends
pygame_path = os.path.join(root, "pythonforandroid", "recipes", "pygame", "__init__.py")
src = open(pygame_path, encoding="utf-8").read()
if "'cython'" in src:
    print("pygame recipe already patched")
else:
    old = "depends = ['sdl2', 'sdl2_image', 'sdl2_mixer', 'sdl2_ttf', 'setuptools', 'jpeg', 'png']"
    new = ("depends = ['sdl2', 'sdl2_image', 'sdl2_mixer', 'sdl2_ttf', "
           "'setuptools', 'jpeg', 'png', 'cython']")
    if old not in src:
        print("PYGAME DEPENDS PATTERN NOT FOUND in", pygame_path)
        sys.exit(1)
    open(pygame_path, "w", encoding="utf-8").write(src.replace(old, new, 1))
    print("pygame recipe: added cython to depends")

print("p4a patched OK")
