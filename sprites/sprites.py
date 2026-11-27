#!/usr/bin/env python3
"""Grafik-Generator fuer das C64 Jump'n'Run.

FIGUREN (Held, Gegner) kommen als Vorlage von der Bild-KI (ai/raw/*.png, siehe
aigen.py) und werden auf C64-Format heruntergerechnet. Jede Figur besteht aus
ZWEI uebereinanderliegenden Sprites:
  - Kontur:  hochaufgeloest, 24 x 21 Pixel, einfarbig schwarz
  - Farben:  Multicolor, 12 x 21 breite Pixel
               o  Sprite-Farbe      (Bitpaar 10, $D027+n, pro Sprite)
               a  weiss             (Bitpaar 01, $D025, fuer alle gleich)
               b  gelb              (Bitpaar 11, $D026, fuer alle gleich)

KACHELN (Level, Hintergrund) sind Multicolor-Zeichen, 4 x 8 breite Pixel pro
Zeichen. Kleine Kacheln sind unten von Hand gezeichnet, grosse Objekte (Baum,
Busch, Wolke) kommen ebenfalls von der Bild-KI.
  .  Hintergrund = hellblau (Bitpaar 00, $D021)
  b  braun                  (Bitpaar 01, $D022)
  k  schwarz                (Bitpaar 10, $D023)
  c  Zeichenfarbe           (Bitpaar 11, Farb-RAM, Farben 0-7, pro Zeichen)

Aufruf:  python3 sprites.py
Erzeugt: sprites.bin  (64 Bytes pro Sprite-Block, je Phase: Kontur + Farben)
         sprites.inc  (Block-Nummern und Farben fuer acme)
         chars.bin    (Zeichensatz, 8 Bytes pro Zeichen)
         tiles.inc    (Kacheln, Spiel-Kacheltypen, Animationen)
         preview.png  (Uebersicht aller Grafiken)
         scene.png    (Beispielszene in C64-Aufloesung 320x200)
"""
import os
from PIL import Image, ImageDraw

import convert
from convert import C64

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "ai", "raw")

BLACK, WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW, ORANGE, BROWN = range(10)
LIGHT_RED, LIGHT_GREEN, LIGHT_BLUE = 10, 13, 14

SPR_OUTLINE, SPR_MC1, SPR_MC2 = BLACK, WHITE, YELLOW
CHR_BG, CHR_MC1, CHR_MC2 = LIGHT_BLUE, BROWN, BLACK


def rows(text):
    return [line.strip() for line in text.strip().splitlines()]


# =============================================================== FIGUREN ====
# (Name, Vorlage, Sprite-Farbe, Ausrichtung, Phasen in Reihenfolge der Vorlage,
#  Blickrichtung der Vorlage)  - die Gegenrichtung wird gespiegelt erzeugt.
FIGURES = [
    ("fox", "fox_sheet_c", ORANGE, "bottom", ["walk1", "walk2", "idle", "jump"], "r"),
    ("slime", "slime_sheet_c", GREEN, "bottom", ["1", "2"], None),
    ("spiky", None, RED, "bottom", ["1", "2"], "l"),      # gezeichnet: spiky_frame()
    ("bat", "bat_sheet_b", PURPLE, "center", ["1", "2"], None),
    ("beetle", "beetle_sheet_b", BLUE, "bottom", ["1", "2"], "l"),
    ("frog", "frog_sheet_a", LIGHT_GREEN, "bottom", ["sit", "jump"], "l"),
    ("fish", None, LIGHT_RED, "center", ["up", "down"], None),       # gezeichnet: fish_frame()
    ("ghost", "ghost_sheet_a", WHITE, "center", ["1", "2"], None),
    ("platform", None, ORANGE, "top", [""], None),                # gezeichnet: platform_frame()
]
# Figuren, bei denen das gemeinsame Gelb nicht als Flaechenfarbe taugt (gelbgruener Frosch)
NO_YELLOW = {"frog"}
# Figuren ohne gelbes Glanzlicht
NO_HIGHLIGHT = {"ghost"}


