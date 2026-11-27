#!/usr/bin/env python3
"""Level-Pruefer: rechnet die Sprungphysik aus game.asm nach und prueft fuer
jeden Bildschirm, ob der Ausgang (bzw. die Zielfahne) erreichbar ist.

Gegner werden nicht beruecksichtigt - geprueft wird nur, ob die Spruenge
ueberhaupt zu schaffen sind. Bewegliche Plattformen gelten vereinfacht als
duenner Steg ueber ihre ganze Fahrstrecke (also: man erwischt sie immer).
Zusaetzlich meldet er Sterne, Juwelen und Bonusbloecke, an die der Fuchs
nicht herankommt.

Aufruf: python3 check.py
"""
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "sprites"))
import levels  # noqa: E402
import sprites  # noqa: E402

# Werte wie in game.asm
GRAVITY, JUMP_V, MAX_FALL, WALK = 0x40, -0x540, 5, 2
BOX_L, BOX_R, FEET_L, FEET_R, BOX_TOP, BOX_H = 5, 18, 6, 17, 3, 21

TYPES = {name: i for i, (name, _) in enumerate(sprites.GAME_TILES)}
FLAGS = [flags for _, flags in sprites.GAME_TILES]


class Screen:
    def __init__(self, lines, last):
        self.grid = levels.tile_grid(lines)
        for row, _, left, right in levels.platforms(lines):       # Fahrstrecke als duenner Steg
            for col in range(left, right + levels.PLATFORM_TILES):
                if self.grid[row][col] == 0:
                    self.grid[row][col] = TYPES["half_brick"]
        self.last = last

    def tile(self, x, y):
        y -= 8
        if y < 0 or (y >> 4) >= 12 or not 0 <= (x >> 4) < 20:
            return 0, None
        return self.grid[y >> 4][x >> 4], (x >> 4, y >> 4)

    def solid(self, x, y):
        flags = FLAGS[self.tile(x, y)[0]]
        if flags & sprites.FL_HALF and not y & 8:      # halber Stein: nur die obere Haelfte ist fest
            return 0
        return flags & sprites.FL_SOLID

    def column(self, x, py):
        return self.solid(x, py + BOX_TOP + 1) or self.solid(x, py + 12) or self.solid(x, py + BOX_H - 1)


def step(screen, st, direction, jump, touched):
    """Ein Bild Spielphysik. st = [px, py, frac, vy, on_ground, prev_jump].
    Liefert None, 'dead', 'goal' oder 'exit'."""
    px, py, frac, vy, ground, prev = st
    if jump:
        if not prev and ground:
            vy, ground = JUMP_V, 0
    elif vy < -0x200:
        vy = -0x200
    event = None
    if direction > 0:
        nx = px + WALK
        if not screen.column(nx + BOX_R, py):
            px = nx
            if px >= 300:
                if screen.last:
                    px = 298
                else:
                    event = "exit"
    elif direction < 0 and px >= WALK:
        nx = px - WALK
        if not screen.column(nx + BOX_L, py):
            px = nx
    if event is None:
        vy += GRAVITY
        if vy >= MAX_FALL << 8:
            vy = MAX_FALL << 8
        total = frac + (vy & 0xFF)
        frac = total & 0xFF
        ny = (py + (vy >> 8) + (total >> 8)) & 0xFF
        if vy >= 0:
            foot = ny + BOX_H
            if screen.solid(px + FEET_L, foot) or screen.solid(px + FEET_R, foot):
                py, vy, frac, ground = (((foot - 8) & 0xF0) + 8 - BOX_H) & 0xFF, 0, 0, 1
            else:
                py, ground = ny, 0
        else:
            ground = 0
            if ny >= 240:
                py, vy = 0, 0
            else:
                for dx in (12, FEET_L, FEET_R):
                    kind, where = screen.tile(px + dx, ny + BOX_TOP)
                    if screen.solid(px + dx, ny + BOX_TOP):
                        vy = 0
                        if kind == TYPES["bonus"]:
                            touched.add(where)
                        break
                else:
                    py = ny
        kind, where = screen.tile(px + 12, py + 12)
        if FLAGS[kind] & sprites.FL_STAR:
            touched.add(where)
        if FLAGS[kind] & sprites.FL_GOAL:
            event = "goal"
        elif FLAGS[screen.tile(px + 12, py + BOX_H - 1)[0]] & sprites.FL_DEADLY or py >= 190:
            event = "dead"
    st[:] = [px, py, frac, vy, ground, 1 if jump else 0]
    return event


