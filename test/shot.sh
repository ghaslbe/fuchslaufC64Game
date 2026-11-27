#!/bin/sh
# Testlauf: baut das Spiel mit Autopilot (test/autopilot.inc) und macht
# Emulator-Bildschirmfotos nach den angegebenen Laufzeiten (in Bildern).
# Aufruf: test/shot.sh 100 200 300      (SCREEN=1 test/shot.sh ... startet auf Bildschirm 1)
set -e
cd "$(dirname "$0")/.."
acme -DAUTOPILOT=1 ${SCREEN:+-DTEST_SCREEN=$SCREEN} -f cbm -o test/auto.prg game.asm
for frames in "$@"; do
    cycles=$((3200000 + frames * 19656))
    x64sc -default -warp +sound -limitcycles $cycles -exitscreenshot "test/shot_$frames.png" \
        -autostartprgmode 1 -autostart test/auto.prg >/dev/null 2>&1 || true
done
