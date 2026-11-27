"""Wandelt KI-Bilder in C64-Pixel-Art um (Overlay-Sprites und Zeichensatz-Kacheln)."""
from collections import deque
from PIL import Image

C64 = [
    (0x00, 0x00, 0x00), (0xFF, 0xFF, 0xFF), (0x81, 0x33, 0x38), (0x75, 0xCE, 0xC8),
    (0x8E, 0x3C, 0x97), (0x56, 0xAC, 0x4D), (0x2E, 0x2C, 0x9B), (0xED, 0xF1, 0x71),
    (0x8E, 0x50, 0x29), (0x55, 0x38, 0x00), (0xC4, 0x6C, 0x71), (0x4A, 0x4A, 0x4A),
    (0x7B, 0x7B, 0x7B), (0xA9, 0xFF, 0x9F), (0x70, 0x6D, 0xEB), (0xB2, 0xB2, 0xB2),
]
NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))


# ------------------------------------------------------------- Freistellen
def is_magenta(rgb):
    """Hintergrundfarbe der KI-Bilder (Magenta/Pink, auch dunklere Schatten)."""
    r, g, b = rgb
    return r > 120 and b > 80 and r >= b * 0.95 and g < min(r, b) * 0.6


def is_dark(rgb):
    return max(rgb) < 85


def cut_out(img):
    """Entfernt den Magenta-Hintergrund per Flutfuellung vom Rand aus.

    Liefert (RGB-Bild, Maske) - Maske True = gehoert zur Figur.
    """
    img = img.convert("RGB")
    w, h = img.size
    px = img.load()
    mask = [[True] * w for _ in range(h)]
    queue = deque([(x, y) for x in range(w) for y in (0, h - 1)]
                  + [(x, y) for y in range(h) for x in (0, w - 1)])
    while queue:
        x, y = queue.popleft()
        if 0 <= x < w and 0 <= y < h and mask[y][x] and is_magenta(px[x, y]):
            mask[y][x] = False
            queue.extend((x + ax, y + ay) for ax, ay in NEIGHBOURS)
    return img, mask


def split_frames(mask, min_gap=8, min_size=24):
    """Zerlegt ein Sprite-Sheet in Einzelfiguren (getrennt durch leere Spalten).

    Liefert eine Liste von Rechtecken (x0, y0, x1, y1).
    """
    w = len(mask[0])
    # Spalten mit nur ein paar Stoerpixeln gelten als leer.
    filled = [sum(row[x] for row in mask) >= 3 for x in range(w)]
    spans, start, gap = [], None, 0
    for x in range(w + 1):
        if x < w and filled[x]:
            start = x if start is None else start
            gap = 0
        elif start is not None:
            gap += 1
            if gap >= min_gap or x == w:
                spans.append((start, x - gap + 1))
                start, gap = None, 0
    boxes = []
    for x0, x1 in spans:
        ys = [y for y, row in enumerate(mask) if sum(row[x0:x1]) >= 3]
        if x1 - x0 >= min_size and ys:
            boxes.append((x0, min(ys), x1, max(ys) + 1))
    return boxes


def whole(mask):
    boxes = split_frames(mask, min_gap=len(mask[0]))
    return boxes[0]


