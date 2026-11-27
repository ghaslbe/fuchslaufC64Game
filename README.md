# Fuchslauf

Ein Jump'n'Run für den Commodore 64: ein Fuchs läuft und springt durch 10 Level,
sammelt Sterne und weicht Schleim, Stachler und Fledermaus aus.

## Spielen

    x64sc game.prg

Steuerung: `A` / `D` laufen, `W` oder Leertaste springen – oder Joystick in Port 2.

## Bauen

    ./build.sh

Braucht `acme`, Python 3 mit Pillow, numpy und scipy. Zum Spielen den Emulator VICE (`x64sc`).

## Aufbau

| Ordner / Datei | Inhalt |
|---|---|
| `game.asm` | das Spiel (6502-Assembler für acme) |
| `sprites/sprites.py` | Grafik-Generator: Figuren und Kacheln, erzeugt Sprite- und Zeichensatzdaten |
| `sprites/convert.py` | rechnet KI-Vorlagen auf C64-Format herunter |
| `sprites/ai/raw/` | Vorlagen aus der Bild-KI (nicht reproduzierbar, deshalb eingecheckt) |
| `levels/levels.py` | Level und Titel-Landschaft als Textbilder, Level-Compiler |
| `levels/check.py` | prüft anhand der Sprungphysik, ob jeder Bildschirm schaffbar ist |
| `music/transcribe.py` | übersetzt einen Musik-Clip in SID-Noten und Akkorde |
| `music/raw/` | Clips aus der Sound-KI |
| `test/` | Autopilot-Testläufe mit Emulator-Bildschirmfotos |

Die Skripte `sprites/aigen.py` und `music/musicgen.py` holen neue Vorlagen von den
lokalen KI-Servern im Heimnetz; zum Bauen werden sie nicht gebraucht.
