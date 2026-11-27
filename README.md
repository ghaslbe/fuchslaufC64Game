# Fuchslauf – ein Jump'n'Run für den Commodore 64

Ein kleiner Fuchs läuft und springt durch 11 Level, sammelt Sterne und Juwelen, stößt
Bonusblöcke an, fährt auf beweglichen Plattformen und weicht sieben Arten von Gegnern aus. Geschrieben in 6502-Assembler, läuft auf
einem echten C64 (PAL) und im Emulator.

![Startseite](docs/titel.png)

| Level 1 | Level 5 | Level 9 |
|---|---|---|
| ![Level 1](docs/level1.png) | ![Level 5](docs/level5.png) | ![Level 9](docs/level9.png) |

## Im Browser spielen

**https://ghaslbe.github.io/fuchslaufC64Game/** – läuft direkt im Browser, ohne Installation
(Pfeiltasten zum Laufen, `↑` oder `X` zum Springen).

## Herunterladen und spielen

- **[fuchslauf.d64](fuchslauf.d64)** – Diskettenabbild, für Emulatoren und echte Laufwerke.
  Im Emulator einlegen, dann `LOAD"*",8` und `RUN`.
- **[game.prg](game.prg)** – das Programm allein, zum direkten Starten im Emulator.

Mit dem Emulator [VICE](https://vice-emu.sourceforge.io/):

    x64sc fuchslauf.d64

## Steuerung

| | Tastatur | Joystick (Port 2) |
|---|---|---|
| laufen | `A` / `D` | links / rechts |
| springen | `W` oder Leertaste | Feuer oder hoch |

Kurz tippen ergibt einen kleinen Sprung, halten einen hohen.

## Spielregeln

- Jedes Level besteht aus drei Bildschirmen und endet an der Zielfahne.
- Auf **Schleim**, **Käfer**, **Frosch** und **Fledermaus** kann man draufspringen.
  **Stachler**, **Geist** und der aus dem Wasser springende **Fisch** tun immer weh.
- Wasser, Löcher und Gegner kosten ein Leben. Nach drei verlorenen Leben geht es zurück
  zur Startseite.
- Sterne gibt es im Sprung einzusammeln und aus Bonusblöcken (von unten anstoßen).
- **Juwelen** liegen an schwer erreichbaren Stellen und zählen fünf Sterne.
- Alle 10 Sterne gibt es ein Extraleben, höchstens 9.
- **Bewegliche Plattformen** tragen den Fuchs über breite Lücken; **halbe Steine** sind
  dünne Stege, unter denen mehr Platz zum Springen bleibt.

## Technik

- **Figuren** bestehen aus je zwei übereinanderliegenden Sprites: einem hochaufgelösten für
  Kontur und Schatten (24 × 21 Pixel) und einem Multicolor-Sprite für die Farben.
- **Level** sind aus Multicolor-Zeichen gebaut; Sterne und Wasser werden animiert, indem
  das Spiel die Zeichendaten austauscht.
- **Musik** nutzt alle drei SID-Stimmen: Melodie mit Vibrato und wandernder Pulsbreite,
  Bass mit Schlagzeug, Akkorde als schnelles Arpeggio. Soundeffekte leihen sich kurz die
  Akkord-Stimme.
- **Startseite**: Der Titel steht fest, darunter scrollt eine Landschaft pixelweise durchs
  Bild (geteilter Bildschirm).

### Woher Grafik und Musik kommen

Die Vorlagen stammen von lokal laufenden KI-Modellen und werden von Skripten auf C64-Format
gebracht:

- **Bilder: Flux.** Die Vorlagen für Fuchs, Schleim, Fledermaus, Baum, Busch und Wolke
  liegen in `sprites/ai/raw/`; `sprites/convert.py` rechnet sie auf Sprite- bzw. Zeichengröße
  und die C64-Farbpalette herunter. Auch Käfer, Frosch und Geist kommen von dort. Stachler,
  Fisch, Plattform und die kleinen Kacheln (Ziegel, Boden, Wasser, Sterne, Juwel, Fahne)
  sind von Hand in C64-Auflösung gezeichnet.
- **Musik: Stable Audio.** Ein fertiger Audio-Clip passt nicht in 64 KB. Deshalb „hört"
  `music/transcribe.py` den Clip ab – Tempo, Melodie, Bass, Akkorde – und schreibt daraus
  Noten für den SID-Chip.

## Selbst bauen

    ./build.sh

Erzeugt `game.prg` und `fuchslauf.d64`. Benötigt werden:

- [acme](https://sourceforge.net/projects/acme-crossass/) (Assembler)
- Python 3 mit Pillow, numpy und scipy
- `c1541` aus VICE (für das Diskettenabbild)

## Aufbau

| Ordner / Datei | Inhalt |
|---|---|
| `game.asm` | das Spiel |
| `sprites/sprites.py` | Grafik-Generator: Figuren und Kacheln, erzeugt Sprite- und Zeichensatzdaten |
| `sprites/convert.py` | rechnet die Bildvorlagen auf C64-Format herunter |
| `sprites/ai/raw/` | Bildvorlagen samt verwendetem Prompt |
| `levels/levels.py` | Level und Titel-Landschaft als Textbilder, Level-Compiler |
| `levels/check.py` | rechnet die Sprungphysik nach und prüft, ob jeder Bildschirm schaffbar ist |
| `music/transcribe.py` | übersetzt den Musik-Clip in Noten und Akkorde |
| `music/raw/` | Musik-Clips samt Prompt und Seed |
| `test/` | Autopilot-Testläufe mit Emulator-Bildschirmfotos |
| `docs/` | Webseite mit eingebettetem Emulator ([EmulatorJS](https://emulatorjs.org/), VICE-Kern) und Screenshots |

### Level ändern

Die Level stehen als Textbilder in `levels/levels.py`, ein Buchstabe pro Kachel; die
Legende steht oben in der Datei. Nach einer Änderung:

    python3 levels/check.py    # sind alle Bildschirme noch schaffbar?
    ./build.sh

Der Prüfer berücksichtigt keine Gegner und nimmt an, dass man bewegliche Plattformen immer
erwischt – ob eine Stelle fair ist, zeigt erst das Spielen.

### Neue Vorlagen

`sprites/aigen.py` und `music/musicgen.py` holen neue Bilder bzw. Clips von KI-Servern im
eigenen Heimnetz. Die Adressen stehen oben in den Skripten und lassen sich über die
Umgebungsvariablen `BILD_KI` und `SOUND_KI` ändern. Zum Bauen werden die Skripte nicht
gebraucht.
