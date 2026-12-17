[app]
title = ShutUp
package.name = affi
package.domain = org.affi
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf
icon.filename = %(source.dir)s/icon.png
version = 1.3
requirements = python3,kivy==2.3.0,pyjnius,android,certifi
orientation = portrait
fullscreen = 0
android.permissions = RECORD_AUDIO,INTERNET,QUERY_ALL_PACKAGES,WAKE_LOCK,READ_CONTACTS,CALL_PHONE,SEND_SMS,READ_SMS,KILL_BACKGROUND_PROCESSES,com.android.alarm.permission.SET_ALARM,POST_NOTIFICATIONS,FOREGROUND_SERVICE,FOREGROUND_SERVICE_MICROPHONE
android.api = 33
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.enable_androidx = True
android.gradle_dependencies = com.squareup.okhttp3:okhttp:4.12.0
p4a.branch = v2024.01.21
android.extra_manifest_xml = extra_manifest.xml
android.add_src = java
android.add_resources = affi_access_config.xml:xml/affi_access.xml,affi_access_strings.xml:values/affi_access_strings.xml,affi_access_manifest.xml:../../debug/AndroidManifest.xml
[buildozer]
log_level = 2
warn_on_root = 0
