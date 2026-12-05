#!/usr/bin/env python3
"""Патч buildozer для CI.

Проблема: buildozer сам выбирает «последний» build-tools из вывода
`sdkmanager --list`. Новые cmdline-tools отдают туда и prerelease
(например 38.0.0rc1), а sdkmanager такие пакеты не ставит без --channel=3 —
в итоге ставится ничего, и сборка падает на «Aidl not found».

Патч фильтрует prerelease-версии, чтобы брался только стабильный build-tools.
Запускается внутри docker-образа buildozer перед `buildozer android debug`.
"""
import os
import sys

try:
    import buildozer
except ImportError:
    print("buildozer not importable — nothing to patch")
    sys.exit(0)

path = os.path.join(os.path.dirname(buildozer.__file__), "targets", "android.py")
src = open(path, encoding="utf-8").read()

OLD = "latest_v_build_tools = sorted(available_v_build_tools)[-1]"
NEW = ("latest_v_build_tools = sorted("
       "v for v in available_v_build_tools if not v.is_prerelease)[-1]")

if NEW in src:
    print("already patched:", path)
elif OLD in src:
    open(path, "w", encoding="utf-8").write(src.replace(OLD, NEW))
    print("patched:", path)
else:
    print("PATCH PATTERN NOT FOUND in", path)
    print("buildozer changed its code — update tools/patch_buildozer.py")
    sys.exit(1)
