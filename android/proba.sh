#!/bin/bash
# Instaluje APK w emulatorze i czeka na wynik sprawdzianu silnika oraz okna.
set -u
mkdir -p proba
adb install -r PrinterService-Android.apk || exit 1
adb logcat -c
adb shell am start -n io.github.jkusa87art.printerservice/.MainActivity --ez samotest true
for _ in $(seq 60); do sleep 5; adb logcat -d -s PakerTest:V | grep -q "OKNO" && break; done
adb exec-out screencap -p > proba/okno.png
adb logcat -d > proba/logcat.txt
adb logcat -d -s PakerTest:V Paker:V AndroidRuntime:E python.stderr:V | tail -60
grep -q "PakerTest.*SILNIK OK" proba/logcat.txt && grep -q "PakerTest.*OKNO.*100%.*true" proba/logcat.txt
