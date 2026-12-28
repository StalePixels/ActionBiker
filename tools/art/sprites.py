#!/usr/bin/env python3
"""Paints what moves, bike/* and movers/*, in groups of 16 colours.

A pixel is transparent where the original's is black and joins the edge. A black
pixel inside is a line. The rest gets its colour from its place in the picture."""
from canvas import CLEAR, SPRITES, bits, box, new, outside, save

# Group 0, the bike: see palette.py.
BLACK, DARK, GREY, SILVER, CHROME, WHITE = 0, 1, 2, 4, 5, 6
RED, REDL, REDH, BLUE, BLUEL, SKIN, BROWN, GOLD, MID = 7, 8, 9, 10, 11, 12, 13, 14, 15
# Groups 1 to 6, the traffic.
C_BLACK, C_DARK, C_GREY, BODY, C_GLASS, C_GLASSL, C_SKIN, C_BROWN, C_WHITE, C_LAMP, C_RED = 0, 1, 2, (4, 5, 6, 7), 8, 9, 11, 12, 13, 14, 15


def solid(g):
    """(pixels inside the shape, pixels that are set)"""
    out = outside(g, lambda x, y: not g[y][x])
    h, w = len(g), len(g[0])
    return {(x, y) for y in range(h) for x in range(w)} - out, {(x, y) for y in range(h) for x in range(w) if g[y][x]}


def rider(g, way, two):
    """The bike with one rider or two. way: 0 left, 2 up, 4 right, 6 down, and between."""
    ins, on = solid(g)
    p = new(16, 16, CLEAR)
    side = way in (0, 4)
    for x, y in ins:
        lit = (x, y - 1) not in ins or (x - 1, y) not in ins
        if (x, y) not in on:
            p[y][x] = BLACK
        elif y <= 4:                            # helmets
            back = two and (side and (x >= 9 if way == 0 else x < 7) or not side and way != 2 and way != 6 and x >= 8)
            p[y][x] = (WHITE if lit else SILVER) if back else (REDH if lit else REDL)
            if way in (0, 4, 5, 6, 7) and y in (3, 4) and (x <= 6 if way == 0 else x >= 9 if way == 4 else 6 <= x <= 9):
                p[y][x] = SKIN if way >= 5 or y == 4 else BLUEL
        elif y <= 8:                            # leathers
            p[y][x] = BLUEL if lit else BLUE
            if not side and (x <= 2 or x >= 13):
                p[y][x] = CHROME                # the handlebar
        elif y <= 10:                           # the tank, and the engine
            p[y][x] = (REDL if lit else RED) if side or 5 <= x <= 10 else MID
        else:                                   # wheels
            p[y][x] = CHROME if side and 6 <= x <= 9 else (MID if lit else GREY)
    return p


def dive(g):
    """Only the periscope and the bubbles are above the water."""
    p = new(16, 16, CLEAR)
    n = {(x, y) for y in range(16) for x in range(16) if g[y][x]}
    for x, y in n:
        near = sum((x + a, y + b) in n for a in (-1, 0, 1) for b in (-1, 0, 1))
        p[y][x] = (13 if (x - 1, y) in n else 14) if near >= 4 else 10 if (x + y) % 2 else 9
    return p


def car(g, kind, way):
    ins, on = solid(g)
    p = new(24, 16, CLEAR)
    x0, y0, x1, y1 = box(on)
    for x, y in ins:
        up, left = (x, y - 1) not in ins, (x - 1, y) not in ins
        lit = 3 if up else 2 if y < (y0 + y1) // 2 - 1 else 1 if y < y1 - 3 else 0
        if kind == 'biker':
            u = x - (4 if way in ('left', 'right') else 8)
            if (x, y) not in on:
                p[y][x] = C_BLACK
            elif y <= 4:
                p[y][x] = C_WHITE if up or left else C_GREY + 7
            elif y <= 8:
                p[y][x] = BODY[2 if up or left else 1]
            elif y <= 10:
                p[y][x] = BODY[3 if up else 2]
            else:
                p[y][x] = C_DARK if not (4 <= u <= 11) else C_GREY
            continue
        wheel = y >= y1 - 3 and way in ('left', 'right')
        if (x, y) not in on:
            if y >= y1 - 4:
                p[y][x] = C_BLACK
            else:
                p[y][x] = C_GLASSL if (x + y) % 6 < 2 else C_GLASS
        elif wheel and ((x, y + 1) not in ins or any((a, b) not in on and (a, b) in ins for a in (x - 1, x, x + 1) for b in (y - 1, y, y + 1))):
            p[y][x] = C_DARK
        else:
            p[y][x] = BODY[lit]
            if way in ('left', 'right') and y == y1 - 6 and x in (x0, x0 + 1, x1 - 1, x1):
                front = x < 12 if way == 'left' else x > 12
                p[y][x] = C_LAMP if front else C_RED
            if way in ('up', 'down') and y1 - 6 <= y <= y1 - 4 and (x <= x0 + 3 or x >= x1 - 3):
                p[y][x] = C_LAMP if way == 'down' else C_RED
            if way in ('up', 'down') and y >= y1 - 1:
                p[y][x] = C_DARK
    return p


WAYS = ['left', 'left_up', 'up', 'up_right', 'right', 'right_down', 'down', 'down_left']


def parked(g):
    p = rider(g, 0, False)
    for y in range(16):
        for x in range(16):
            v = p[y][x]
            if v in (BLUE, BLUEL, REDH, REDL, SKIN, WHITE) and y <= 9:
                p[y][x] = REDL if y >= 7 else CHROME
    return p


def main():
    for n, way in enumerate(WAYS):
        save('bike/solo_' + way, rider(bits('bike/solo_' + way), n, False), SPRITES)
        save('bike/two_' + way, rider(bits('bike/two_' + way), n, True), SPRITES)
        g = dive(bits('bike/dive_' + way))
        save('bike/dive_' + way, [[v if v == CLEAR else 112 + v for v in r] for r in g], SPRITES)
    for way in ('left', 'right'):
        save('bike/park_' + way, parked(bits('bike/park_' + way)), SPRITES)
    for kind in ('car', 'biker', 'saloon'):
        for way in ('left', 'up', 'right', 'down'):
            g = car(bits('movers/%s_%s' % (kind, way)), kind, way)
            save('movers/%s_%s' % (kind, way), [[v if v == CLEAR else 16 + v for v in r] for r in g], SPRITES)


if __name__ == '__main__':
    main()
