[app]
title = ParkourRunner RPG
package.name = parkourrunner
package.domain = org.margycode

source.dir = .
source.include_exts = py
source.exclude_dirs = .git,.github,bin,dist,build,.buildozer,.pytest_cache,__pycache__

version = 2.0.1

# python3 3.11 + pygame 2.6.1 — проверенная связка для p4a
requirements = hostpython3==3.11.9,python3==3.11.9,pygame==2.6.1

orientation = landscape
fullscreen = 1

android.archs = arm64-v8a
android.api = 34
android.minapi = 26
android.ndk = 25b
android.permissions =
android.allow_backup = 1
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