# Der Stachler (Igel) ist direkt in C64-Aufloesung gezeichnet, weil feine Stacheln
# beim Herunterrechnen einer KI-Vorlage verloren gehen. Blick nach links.
# Farben (12 breite Pixel pro Zeile): o Rot, a Weiss, b Gelb
SPIKY_COLOURS = rows("""
    ............
    ............
    ...b..b..b..
    ...b..b..b..
    ..bbbbbbbbb.
    ..bbbbbbbbbb
    ..oooooooob.
    .oooooobooob
    .oaaooobooo.
    .oaaooooobob
    ooooooooobo.
    ooooooboooob
    .oooooboooo.
    .oooooooobob
    .oooooooobo.
    .oooooooooo.
    ..oooooooo..
    ..oooooooo..
    ..oooooooo..
""")
SPIKY_FEET = (["..oo....oo..", "..oo....oo.."], [".oo......oo.", ".oo......oo."])
# Schwarze Einzelpixel im Kontur-Sprite (x 0-23, y 0-20): machen die Stacheln spitz
SPIKY_DETAILS = (
    [(6, 2), (12, 2), (18, 2)]                              # Spitzen der Rueckenstacheln
    + [(4, 4), (9, 4), (10, 4), (15, 4), (16, 4), (21, 4)]  # Kerben zwischen den Stacheln
    + [(14, 7), (18, 9), (12, 11), (18, 13)]                # Spitzen der kleinen Stacheln
    + [(14, 9), (15, 9), (18, 11), (19, 11), (12, 13), (13, 13), (18, 15), (19, 15)]   # Schatten darunter
    + [(7, 7), (6, 7), (5, 8), (4, 8)]                      # boese Augenbraue
    + [(5, 9), (6, 9)]                                      # Pupille
    + [(0, 10), (1, 10), (0, 11)]                           # Nase
    + [(2, 13), (3, 13), (4, 13), (5, 12)]                  # Mund
)