HOLDS = (3, 9, 60)
SWITCHES = (6, 12, 18, 24, 32)


def plans():
    """Sprung-/Laufplaene: (Richtung 1, Sprungtaste gehalten, Wechsel nach, Richtung 2)."""
    for d1 in (-1, 0, 1):
        for hold in (0,) + HOLDS:
            if hold == 0 and d1 == 0:
                continue
            yield d1, hold, 999, d1
            for switch in SWITCHES:
                for d2 in (-1, 0, 1):
                    if d2 != d1:
                        yield d1, hold, switch, d2


PLANS = list(plans())


def explore(screen, starts):
    """Breitensuche ueber alle Standpunkte. starts = Liste von Zustaenden.
    Liefert (Ziel erreicht?, Menge der Ausgangszustaende, beruehrte Kacheln)."""
    touched, exits, goal = set(), set(), False
    seen, queue = set(), deque()

    def settle(st):
        """Fliegenden Zustand weiterrechnen, bis er landet."""
        nonlocal goal
        for direction in (0, 1, -1):
            cur = list(st)
            for _ in range(200):
                if cur[4]:
                    add(cur)
                    break
                event = step(screen, cur, direction, 0, touched)
                if event == "goal":
                    goal = True
                if event == "exit":
                    exits.add((cur[1], cur[2], cur[3], cur[4]))
                if event:
                    break

    def add(st):
        key = (st[0], st[1])
        if key not in seen:
            seen.add(key)
            queue.append((st[0], st[1]))

    for st in starts:
        if st[4]:
            add(st)
        else:
            settle(st)

    while queue:
        px, py = queue.popleft()
        for d1, hold, switch, d2 in PLANS:
            if hold and (px // 2) % 3:        # Spruenge nur von jedem dritten Standpunkt aus
                continue
            cur = [px, py, 0, 0, 1, 0]
            for frame in range(200):
                direction = d1 if frame < switch else d2
                event = step(screen, cur, direction, 1 if frame < hold else 0, touched)
                if event == "goal":
                    goal = True
                if event == "exit":
                    exits.add((cur[1], cur[2], cur[3], cur[4]))
                if event:
                    break
                if cur[4] and frame >= (0 if hold == 0 else 1):
                    add(cur)
                    break
    return goal, exits, touched


def main():
    failures = 0
    for number, level in enumerate(levels.LEVELS, start=1):
        starts = None
        for i, lines in enumerate(level):
            last = i == len(level) - 1
            screen = Screen(lines, last)
            if i == 0:
                col, row = next((c, r) for r, line in enumerate(lines) for c, ch in enumerate(line) if ch == "P")
                starts = [[max(0, col * 16 - 4), 8 + 16 * (row + 1) - BOX_H, 0, 0, 1, 0]]
            goal, exits, touched = explore(screen, starts)
            ok = goal if last else bool(exits)
            notes = []
            for r, line in enumerate(lines):
                for c, ch in enumerate(line):
                    if ch in "*?+" and (c, r) not in touched:
                        notes.append(f"{ {'*': 'Stern', '?': 'Bonus', '+': 'Juwel'}[ch] } bei {c},{r} unerreichbar")
            print(f"Level {number}.{i + 1}: {'ok' if ok else 'NICHT SCHAFFBAR'}"
                  + (f"  ({'; '.join(notes)})" if notes else ""))
            if not ok:
                failures += 1
                break
            starts = [[2, py, frac, vy, ground, 0] for py, frac, vy, ground in exits]
    print("Alle Bildschirme schaffbar." if not failures else f"{failures} Level mit Problemen.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
