[app]
title = БЕЗДНА
package.name = bezdna
package.domain = org.margycode

source.dir = .
source.include_exts = py,png
source.exclude_dirs = .git,.github,bin,dist,build,.buildozer,.pytest_cache,__pycache__,shots,cpp,tools,p4a-src

version = 4.0.0

# python3 3.11 + pygame 2.6.1 — проверенная связка для p4a
# cython — нужен для сборки pygame из исходников в hostpython
requirements = hostpython3==3.11.9,python3==3.11.9,pygame==2.6.1,cython

# p4a клонируется заранее в CI и патчится (tools/patch_p4a.py):
# pygame получает зависимость cython, cython обновляется до 3.x
p4a.source_dir = p4a-src

orientation = landscape
fullscreen = 1

android.archs = arm64-v8a
android.api = 34
android.build-tools = 34.0.0
android.minapi = 26
android.ndk = 25b
android.permissions =
android.allow_backup = 1
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 0