def drawn_frame(multi, details, shade_from=None):
    """Macht aus gezeichneten Farben und Detailpixeln ein Sprite-Paar:
    Kontur aussen herum, optional Schatten-Punktraster ab Zeile shade_from.
    Liefert (Kontur 24 x 21, Farben 12 x 21) wie convert.to_overlay()."""
    multi = multi + ["." * 12] * (21 - len(multi))
    solid = [[multi[y][x // 2] != "." for x in range(24)] for y in range(21)]

    def inside(x, y):
        return 0 <= x < 24 and 0 <= y < 21 and solid[y][x]

    black = set(details)
    for y in range(21):
        for x in range(24):
            if not solid[y][x] and any(inside(x + ax, y + ay) for ax, ay in convert.NEIGHBOURS):
                black.add((x, y))                         # Kontur aussen um die Figur
            elif solid[y][x] and x in (0, 23):
                black.add((x, y))                         # am Sprite-Rand: Kontur innen
            elif shade_from is not None and multi[y][x // 2] == "o" and y >= shade_from and (x + y) % 2 == 0:
                black.add((x, y))                         # Schatten als Punktraster
    hires = ["".join("#" if (x, y) in black else "." for x in range(24)) for y in range(21)]
    return hires, multi


def spiky_frame(phase):
    return drawn_frame(SPIKY_COLOURS + SPIKY_FEET[phase], SPIKY_DETAILS, shade_from=17)


# Bewegliche Plattform: ein Holzbrett. Das Spiel zeigt das Sprite doppelt so breit
# (48 Pixel); die Oberflaeche ist Zeile PLATFORM_SURFACE des Sprites.
PLATFORM_SURFACE = 1
PLATFORM_COLOURS = ["............", "bbbbbbbbbbbb", "bbbbbbbbbbbb", "oooooooooooo", "oooooooooooo", "oooooooooooo"]
PLATFORM_DETAILS = ([(x, y) for x in (7, 15) for y in range(1, 6)]          # Fugen zwischen den Brettern
                    + [(3, 3), (11, 3), (19, 3)]                           # Naegel
                    + [(x, 5) for x in range(1, 23, 2)])                   # dunkle Unterkante


# Springender Fisch, Kopf nach oben; fuer den Rueckweg wird er umgedreht.
FISH_COLOURS = rows("""
    ............
    .....oo.....
    ....oooo....
    ...oaooao...
    ...oaooao...
    ...oooooo...
    ..boooooob..
    .bboooooobb.
    .bboooooobb.
    ..boooooob..
    ...oooooo...
    ...oooooo...
    ....oooo....
    ....oooo....
    .....oo.....
    ....boob....
    ...bbbbbb...
    ..bbb..bbb..
    ..bb....bb..
""")
FISH_DETAILS = ([(9, 4), (14, 4)]                                  # Pupillen
                + [(10, 2), (11, 2), (12, 2), (13, 2)]             # Maul
                + [(10, 8), (13, 8), (11, 10), (12, 12)]           # Schuppen
                + [(4, 8), (19, 8), (8, 17), (15, 17)])            # Flossenstrahlen


def fish_frame(phase):
    hires, multi = drawn_frame(FISH_COLOURS, FISH_DETAILS, shade_from=None)
    return (hires, multi) if phase == 0 else (hires[::-1], multi[::-1])


def platform_frame(phase):
    return drawn_frame(PLATFORM_COLOURS, PLATFORM_DETAILS)


# Figuren, die nicht aus einer KI-Vorlage kommen, sondern gezeichnet sind
DRAWN = {"spiky": spiky_frame, "platform": platform_frame, "fish": fish_frame}


def build_figures():
    """Liefert Liste (Name, Kontur, Farben, Sprite-Farbe)."""
    frames = []
    for name, source, colour, align, phases, facing in FIGURES:
        if source is None:
            made = [(phase,) + DRAWN[name](i) for i, phase in enumerate(phases)]
        else:
            img, mask = convert.cut_out(Image.open(os.path.join(RAW, source + ".png")))
            boxes = convert.split_frames(mask)
            if len(boxes) != len(phases):
                raise SystemExit(f"{source}: {len(boxes)} Figuren gefunden, erwartet {len(phases)}")
            scale = convert.sprite_scale(boxes)
            third = colour if name in NO_YELLOW else SPR_MC2
            made = [(phase,) + convert.to_overlay(img, mask, box, (colour, SPR_MC1, third), scale, align,
                                                  highlight=name not in NO_HIGHLIGHT)
                    for phase, box in zip(phases, boxes)]
        if facing is None:
            frames += [(f"{name}_{p}".rstrip("_"), h, m, colour) for p, h, m in made]
        else:
            other = "l" if facing == "r" else "r"
            frames += [(f"{name}_{p}_{facing}", h, m, colour) for p, h, m in made]
            frames += [(f"{name}_{p}_{other}", [r[::-1] for r in h], [r[::-1] for r in m], colour)
                       for p, h, m in made]
    return frames


# =============================================================== KACHELN ====

BRICK = rows("""
    ccckccck
    ccckccck
    bbbkbbbk
    kkkkkkkk
    ckccckcc
    ckccckcc
    bkbbbkbb
    kkkkkkkk
""") * 2

BONUS = (["kkkkkkkk", "kcccccck"] + ["kcckkcbk"] * 7 + ["kcccccbk"]
         + ["kcckkcbk"] * 2 + ["kcccccbk"] * 2 + ["kbbbbbbk", "kkkkkkkk"])

BONUS_USED = (["kkkkkkkk", "kbbbbbbk", "kbkbbkbk"] + ["kbbbbbbk"] * 10
              + ["kbkbbkbk", "kbbbbbbk", "kkkkkkkk"])

GROUND_TOP = rows("""
    kkkkkkkk
    cccccccc
    cccccccc
    cccccccc
    cbcccbcc
    bbcbbbcb
    bbbbbbbb
    bbbbbbbb
    bkbbbbbb
    bbbbbbbb
    bbbbbbkb
    bbbbbbbb
    bbbbbbbb
    bbbkbbbb
    bbbbbbbb
    bbbbbbbb
""")

GROUND_FILL = rows("""
    bbbbbbbb
    bbbbbkbb
    bbbbbbbb
    bbbbbbbb
    bkbbbbbb
    bbbbbbbb
    bbbbbbbb
    bbbbbbkb
    bbbbbbbb
    bbkbbbbb
    bbbbbbbb
    bbbbbbbb
    bbbbbbbb
    bbbbbkbb
    bbbbbbbb
    bbbbbbbb
""")

# Obere Zeichenreihe weiss (Schaum), untere blau - siehe WATER_TOP_COLOURS.
WATER_TOP_1 = rows("""
    ........
    ........
    ........
    ..cc....
    .cccc..c
    cccccccc
    cccccccc
    cccccccc
    cccccccc
    cc..cccc
    cccccccc
    cccccccc
    ccccc..c
    cccccccc
    c.cccccc
    cccccccc
""")
WATER_TOP_2 = [row[4:] + row[:4] for row in WATER_TOP_1]      # Wellen-Animation
WATER_TOP_COLOURS = [[WHITE, WHITE], [BLUE, BLUE]]

WATER_FILL = rows("""
    cccccccc
    cccccccc
    cccc..cc
    cccccccc
    cccccccc
    cccccccc
    c..ccccc
    cccccccc
    cccccccc
    cccccccc
    ccccc.cc
    cccccccc
    cccccccc
    cc..cccc
    cccccccc
    cccccccc
""")

# Sterne zum Einsammeln sind Zeichen (keine Sprites) - 3 Phasen zum Drehen.
STAR_1 = rows("""
    ...kk...
    ...kk...
    ..kcck..
    ..kcck..
    ..kcck..
    kkkcckkk
    kcccccck
    kcccccck
    .kcccck.
    ..kcck..
    ..kcck..
    .kcccck.
    .kcccck.
    .kckkck.
    kck..kck
    kk....kk
""")
STAR_2 = (["...kk..."] * 2 + ["..kcck.."] * 3 + [".kkcckk."] + [".kcccck."] * 2
          + ["..kcck.."] * 4 + [".kcccck.", ".kckkck.", ".kk..kk.", "........"])
STAR_3 = ["...kk..."] + ["..kcck.."] * 14 + ["...kk..."]


def hill():
    """Hintergrund-Huegel, 32 x 32 breite Pixel, gerastert = wirkt entfernt."""
    width, height = 32, 32

    def top(x):
        return height - 30 * (1 - ((x - 15.5) / 16.5) ** 2)

    return ["".join("." if y < top(x) else "c" if y < top(x) + 2 or (x + y) % 2 == 0 else "."
                    for x in range(width)) for y in range(height)]


# Zielfahne: oben Fahne, darunter Mast
FLAG_TOP = rows("""
    .kk.....
    kbbk....
    kbbkkk..
    .kbccckk
    .kbcccck
    .kbcccck
    .kbccckk
    .kbckk..
""") + [".kbk...."] * 8
FLAG_POLE = [".kbk...."] * 16

# Halber Stein: nur die obere Haelfte der Kachel ist fest - duenne Plattform,
# unter der mehr Platz zum Springen bleibt.
HALF_BRICK = BRICK[:8] + ["........"] * 8

# Juwel: zaehlt fuenf Sterne, liegt an schwer erreichbaren Stellen. 2 Phasen (Funkeln).
GEM_1 = rows("""
    ........
    ..kkkk..
    .kcccck.
    kcckccck
    kckcccck
    kkkkkkkk
    kcccccck
    .kcccck.
    .kcccck.
    ..kcck..
    ..kcck..
    ...kk...
    ...kk...
    ........
    ........
    ........
""")
GEM_2 = GEM_1[:3] + ["kccckcck", "kcccckck"] + GEM_1[5:]

# Von Hand: (Name, Pixel, Zeichenfarbe oder Farbraster)
HAND_TILES = [
    ("brick", BRICK, RED),
    ("bonus", BONUS, YELLOW),
    ("bonus_used", BONUS_USED, YELLOW),
    ("ground_top", GROUND_TOP, GREEN),
    ("ground_fill", GROUND_FILL, GREEN),
    ("water_top", WATER_TOP_1, WATER_TOP_COLOURS),
    ("water_fill", WATER_FILL, BLUE),
    ("star", STAR_1, YELLOW),
    ("flag_top", FLAG_TOP, RED),
    ("flag_pole", FLAG_POLE, RED),
    ("half_brick", HALF_BRICK, RED),
    ("gem", GEM_1, PURPLE),
    ("hill", hill(), GREEN),
]

# Animierte Kacheln: das Spiel tauscht die Zeichendaten im Zeichensatz aus.
# Diese Kacheln bekommen eigene Zeichen, die sonst niemand mitbenutzt.
ANIMATIONS = {
    "star": [STAR_1, STAR_2, STAR_3, STAR_2],
    "water_top": [WATER_TOP_1, WATER_TOP_2],
    "gem": [GEM_1, GEM_2],
}

# Kacheltypen des Spiels (Nummer = Position in der Liste), alle 2 x 2 Zeichen.
FL_SOLID, FL_DEADLY, FL_STAR, FL_GOAL, FL_HALF, FL_GEM = 1, 2, 4, 8, 16, 32
GAME_TILES = [
    ("empty", 0),
    ("ground_top", FL_SOLID),
    ("ground_fill", FL_SOLID),
    ("brick", FL_SOLID),
    ("bonus", FL_SOLID),
    ("bonus_used", FL_SOLID),
    ("water_top", FL_DEADLY),
    ("water_fill", FL_DEADLY),
    ("star", FL_STAR),
    ("flag_top", FL_GOAL),
    ("flag_pole", FL_GOAL),
    ("half_brick", FL_SOLID | FL_HALF),
    ("gem", FL_STAR | FL_GEM),
]
MAX_CHARS = 192          # Zeichen 192-255 sind fuer die Schrift reserviert

# Von der Bild-KI: (Name, Vorlage, Breite und Hoehe in Zeichen, Kontur ja/nein)
AI_TILES = [
    ("cloud", "cloud_b", 6, 2, False),
    ("bush", "bush_c", 4, 2, True),
    ("tree", "tree_b", 6, 7, True),
]


def build_tiles():
    """Liefert Liste (Name, Pixel, Farbraster)."""
    tiles = []
    for name, art, colour in HAND_TILES:
        if isinstance(colour, int):
            colour = [[colour] * (len(art[0]) // 4) for _ in range(len(art) // 8)]
        tiles.append((name, art, colour))
    for name, source, w, h, outline in AI_TILES:
        img, mask = convert.cut_out(Image.open(os.path.join(RAW, source + ".png")))
        art, colours = convert.to_tile(img, mask, convert.whole(mask), w, h,
                                       (CHR_MC1, CHR_MC2), outline)
        tiles.append((name, art, colours))
    return tiles


# ================================================================ AUSGABE ====

MULTI_BITS = {".": 0b00, "a": 0b01, "o": 0b10, "b": 0b11}
CHR_BITS = {".": 0b00, "b": 0b01, "k": 0b10, "c": 0b11}


def pack(pixels, bits):
    value = 0
    for ch in pixels:
        value = (value << 2) | bits[ch]
    return value


def encode_hires(art):
    data = bytearray()
    for row in art:
        for i in range(0, 24, 8):
            data.append(int(row[i:i + 8].replace(".", "0").replace("#", "1"), 2))
    return bytes(data) + b"\0"


def encode_multi(art):
    return bytes(pack(row[i:i + 4], MULTI_BITS) for row in art for i in (0, 4, 8)) + b"\0"


def char_bytes(art, cx, cy):
    return bytes(pack(art[cy * 8 + r][cx * 4:cx * 4 + 4], CHR_BITS) for r in range(8))


def build_charset(tiles):
    """Zerlegt alle Kacheln in Zeichen, doppelte werden nur einmal gespeichert."""
    chars = [bytes(8)]                      # Zeichen 0 = leer (Himmel)
    shared = {chars[0]: 0}                  # Zeichen, die mehrfach benutzt werden duerfen
    layouts = {}
    for name, art, _ in tiles:
        if len(art) % 8 or any(len(row) != len(art[0]) or len(row) % 4 or set(row) - set(CHR_BITS)
                               for row in art):
            raise SystemExit(f"Kachel {name}: ungueltige Groesse oder Zeichen")
        grid = []
        for cy in range(len(art) // 8):
            line = []
            for cx in range(len(art[0]) // 4):
                char = char_bytes(art, cx, cy)
                if name in ANIMATIONS:
                    chars.append(char)
                    line.append(len(chars) - 1)
                else:
                    if char not in shared:
                        chars.append(char)
                        shared[char] = len(chars) - 1
                    line.append(shared[char])
            grid.append(line)
        layouts[name] = grid
    if len(chars) > MAX_CHARS:
        raise SystemExit(f"Zu viele Zeichen: {len(chars)} (maximal {MAX_CHARS})")
    return chars, layouts


def figure_image(hires, multi, colour, scale):
    """Sprite-Paar als RGBA-Bild; ein Pixel = scale x scale Bildpunkte."""
    img = Image.new("RGBA", (24 * scale, 21 * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    lookup = {"o": C64[colour], "a": C64[SPR_MC1], "b": C64[SPR_MC2]}
    for y in range(21):
        for x in range(24):
            if hires[y][x] == "#":
                rgb = C64[SPR_OUTLINE]
            elif multi[y][x // 2] != ".":
                rgb = lookup[multi[y][x // 2]]
            else:
                continue
            draw.rectangle([x * scale, y * scale, (x + 1) * scale - 1, (y + 1) * scale - 1], fill=rgb)
    return img


def tile_image(art, colours, scale):
    """Kachel als RGBA-Bild; ein breites Pixel = 2*scale x scale Bildpunkte."""
    img = Image.new("RGBA", (len(art[0]) * 2 * scale, len(art) * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            rgb = {"b": C64[CHR_MC1], "k": C64[CHR_MC2], "c": C64[colours[y // 8][x // 4]]}[ch]
            draw.rectangle([x * 2 * scale, y * scale, (x + 1) * 2 * scale - 1, (y + 1) * scale - 1],
                           fill=rgb)
    return img


def preview(path, figures, tiles, scale=4):
    items = [(n, figure_image(h, m, c, scale)) for n, h, m, c in figures]
    for n, a, c in tiles:
        items.append((n, tile_image(a, c, scale)))
        for i, frame in enumerate(ANIMATIONS.get(n, [])[1:], start=2):
            items.append((f"{n} ({i})", tile_image(frame, c, scale)))
    max_w, gap, x, y, line_h, places = 1300, 14, 14, 12, 0, []
    for name, im in items:
        w = max(im.width, 6 * len(name) + 4)
        if x + w > max_w:
            x, y, line_h = 14, y + line_h + 28, 0
        places.append((x, y))
        x += w + gap
        line_h = max(line_h, im.height)
    sheet = Image.new("RGB", (max_w, y + line_h + 28), C64[CHR_BG])
    draw = ImageDraw.Draw(sheet)
    for (name, im), (px, py) in zip(items, places):
        sheet.paste(im, (px, py), im)
        draw.text((px, py + im.height + 4), name, fill=(255, 255, 255))
    sheet.save(path)


def scene(path, figures, tiles, scale=3):
    """Beispielszene, 40 x 25 Zeichen = ein C64-Bildschirm."""
    img = Image.new("RGB", (320 * scale, 200 * scale), C64[CHR_BG])
    tile_art = {n: tile_image(a, c, scale) for n, a, c in tiles}
    fig_art = {n: figure_image(h, m, c, scale) for n, h, m, c in figures}

    def tile(name, col, row):               # Position in Zeichen
        img.paste(tile_art[name], (col * 8 * scale, row * 8 * scale), tile_art[name])

    def figure(name, x, y):                 # Position in Bildschirm-Pixeln
        img.paste(fig_art[name], (x * scale, y * scale), fig_art[name])

    for col, row in ((5, 3), (19, 5), (31, 2)):
        tile("cloud", col, row)
    tile("hill", 23, 17)
    tile("tree", 0, 14)
    tile("tree", 33, 14)
    tile("bush", 7, 19)
    for col in range(0, 40, 2):
        water = 16 <= col < 22
        tile("water_top" if water else "ground_top", col, 21)
        tile("water_fill" if water else "ground_fill", col, 23)
    for col, name in ((10, "brick"), (12, "bonus"), (14, "brick"), (26, "brick"), (28, "bonus_used")):
        tile(name, col, 13)
    for col in (10, 12, 14, 27):
        tile("star", col, 10)
    tile("flag_top", 36, 9)
    tile("flag_pole", 36, 11)
    ground = 21 * 8 - 21
    figure("fox_walk1_r", 92, ground)
    figure("slime_1", 172, ground)
    figure("spiky_1_l", 224, ground)
    figure("bat_1", 144, 52)
    img.save(path)


def main():
    figures = build_figures()
    tiles = build_tiles()

    with open(os.path.join(HERE, "sprites.bin"), "wb") as f:
        for _, hires, multi, _ in figures:
            f.write(encode_hires(hires) + encode_multi(multi))
    with open(os.path.join(HERE, "sprites.inc"), "w") as f:
        f.write("; erzeugt von sprites.py - nicht von Hand aendern\n")
        f.write("; Jede Phase belegt 2 Bloecke: SPR_x = Kontur (hochaufgeloest), SPR_x + 1 = Farben\n")
        f.write(f"SPR_BLOCKS = {len(figures) * 2}\n")
        f.write(f"PLAT_SURF = {PLATFORM_SURFACE}    ; Sprite-Zeile, auf der man auf der Plattform steht\n")
        f.write(f"SPR_OUTLINE = {SPR_OUTLINE}\nSPR_MC1 = {SPR_MC1}\nSPR_MC2 = {SPR_MC2}\n")
        for name, _, colour, _, _, _ in FIGURES:
            f.write(f"COL_{name.upper()} = {colour}\n")
        for i, (name, _, _, _) in enumerate(figures):
            f.write(f"SPR_{name.upper()} = {i * 2}\n")

    chars, layouts = build_charset(tiles)
    with open(os.path.join(HERE, "chars.bin"), "wb") as f:
        f.write(b"".join(chars))
    with open(os.path.join(HERE, "tiles.inc"), "w") as f:
        f.write("; erzeugt von sprites.py - nicht von Hand aendern\n")
        f.write("; tile_x = Zeichennummern, tile_x_col = Farb-RAM-Werte (Farbe + 8)\n")
        f.write(f"CHR_COUNT = {len(chars)}\n")
        f.write(f"CHR_BG = {CHR_BG}\nCHR_MC1 = {CHR_MC1}\nCHR_MC2 = {CHR_MC2}\n")
        for name, _, colours in tiles:
            grid = layouts[name]
            f.write(f"\nTILE_{name.upper()}_W = {len(grid[0])}\nTILE_{name.upper()}_H = {len(grid)}\n")
            f.write(f"tile_{name}\n")
            for line in grid:
                f.write("    !byte " + ", ".join(str(c) for c in line) + "\n")
            f.write(f"tile_{name}_col\n")
            for line in colours:
                f.write("    !byte " + ", ".join(str(c | 8) for c in line) + "\n")

        f.write("\n; ---- Kacheltypen des Spiels (2 x 2 Zeichen): tt_char0-3 / tt_col0-3 / tt_flags\n")
        f.write(f"FL_SOLID = {FL_SOLID}\nFL_DEADLY = {FL_DEADLY}\nFL_STAR = {FL_STAR}\nFL_GOAL = {FL_GOAL}\n")
        f.write(f"FL_HALF = {FL_HALF}\nFL_GEM = {FL_GEM}\n")
        colour_of = {name: colours for name, _, colours in tiles}
        quads = []
        for number, (name, flags) in enumerate(GAME_TILES):
            f.write(f"TT_{name.upper()} = {number}\n")
            if name == "empty":
                quads.append(([0, 0, 0, 0], [8, 8, 8, 8]))
                continue
            grid, cols = layouts[name], colour_of[name]
            if len(grid) != 2 or len(grid[0]) != 2:
                raise SystemExit(f"Spielkachel {name} muss 2 x 2 Zeichen gross sein")
            quads.append((grid[0] + grid[1], [c | 8 for c in cols[0] + cols[1]]))
        for i in range(4):
            f.write(f"tt_char{i} !byte " + ", ".join(str(q[0][i]) for q in quads) + "\n")
        for i in range(4):
            f.write(f"tt_col{i}  !byte " + ", ".join(str(q[1][i]) for q in quads) + "\n")
        f.write("tt_flags !byte " + ", ".join(str(flags) for _, flags in GAME_TILES) + "\n")
        f.write("\n; ---- Animationen: je Phase 32 Bytes, zu kopieren nach Zeichensatz + ANIM_x_CHAR * 8\n")
        for name, frames in ANIMATIONS.items():
            first = layouts[name][0][0]
            f.write(f"ANIM_{name.upper()}_CHAR = {first}\nANIM_{name.upper()}_FRAMES = {len(frames)}\n")
            f.write(f"anim_{name}\n")
            for art in frames:
                data = b"".join(char_bytes(art, cx, cy) for cy in range(2) for cx in range(2))
                f.write("    !byte " + ", ".join(str(v) for v in data) + "\n")

    preview(os.path.join(HERE, "preview.png"), figures, tiles)
    scene(os.path.join(HERE, "scene.png"), figures, tiles)
    print(f"{len(figures)} Figuren-Phasen ({len(figures) * 2} Sprite-Bloecke), "
          f"{len(tiles)} Kacheln aus {len(chars)} Zeichen")


if __name__ == "__main__":
    main()
