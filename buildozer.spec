[app]
title = AFFI
package.name = affi
package.domain = org.affi
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf
version = 1.3
requirements = python3,kivy==2.3.0,pyjnius,android,certifi
orientation = portrait
fullscreen = 0
android.permissions = RECORD_AUDIO,INTERNET,QUERY_ALL_PACKAGES,WAKE_LOCK,READ_CONTACTS,CALL_PHONE,SEND_SMS,READ_SMS,KILL_BACKGROUND_PROCESSES,com.android.alarm.permission.SET_ALARM
android.api = 33
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.enable_androidx = True
p4a.branch = v2024.01.21
android.extra_manifest_xml = <queries><intent><action android:name="android.intent.action.TTS_SERVICE"/></intent><intent><action android:name="android.intent.action.MAIN"/></intent></queries>
[buildozer]
log_level = 2
warn_on_root = 0
