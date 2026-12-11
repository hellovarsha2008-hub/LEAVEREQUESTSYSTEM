[app]

# Title of your application
title = College Leave Portal

# Package name & domain
package.name = collegeleaveportal
package.domain = org.college.dsproject

# Source code where main.py lives
source.dir = .

# Include Python, Kivy, images, and SQLite assets
source.include_exts = py,png,jpg,kv,atlas,db

# App version
version = 1.0.0

# Requirements (KivyMD 1.2.0 + Kivy 2.3.0 + sqlite3 + pillow)
requirements = python3,kivy==2.3.0,kivymd==1.2.0,pillow,sqlite3

# College Logo as App Icon and Splash
icon.filename = %(source.dir)s/assets/logo.png
presplash.filename = %(source.dir)s/assets/logo.png

# Portrait phone layout
orientation = portrait
fullscreen = 0

# Android permissions (none extra needed for local SQLite)
android.permissions = INTERNET

# Android API & NDK settings
android.api = 33
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a,armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 1