# ------------------------------------------------------------- Abtasten
def sample(img, mask, box, cols, rows, px_w, px_h, align="bottom", dark_share=0.4):
    """Tastet `box` in ein Raster cols x rows ab.

    px_w/px_h: Groesse eines Zielpixels in Quellpixeln (legt den Massstab fest).
    Zelle = None (leer), "#" (dunkel/Kontur) oder (r, g, b).
    Figur wird waagerecht zentriert, senkrecht nach `align` ausgerichtet.
    """
    px = img.load()
    bx0, by0, bx1, by1 = box
    used_c = min(cols, max(1, round((bx1 - bx0) / px_w)))
    used_r = min(rows, max(1, round((by1 - by0) / px_h)))
    off_c = (cols - used_c) // 2
    off_r = {"bottom": rows - used_r, "top": 0}.get(align, (rows - used_r) // 2)
    grid = [[None] * cols for _ in range(rows)]
    for r in range(used_r):
        for c in range(used_c):
            sx0 = int(bx0 + (bx1 - bx0) * c / used_c)
            sx1 = max(sx0 + 1, int(bx0 + (bx1 - bx0) * (c + 1) / used_c))
            sy0 = int(by0 + (by1 - by0) * r / used_r)
            sy1 = max(sy0 + 1, int(by0 + (by1 - by0) * (r + 1) / used_r))
            empty = dark = n = 0
            acc = [0, 0, 0]
            for y in range(sy0, sy1):
                for x in range(sx0, sx1):
                    if not mask[y][x]:
                        empty += 1
                    elif is_dark(px[x, y]):
                        dark += 1
                    else:
                        n += 1
                        for i in range(3):
                            acc[i] += px[x, y][i]
            if empty > (empty + dark + n) * 0.5:
                continue
            if n == 0 or dark >= (dark + n) * dark_share:
                grid[off_r + r][off_c + c] = "#"
            else:
                grid[off_r + r][off_c + c] = tuple(v // n for v in acc)
    return grid


def add_outline(grid):
    """Schliesst die Kontur: leere Zellen neben Farbzellen werden dunkel."""
    rows, cols = len(grid), len(grid[0])
    coloured = [[isinstance(v, tuple) for v in row] for row in grid]
    for y in range(rows):
        for x in range(cols):
            if grid[y][x] is None and any(
                    0 <= x + ax < cols and 0 <= y + ay < rows and coloured[y + ay][x + ax]
                    for ax, ay in NEIGHBOURS):
                grid[y][x] = "#"


def _vivid(rgb):
    """C64-Farben sind blass, KI-Bilder kraeftig: fuer den Vergleich aufhellen."""
    hi = max(rgb) or 1
    return tuple(min(255, v * 235 // hi) for v in rgb)


def _dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


# ------------------------------------------------------------ Overlay-Sprites
SPR_W, SPR_H = 24, 21


def sprite_scale(boxes):
    """Gemeinsamer Massstab fuer alle Phasen einer Figur (Quellpixel pro Pixel)."""
    return max(max((x1 - x0) / (SPR_W - 2), (y1 - y0) / (SPR_H - 2)) for x0, y0, x1, y1 in boxes)


def _luma(rgb):
    return 0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2]


def to_overlay(img, mask, box, colours, scale, align="bottom", shade=True, highlight=True):
    """Figur als Sprite-Paar: Kontur hochaufgeloest + Farben in Multicolor.

    colours = (Sprite-Farbe, gemeinsame Farbe 1, gemeinsame Farbe 2) als C64-Nummern.
    Ergebnis: (hires, multi)
      hires: 21 Zeilen x 24 Zeichen aus . #
      multi: 21 Zeilen x 12 Zeichen aus . o (Sprite-Farbe) a (gemeinsam 1) b (gemeinsam 2)

    Farbabstufungen (Licht kommt von links oben):
      shade:     Schatten = schwarzes Punktraster im Kontur-Sprite ueber der Farbe,
                 an der rechten/unteren Innenkante und wo die Vorlage dunkler ist
      highlight: Glanzlicht = gemeinsame Farbe 2 an der oberen Innenkante
    """
    inner = sample(img, mask, box, SPR_W - 2, SPR_H - 2, scale, scale, align, dark_share=0.4)
    grid = [[None] * SPR_W] + [[None] + row + [None] for row in inner] + [[None] * SPR_W]
    add_outline(grid)
    targets = [_vivid(C64[c]) for c in colours]

    def cell(x, y):
        return grid[y][x] if 0 <= x < SPR_W and 0 <= y < SPR_H else None

    def is_edge(x, y):
        """Konturpixel am Rand der Figur (nicht Augen o.ae. im Inneren)."""
        return cell(x, y) == "#" and any(cell(x + ax, y + ay) is None for ax, ay in NEIGHBOURS)

    hires = [["#" if v == "#" else "." for v in row] for row in grid]
    multi = []
    for row in grid:
        line = []
        for x in range(0, SPR_W, 2):
            pair = [v for v in row[x:x + 2] if isinstance(v, tuple)]
            if pair:
                rgb = tuple(sum(p[i] for p in pair) // len(pair) for i in range(3))
                dist = [_dist(rgb, t) for t in targets]
                line.append("oab"[dist.index(min(dist))])
            else:
                line.append(".")
        multi.append(line)

    main = [(x, y) for y in range(SPR_H) for x in range(SPR_W)
            if isinstance(grid[y][x], tuple) and multi[y][x // 2] == "o"]
    if main and shade:
        lumas = sorted(_luma(grid[y][x]) for x, y in main)
        typical = lumas[len(lumas) // 2]
        for x, y in main:
            dark_in_source = _luma(grid[y][x]) < 0.7 * typical
            near_edge = is_edge(x + 1, y) or is_edge(x, y + 1) or is_edge(x + 2, y) or \
                is_edge(x, y + 2) or is_edge(x + 1, y + 1)
            # Nur dicke Koerperteile schattieren - duenne (Beine, Fluegel) wuerden nur dunkel
            thick = not any(is_edge(x - k, y) or is_edge(x, y - k) for k in (1, 2, 3))
            if (dark_in_source or (near_edge and thick)) and (x + y) % 2 == 0:
                hires[y][x] = "#"
    if main and highlight:
        for y in range(SPR_H):
            for fx in range(SPR_W // 2):
                x = fx * 2
                if multi[y][fx] != "o" or not all(isinstance(cell(x + i, y), tuple) for i in (0, 1)):
                    continue
                if is_edge(x, y - 1) and is_edge(x + 1, y - 1):
                    multi[y][fx] = "b"

    # Ein breites Farbpixel darf nicht ueber die Kontur hinausragen.
    for y in range(SPR_H):
        for x in range(SPR_W):
            if multi[y][x // 2] != "." and grid[y][x] is None:
                hires[y][x] = "#"
    return ["".join(row) for row in hires], ["".join(row) for row in multi]


# ------------------------------------------------------------------- Kacheln
BROWN_BIAS = 0.15     # gemeinsames Braun bevorzugen (Stamm, Schatten)
def to_tile(img, mask, box, chars_w, chars_h, shared, outline=True, align="bottom"):
    """Objekt als Zeichensatz-Kachel mit eigener Farbe pro Zeichen.

    shared = (Farbe fuer 'b', Farbe fuer 'k') als C64-Nummern (k = Kontur).
    Ergebnis: (art, colours)
      art:     Zeilen aus . b k c   (c = Farbe des jeweiligen Zeichens)
      colours: Raster chars_h x chars_w mit der Zeichenfarbe 0-7
    """
    cols, rows = chars_w * 4, chars_h * 8
    margin = 1 if outline else 0
    bx0, by0, bx1, by1 = box
    # Ein Zeichen-Pixel ist doppelt so breit wie hoch.
    scale = max((bx1 - bx0) / ((cols - 2 * margin) * 2), (by1 - by0) / (rows - 2 * margin))
    inner = sample(img, mask, box, cols - 2 * margin, rows - 2 * margin,
                   scale * 2, scale, align, dark_share=0.5)
    if margin:
        grid = [[None] * cols] + [[None] + row + [None] for row in inner] + [[None] * cols]
        add_outline(grid)
    else:
        grid = inner

    art = [["."] * cols for _ in range(rows)]
    colours = []
    for cy in range(chars_h):
        line = []
        for cx in range(chars_w):
            cells = [(x, y) for y in range(cy * 8, cy * 8 + 8) for x in range(cx * 4, cx * 4 + 4)]
            pixels = [grid[y][x] for x, y in cells if isinstance(grid[y][x], tuple)]
            best, best_err = 5, None
            for c in range(1, 8):
                err = sum(min(_dist(p, C64[shared[0]]) * BROWN_BIAS, _dist(p, C64[c])) for p in pixels)
                if best_err is None or err < best_err:
                    best, best_err = c, err
            line.append(best)
            for x, y in cells:
                v = grid[y][x]
                if v == "#":
                    art[y][x] = "k"
                elif isinstance(v, tuple):
                    art[y][x] = "b" if _dist(v, C64[shared[0]]) * BROWN_BIAS < _dist(v, C64[best]) else "c"
        colours.append(line)
    return ["".join(row) for row in art], colours
