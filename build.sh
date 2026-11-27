#!/bin/sh
# Baut game.prg: Grafik erzeugen, Level uebersetzen, assemblieren.
set -e
cd "$(dirname "$0")"
python3 sprites/sprites.py
python3 levels/levels.py
# Musik nur neu uebersetzen, wenn music.inc fehlt (dauert ein paar Sekunden):
[ -f music/music.inc ] || python3 music/transcribe.py
acme -f cbm -o game.prg game.asm
echo "fertig: game.prg  (starten mit: x64sc game.prg)"
