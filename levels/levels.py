#!/usr/bin/env python3
"""Level-Compiler: macht aus den Text-Levels unten die Datei levels.inc.

Das Spiel hat mehrere Level, jedes besteht aus mehreren Bildschirmen und endet
an der Zielfahne. Jeder Bildschirm ist 20 Kacheln
breit und 12 hoch (eine Kachel = 16 x 16 Pixel). Laeuft der Fuchs rechts aus
dem Bild, kommt der naechste Bildschirm.

Kacheln:      =  Boden mit Gras     #  Erde           B  Ziegel
              -  halber Stein (nur die obere Haelfte ist fest - duenne Plattform)
              ?  Bonusblock         ~  Wasser (oben)  w  Wasser
              *  Stern              +  Juwel (zaehlt 5 Sterne - fuer schwer erreichbare Stellen)
              F  Zielfahne          |  Fahnenmast
Dekoration:   T  Baum    b  Busch    c  Wolke    h  Huegel
              (der Buchstabe markiert die linke untere Ecke)
Figuren:      P  Startpunkt (im ersten Bildschirm jedes Levels)
              s  Schleim     - laeuft langsam hin und her, man kann draufspringen
              x  Stachler    - laeuft langsam, tut immer weh
              k  Kaefer      - laeuft schnell, man kann draufspringen
              q  Frosch      - huepft hin und her, man kann draufspringen
              f  Fledermaus  - fliegt hin und her, man kann draufspringen
              g  Geist       - schwebt auf und ab, tut immer weh
              j  Fisch       - springt aus dem Wasser (auf eine Wasserkachel setzen), tut immer weh
              (Laeufer und Frosch pendeln, soweit der Boden reicht)
Plattform:    M ... m  bewegliches Brett, 3 Kacheln breit, pendelt zwischen den beiden
              Marken (jeweils linke Kante). Man faehrt darauf mit.
Hoechstens 3 Figuren/Plattformen pro Bildschirm.

Aufruf: python3 levels.py   (vorher ../sprites/sprites.py laufen lassen)
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "sprites"))
import sprites  # noqa: E402  (Kacheltypen)

# Faustregeln: Der Fuchs springt gut 3 Kacheln hoch und gut 5 Kacheln weit.
# - Bloecke zum Anstossen in Zeile 5 (vom Boden aus gerade erreichbar,
#   darunter bleibt Platz zum Springen)
# - Stufen zum Draufspringen in Zeile 8
# - Sterne in Zeile 6-8 sind vom Boden aus im Sprung erreichbar
LEVELS = [
    # ------------------------------------------------------------ Level 1
    [
        [
            "                    ",
            "   c         c      ",
            "                 c  ",
            "                    ",
            "                    ",
            "        B?B         ",
            "                 *  ",
            "     **             ",
            "               BBB  ",
            " T P     h    s  b  ",
            "====================",
            "####################",
        ],
        [
            "                    ",
            "      c        c    ",
            "  c                 ",
            "                    ",
            "            f       ",
            "  B?B               ",
            "                    ",
            "        **     **   ",
            "                    ",
            "    b        x   T  ",
            "=======~~~~=========",
            "#######wwww#########",
        ],
        [
            "                    ",
            "   c       c        ",
            "                    ",
            "                    ",
            "               +  F ",
            "  ?               | ",
            "                  | ",
            "          **      | ",
            "             BB BBBB",
            " b      x           ",
            "=========~~~========",
            "#########www########",
        ],
    ],
    # ------------------------------------------------------------ Level 2
    [
        [
            "                    ",
            "  c        c     c  ",
            "                    ",
            "                    ",
            "              +     ",
            "     ?              ",
            "             **     ",
            "                    ",
            "            BBBB    ",
            " P  b   k        T  ",
            "==========~~~~~~====",
            "##########wwwwww####",
        ],
        [
            "                    ",
            "      c       c     ",
            "                    ",
            "                    ",
            "            f       ",
            "                    ",
            "      *    *    *   ",
            "                    ",
            "     BB  M  m  BB   ",
            "                    ",
            "====~~~~~~~~~~~~~===",
            "####wwwwwwwwwwwww###",
        ],
        [
            "                    ",
            "    c        c      ",
            "                    ",
            "                    ",
            "                 F  ",
            "          ?      |  ",
            "                 |  ",
            "     *           |  ",
            "              BBBBBB",
            " b    x    s        ",
            "====================",
            "####################",
        ],
    ],
    # ------------------------------------------------------------ Level 3
    [
        [
            "                    ",
            "   c      c      c  ",
            "                    ",
            "                    ",
            "              *     ",
            "    ?        BBB    ",
            "          *         ",
            "         BBB        ",
            "     BB             ",
            " P       x      q   ",
            "=======  ====  =====",
            "#######  ####  #####",
        ],
        [
            "                    ",
            "     c       c      ",
            "                    ",
            "       f            ",
            "                    ",
            "               f    ",
            "    *     *      *  ",
            "                    ",
            "    BB    BB    BB  ",
            "                    ",
            "==~~~~~~~~~~~~~~~~==",
            "##wwwwwwwwwwwwwwww##",
        ],
        [
            "                    ",
            "   c        c       ",
            "                  F ",
            "                  | ",
            "          *       | ",
            "                 BBB",
            "     *     BBB      ",
            "                    ",
            "      BBB           ",
            " b  s        x      ",
            "=========~~~~=======",
            "#########wwww#######",
        ],
    ],
    # ------------------------------------------------------------ Level 4
    [
        [
            "                    ",
            "   c       c        ",
            "                    ",
            "                    ",
            "                *   ",
            "        ?      BBB  ",
            "                    ",
            "            BB      ",
            "     BB             ",
            " P     q         T  ",
            "=========  =========",
            "#########  #########",
        ],
        [
            "                    ",
            "      c        c    ",
            "                    ",
            "                    ",
            "                    ",
            "                    ",
            "      *      *      ",
            "                    ",
            "     BBB    BBB     ",
            "   k             x  ",
            "=====  ======  =====",
            "#####  ######  #####",
        ],
        [
            "                    ",
            "    c       c       ",
            "                    ",
            "                  F ",
            "           *      | ",
            "                  | ",
            "          BBB   BBBB",
            "                    ",
            "     BBB            ",
            " b  s      x        ",
            "========~~~=========",
            "########www#########",
        ],
    ],
    # ------------------------------------------------------------ Level 5
    [
        [
            "                    ",
            "  c       c     c   ",
            "                    ",
            "                    ",
            "                    ",
            "          ?         ",
            "     *         *    ",
            "                    ",
            "    BB        BB    ",
            " P                  ",
            "===~~~~j~===~~~~j~==",
            "###wwwwww###wwwwww##",
        ],
        [
            "                    ",
            "     c        c     ",
            "                    ",
            "           f        ",
            "                    ",
            "                    ",
            "   *    *    *    * ",
            "                    ",
            "   BB  M  m  BB     ",
            "                    ",
            "==~~~~~~~~~~~~~~~~==",
            "##wwwwwwwwwwwwwwww##",
        ],
        [
            "                    ",
            "   c         c      ",
            "                    ",
            "                    ",
            "                 F  ",
            "                 |  ",
            "        **       |  ",
            "              BBBB  ",
            "       BBBBB        ",
            " b  x               ",
            "======~~~~~~~~~=====",
            "######wwwwwwwww#####",
        ],
    ],
    # ------------------------------------------------------------ Level 6
    [
        [
            "                    ",
            "  c        c        ",
            "                    ",
            "              +     ",
            "             ---    ",
            "                    ",
            "         ---        ",
            "    *               ",
            "     BBB            ",
            " P        s      b  ",
            "====================",
            "####################",
        ],
        [
            "                    ",
            "     c       c      ",
            "                    ",
            "                    ",
            "  +*          g     ",
            " ---                ",
            "                    ",
            "      ---     **    ",
            "                    ",
            "   x       BB    x  ",
            "====================",
            "####################",
        ],
        [
            "                    ",
            "   c        c       ",
            "                 F  ",
            "                 |  ",
            "                 |  ",
            "         *     BBBB ",
            "                    ",
            "        BBB         ",
            "   BB               ",
            " b s            x   ",
            "=====~~~~~~~~~~=====",
            "#####wwwwwwwwww#####",
        ],
    ],
    # ------------------------------------------------------------ Level 7
    [
        [
            "                    ",
            "    c      c    c   ",
            "                    ",
            "                    ",
            "                    ",
            "     ?    ?    ?    ",
            "                    ",
            "   *    *    *    * ",
            "                    ",
            " P   k B   x B   q  ",
            "====================",
            "####################",
        ],
        [
            "                    ",
            "   c       c        ",
            "                    ",
            "        f           ",
            "                    ",
            "            f       ",
            "     *     *     *  ",
            "                    ",
            "    BB    BB    BB  ",
            "                    ",
            "==~~~~~j~~~~~~~~~~==",
            "##wwwwwwwwwwwwwwww##",
        ],
        [
            "                    ",
            "  c       c         ",
            "                    ",
            "                  F ",
            "                  | ",
            "            *   BBBB",
            "                    ",
            "           BBB      ",
            "      BBB           ",
            " b x      B   x     ",
            "====================",
            "####################",
        ],
    ],
    # ------------------------------------------------------------ Level 8
    [
        [
            "                    ",
            "   c        c       ",
            "                    ",
            "                    ",
            "                    ",
            "       ?            ",
            "            **      ",
            "                    ",
            "   BB      BBBB     ",
            " P      s        x  ",
            "=====  ====    =====",
            "#####  ####    #####",
        ],
        [
            "                    ",
            "      c       c     ",
            "                    ",
            "             f      ",
            "     f              ",
            "                    ",
            "   *      *      *  ",
            "                    ",
            "   BB M      m  BB  ",
            "                    ",
            "==                ==",
            "##                ##",
        ],
        [
            "                    ",
            "   c       c        ",
            "                    ",
            "                    ",
            "                 F  ",
            "       *         |  ",
            "                 |  ",
            "      BBB     BBBBB ",
            "                    ",
            " b  x         q     ",
            "=======~~~~~========",
            "#######wwwww########",
        ],
    ],
    # ------------------------------------------------------------ Level 9
    [
        [
            "                    ",
            "  c                 ",
            "                    ",
            "              +     ",
            "        *    ---    ",
            "       ---          ",
            "                    ",
            "   BB           *   ",
            "                    ",
            " P    k  B  x  B q  ",
            "====================",
            "####################",
        ],
        [
            "                    ",
            "   c  g      c      ",
            "                    ",
            "                    ",
            "                    ",
            "             f      ",
            "    *     *     *   ",
            "                    ",
            "    BB  M   m   BB  ",
            "                    ",
            "==                ==",
            "##                ##",
        ],
        [
            "                    ",
            "    c               ",
            "                 F  ",
            "                 |  ",
            "                 |  ",
            "          *    BBBB ",
            "                    ",
            "         BBB        ",
            "                    ",
            " b x   B     x  s   ",
            "====================",
            "####################",
        ],
    ],
    # ------------------------------------------------------------ Level 10
    [
        [
            "                    ",
            "    c       c       ",
            "                    ",
            "                    ",
            "                    ",
            "   ?           ?    ",
            "      *   *      *  ",
            "         BBB        ",
            "                    ",
            " P   k     x     q  ",
            "=======  ====  =====",
            "#######  ####  #####",
        ],
        [
            "                    ",
            "   c        c       ",
            "                    ",
            "     f              ",
            "                    ",
            "            f       ",
            "   *    *    *    * ",
            "                    ",
            "   BB   BB   BB     ",
            "                    ",
            "==~~~~~~~~~~j~~~~~==",
            "##wwwwwwwwwwwwwwww##",
        ],
        [
            "                    ",
            "                  F ",
            "                  | ",
            "            +   BBBB",
            "                    ",
            "           ---      ",
            "      *             ",
            "      BBB           ",
            "                    ",
            " b  x        s   x  ",
            "=========~~~========",
            "#########www########",
        ],
    ],
    # ------------------------------------------------------------ Level 11
    [
        [
            "                    ",
            "   c         c      ",
            "                    ",
            "                *   ",
            "                BB  ",
            "         ?          ",
            "              BB    ",
            "     *              ",
            "           BB       ",
            " P         x    sT  ",
            "===    =====   =====",
            "###    #####   #####",
        ],
        [
            "                    ",
            "     c      c       ",
            "                    ",
            "                    ",
            "                    ",
            "                    ",
            "        *   *       ",
            "   *            *   ",
            "    BB   BB   BB    ",
            "      f      f      ",
            "==              ====",
            "##              ####",
        ],
        [
            "                    ",
            "    c        c      ",
            "                    ",
            "                 F  ",
            "                 |  ",
            "               **   ",
            "                BBBB",
            "                BBBB",
            "            BB  BBBB",
            " b    s  x          ",
            "====================",
            "####################",
        ],
    ],
]

# Himmelsfarbe und Textfarbe pro Level (C64-Farbnummern):
# 14 hellblau = Tag, 3 tuerkis = Morgen, 10 rosa = Abend, 15 hellgrau = Nebel, 11 dunkelgrau = Nacht
SKY = [(14, 1), (14, 1), (14, 1), (3, 0), (3, 0), (10, 0), (10, 0), (15, 0), (11, 1), (11, 1), (10, 0)]

# Landschaft, die auf der Startseite durchs Bild zieht: 40 Kacheln breit, 6 hoch,
# laeuft endlos im Kreis. Gleiche Zeichen wie in den Leveln (ohne Figuren).
TITLE_STRIP = [
    "     c      c           c      c    c   ",
    "      B?B        **       BBB     *     ",
    "                                        ",
    " T       h    b      T  b      h     b  ",
    "========================================",
    "########################################",
]

TILE_CHARS = {"=": "ground_top", "#": "ground_fill", "B": "brick", "?": "bonus",
              "~": "water_top", "w": "water_fill", "*": "star", "F": "flag_top", "|": "flag_pole",
              "-": "half_brick", "+": "gem", "j": "water_top"}      # unter dem Fisch ist Wasser
DECO_CHARS = {"T": "tree", "b": "bush", "c": "cloud", "h": "hill"}
DECO_ORDER = ["tree", "bush", "cloud", "hill"]          # Nummern wie in game.asm
# Figurentypen wie in game.asm
SLIME, SPIKY, BAT, BEETLE, FROG, FISH, GHOST, PLATFORM = range(1, 9)
ENEMY_CHARS = {"s": SLIME, "x": SPIKY, "f": BAT, "k": BEETLE, "q": FROG, "j": FISH, "g": GHOST}
WALKERS = {SLIME, SPIKY, BEETLE, FROG}
MAX_ENEMIES = 3
COLS, ROWS = 20, 12
SPRITE_H = 21
PLATFORM_TILES = 3                                      # Breite des Bretts in Kacheln


def tile_grid(lines):
    """Kacheltypen eines Bildschirms (Nummern wie sprites.GAME_TILES)."""
    types = {name: i for i, (name, _) in enumerate(sprites.GAME_TILES)}
    return [[types[TILE_CHARS[ch]] if ch in TILE_CHARS else 0 for ch in line] for line in lines]


def platforms(lines):
    """Bewegliche Plattformen: Liste (Zeile, Startspalte, linke Grenze, rechte Grenze)."""
    found = []
    for row, line in enumerate(lines):
        starts = [c for c, ch in enumerate(line) if ch == "M"]
        ends = [c for c, ch in enumerate(line) if ch == "m"]
        if len(starts) != len(ends) or len(starts) > 1:
            raise SystemExit(f"Zeile {line!r}: zu jeder Plattform M gehoert genau eine Marke m (eine pro Zeile)")
        for start, end in zip(starts, ends):
            if max(start, end) + PLATFORM_TILES > COLS:
                raise SystemExit(f"Zeile {line!r}: Plattform ragt rechts aus dem Bild")
            found.append((row, start, min(start, end), max(start, end)))
    return found


def tile_sizes():
    """Liest Breite/Hoehe der Dekorationen aus tiles.inc."""
    text = open(os.path.join(HERE, "..", "sprites", "tiles.inc")).read()
    return {name: (int(re.search(rf"TILE_{name.upper()}_W = (\d+)", text).group(1)),
                   int(re.search(rf"TILE_{name.upper()}_H = (\d+)", text).group(1)))
            for name in DECO_ORDER}


def compile_screen(number, lines, sizes):
    if len(lines) != ROWS or any(len(line) != COLS for line in lines):
        raise SystemExit(f"Bildschirm {number}: muss {COLS} x {ROWS} Zeichen gross sein")
    solid = {i for i, (_, flags) in enumerate(sprites.GAME_TILES) if flags & sprites.FL_SOLID}
    grid = tile_grid(lines)

    def is_solid(col, row):
        return 0 <= col < COLS and 0 <= row < ROWS and grid[row][col] in solid

    def half(px):                                # x-Position in 2-Pixel-Schritten
        return min(296, max(2, px)) // 2

    decos, enemies, start = [], [], None
    for row, line in enumerate(lines):
        for col, ch in enumerate(line):
            if ch in DECO_CHARS:
                name = DECO_CHARS[ch]
                w, h = sizes[name]
                char_col, char_row = col * 2, (2 + 2 * row) - h + 1
                if char_col + w > 40 or char_row < 1:
                    raise SystemExit(f"Bildschirm {number}: {name} bei {col},{row} ragt aus dem Bild")
                decos.append((DECO_ORDER.index(name), char_col, char_row))
            elif ch in ENEMY_CHARS:
                kind = ENEMY_CHARS[ch]
                left = right = col
                if kind == BAT:                  # Fledermaus: bis zu 4 Kacheln je Seite
                    while left > max(0, col - 4) and not is_solid(left - 1, row):
                        left -= 1
                    while right < min(COLS - 1, col + 4) and not is_solid(right + 1, row):
                        right += 1
                    y = 8 + 16 * row
                elif kind == GHOST:              # Geist: bleibt in seiner Spalte, schwebt 2 Kacheln tief
                    y = 8 + 16 * row
                elif kind == FISH:               # Fisch: taucht aus dieser Wasserkachel auf
                    if sprites.GAME_TILES[grid[row + 1][col] if row + 1 < ROWS else 0][0] != "water_fill":
                        raise SystemExit(f"Bildschirm {number}: Fisch bei {col},{row} braucht Wasser unter sich")
                    y = 8 + 16 * row + 10
                else:                            # Laeufer: so weit der Boden reicht
                    if not is_solid(col, row + 1):
                        raise SystemExit(f"Bildschirm {number}: Gegner bei {col},{row} hat keinen Boden")
                    while left > 0 and not is_solid(left - 1, row) and is_solid(left - 1, row + 1):
                        left -= 1
                    while right < COLS - 1 and not is_solid(right + 1, row) and is_solid(right + 1, row + 1):
                        right += 1
                    y = 8 + 16 * (row + 1) - SPRITE_H
                enemies.append((kind, half(col * 16 - 4), y, half(left * 16 - 4), half(right * 16 - 4)))
            elif ch == "P":
                start = (max(0, col * 16 - 4), 8 + 16 * (row + 1) - SPRITE_H)
            elif ch not in TILE_CHARS and ch not in " Mm":
                raise SystemExit(f"Bildschirm {number}: unbekanntes Zeichen {ch!r}")
    for row, begin, left, right in platforms(lines):
        # Oberkante des Bretts = Oberkante der Kachelzeile
        y = 8 + 16 * row - sprites.PLATFORM_SURFACE
        enemies.append((PLATFORM, begin * 8, y, left * 8, right * 8))
    if len(enemies) > MAX_ENEMIES:
        raise SystemExit(f"Bildschirm {number}: hoechstens {MAX_ENEMIES} Figuren/Plattformen")
    enemies += [(0, 0, 0, 0, 0)] * (MAX_ENEMIES - len(enemies))
    return grid, decos, enemies, start


def write_title():
    """Schreibt die Titel-Landschaft spaltenweise nach title.inc (Zeichen und Farben)."""
    tiles = sprites.build_tiles()
    _, layouts = sprites.build_charset(tiles)
    colours = {name: cols for name, _, cols in tiles}
    width, height = len(TITLE_STRIP[0]) * 2, len(TITLE_STRIP) * 2
    chars = [[0] * width for _ in range(height)]
    cols = [[8] * width for _ in range(height)]

    def put(name, char_col, char_row, skip_empty):
        for y, line in enumerate(layouts[name]):
            for x, char in enumerate(line):
                if char or not skip_empty:
                    chars[char_row + y][char_col + x] = char
                    cols[char_row + y][char_col + x] = colours[name][y][x] | 8

    for kinds, skip in ((DECO_CHARS, True), (TILE_CHARS, False)):     # Dekoration zuerst
        for row, line in enumerate(TITLE_STRIP):
            if len(line) * 2 != width:
                raise SystemExit("Titel-Landschaft: alle Zeilen muessen gleich lang sein")
            for col, ch in enumerate(line):
                if ch in kinds:
                    name = kinds[ch]
                    h, w = len(layouts[name]), len(layouts[name][0])
                    top = 2 * row + 2 - h
                    if top < 0 or col * 2 + w > width:
                        raise SystemExit(f"Titel-Landschaft: {name} bei {col},{row} ragt aus dem Bild")
                    put(name, col * 2, top, skip)
    with open(os.path.join(HERE, "title.inc"), "w") as f:
        f.write("; erzeugt von levels.py - nicht von Hand aendern\n")
        f.write(f"STRIP_COLS = {width}\nSTRIP_ROWS = {height}\n")
        for label, grid in (("strip_chars", chars), ("strip_colours", cols)):
            f.write(f"{label}    ; eine Zeile pro Bildschirmspalte, von oben nach unten\n")
            for x in range(width):
                f.write("    !byte " + ", ".join(str(grid[y][x]) for y in range(height)) + "\n")


def main():
    write_title()
    sizes = tile_sizes()
    compiled, last, level_no, sub = [], [], [], []
    for number, level in enumerate(LEVELS, start=1):
        for i, lines in enumerate(level):
            screen = compile_screen(f"{number}.{i + 1}", lines, sizes)
            if i == 0 and screen[3] is None:
                raise SystemExit(f"Level {number}: erster Bildschirm braucht einen Startpunkt P")
            compiled.append(screen)
            last.append(1 if i == len(level) - 1 else 0)
            sub.append(i + 1)
            level_no.append(number)
        if not any("F" in line for line in level[-1]):
            raise SystemExit(f"Level {number}: letzter Bildschirm braucht eine Zielfahne F")
    starts = [screen[3] or (44, 147) for screen in compiled]
    with open(os.path.join(HERE, "levels.inc"), "w") as f:
        f.write("; erzeugt von levels.py - nicht von Hand aendern\n")
        f.write(f"NUM_SCREENS = {len(compiled)}\n")
        f.write(f"LEVEL_PAGES = {(len(compiled) * COLS * ROWS + 255) // 256}\n")
        f.write("scr_last  !byte " + ", ".join(str(v) for v in last) + "    ; 1 = letzter Bildschirm des Levels\n")
        f.write("scr_level !byte " + ", ".join(str(v) for v in level_no) + "\n")
        f.write("scr_sub   !byte " + ", ".join(str(v) for v in sub) + "    ; Bildschirm innerhalb des Levels\n")
        f.write("scr_sky   !byte " + ", ".join(str(SKY[v - 1][0]) for v in level_no) + "\n")
        f.write("scr_text  !byte " + ", ".join(str(SKY[v - 1][1]) for v in level_no) + "\n")
        f.write("start_xlo !byte " + ", ".join(str(x & 255) for x, _ in starts) + "\n")
        f.write("start_xhi !byte " + ", ".join(str(x >> 8) for x, _ in starts) + "\n")
        f.write("start_y   !byte " + ", ".join(str(y) for _, y in starts) + "\n")
        n = range(len(compiled))
        f.write("map_lo !byte " + ", ".join(f"<(WORK + {i * 240})" for i in n) + "\n")
        f.write("map_hi !byte " + ", ".join(f">(WORK + {i * 240})" for i in n) + "\n")
        f.write("deco_lo !byte " + ", ".join(f"<deco_{i}" for i in n) + "\n")
        f.write("deco_hi !byte " + ", ".join(f">deco_{i}" for i in n) + "\n")
        f.write("enemy_lo !byte " + ", ".join(f"<enemy_{i}" for i in n) + "\n")
        f.write("enemy_hi !byte " + ", ".join(f">enemy_{i}" for i in n) + "\n")
        for i, (_, decos, enemies, _) in enumerate(compiled):
            f.write(f"deco_{i}    ; Nummer, Spalte, Zeile (in Zeichen)\n")
            for deco in decos:
                f.write("    !byte " + ", ".join(str(v) for v in deco) + "\n")
            f.write("    !byte $ff\n")
            f.write(f"enemy_{i}   ; Typ, x/2, y, links/2, rechts/2\n")
            for enemy in enemies:
                f.write("    !byte " + ", ".join(str(v) for v in enemy) + "\n")
        f.write("level_maps\n")
        for i, (grid, _, _, _) in enumerate(compiled):
            f.write(f"    ; Bildschirm {i}\n")
            for row in grid:
                f.write("    !byte " + ", ".join(str(v) for v in row) + "\n")
        f.write(f"    !fill {(-len(compiled) * COLS * ROWS) % 256}, 0\n")
    print(f"{len(LEVELS)} Level, {len(compiled)} Bildschirme -> levels.inc")


if __name__ == "__main__":
    main()
