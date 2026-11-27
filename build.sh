#!/bin/sh
# Baut game.prg: Grafik erzeugen, Level uebersetzen, assemblieren.
set -e
cd "$(dirname "$0")"
python3 sprites/sprites.py
python3 levels/levels.py
# Musik nur neu uebersetzen, wenn music.inc fehlt (dauert ein paar Sekunden):
[ -f music/music.inc ] || python3 music/transcribe.py
acme -f cbm -o game.prg game.asm
# Diskettenabbild zum Herunterladen (fuer Emulatoren und echte Laufwerke)
rm -f fuchslauf.d64
c1541 -format "fuchslauf,fl" d64 fuchslauf.d64 -write game.prg fuchslauf >/dev/null
# Kopien fuer die Webseite (docs/ wird als GitHub Pages ausgeliefert)
cp game.prg fuchslauf.d64 docs/
echo "fertig: game.prg und fuchslauf.d64  (starten mit: x64sc game.prg)"
