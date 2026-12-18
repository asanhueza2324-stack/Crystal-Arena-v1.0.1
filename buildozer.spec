[app]
title = Crystal Arena
package.name = crystalarena
package.domain = org.crystalarena
source.dir = .
source.include_exts = py,png,ttf,json,txt
source.exclude_dirs = bin,.buildozer,__pycache__,.github
source.exclude_patterns = test_*.py,sim_*.py,balance*.py,shot_*.py,*_backup.py,pvp.py,generar_sprites.py
version = 1.0
requirements = python3,pygame
orientation = landscape
fullscreen = 1
android.archs = arm64-v8a
android.api = 33
android.minapi = 21
android.accept_sdk_license = True
android.permissions =

[buildozer]
log_level = 2
warn_on_root = 1
