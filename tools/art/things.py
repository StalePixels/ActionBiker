#!/usr/bin/env python3
"""Paints people/*, house/*, icons/*, door/* and room/*, on Layer 2."""
from canvas import CLEAR, COMMON as P, bits, new, outside, regions, save


def inside(g):
    out = outside(g, lambda x, y: not g[y][x])
    return {(x, y) for y in range(len(g)) for x in range(len(g[0]))} - out


def paint(id, colour, dark=None):
    """colour(x, y, lit) gives an index for a set pixel, and dark(x, y) for a clear one inside."""
    g = bits(id)
    ins = inside(g)
    p = new(len(g[0]), len(g), CLEAR)
    for x, y in ins:
        lit = (x, y - 1) not in ins or (x - 1, y) not in ins
        p[y][x] = colour(x, y, lit) if g[y][x] else (dark(x, y) if dark else P.LINE[0])
    save(id, p)
    return p


def people():
    def helmet(ramp, suit):
        def c(x, y, lit):
            if y <= 9:
                return ramp[2 if lit else 1]
            if y <= 11:
                return P.SKIN[2 if lit else 1]
            if y <= 20:
                return suit[3 if lit else 2]
            if y <= 27:
                return P.JEANS[2 if lit else 1]
            return P.STONE[1 if lit else 0]
        return c

    def inner(suit):
        return lambda x, y: P.LINE[0] if y <= 6 else P.SKIN[2] if y <= 11 else suit[1] if y <= 20 else P.JEANS[0]

    paint('people/colin', helmet(P.RED, P.BLUE), inner(P.BLUE))
    paint('people/martin', helmet(P.GOLD, P.PUMP), inner(P.PUMP))

    def mum(x, y, lit):
        if y <= 5:
            return P.HAIR[2 if lit else 1]
        if y <= 7:
            return P.SKIN[3 if lit else 2]
        if y <= 21:
            return P.PURPLE[3 if lit else 2] if 7 <= x <= 16 else P.SKIN[2]
        return P.SKIN[2 if lit else 1] if y < 29 else P.RED[1]
    paint('people/mum', mum, lambda x, y: P.SKIN[2] if y <= 7 else P.WHITE[3] if y <= 20 else P.PURPLE[1])


def furniture():
    # pictures on the walls: a frame, and a landscape
    for way in ('tl', 'tr', 'br', 'bl'):
        paint('house/pic_' + way, lambda x, y, lit: P.GOLD[2 if lit else 1] if lit or y in (1, 14) else P.WATER[3],
              lambda x, y: P.PUMP[1] if y >= 8 else P.WATER[4])
    for id in ('chair_tl', 'chair_bl'):
        paint('house/' + id, lambda x, y, lit: P.WOOD[3 if lit else 2], lambda x, y: P.RED[1] if (x + y) % 3 else P.RED[0])
    paint('house/sofa', lambda x, y, lit: P.PURPLE[4 if lit else 3 if y < 6 else 2], lambda x, y: P.PURPLE[1])
    for id in ('shelf_b', 'shelf_t'):
        paint('house/' + id, lambda x, y, lit: P.WOOD[3 if lit else 2 if x < 14 else 1],
              lambda x, y: (P.RED[1], P.BLUE[2], P.PUMP[1], P.GOLD[1])[y // 3 % 4])
    for way in ('tr', 'br', 'tl', 'bl'):
        paint('house/arm_' + way, lambda x, y, lit: P.CYAN[4 if lit else 3], lambda x, y: P.CYAN[1])


def found():
    paint('house/lamp', lambda x, y, lit: P.GOLD[3 if y < 7 else 1] if y < 7 or lit else P.CHROME[4])
    paint('house/tyre', lambda x, y, lit: P.STONE[2 if lit else 1], lambda x, y: P.STONE[0] if (x - 7.5) ** 2 + (y - 7.5) ** 2 > 30 else P.LINE[0])
    paint('house/snorkel', lambda x, y, lit: P.GOLD[2 if lit else 1])
    paint('house/periscope', lambda x, y, lit: P.CHROME[4 if lit else 3], lambda x, y: P.GLASS[3])
    paint('house/turbo', lambda x, y, lit: P.CHROME[5 if lit else 3], lambda x, y: P.RED[1])
    # on the motorbike of the panel
    paint('icons/headlamp', lambda x, y, lit: P.GOLD[0 if x % 2 else 1])
    paint('icons/tyres', lambda x, y, lit: P.RED[1 if lit else 0], lambda x, y: P.CHROME[1])
    paint('icons/turbo', lambda x, y, lit: P.RED[2 if lit else 1], lambda x, y: P.GOLD[2])


def doors():
    """The man goes in. Every pixel is there, because the door covers what it was."""
    for n in range(5):
        g = bits('door/step%d' % n)
        shut = bits('door/step4')
        p = new(16, 16)
        for y in range(16):
            for x in range(16):
                frame = g[y][x] and shut[y][x]
                if frame:
                    p[y][x] = P.WHITE[3 if y < 9 else 2]
                elif g[y][x]:                   # the man
                    p[y][x] = P.RED[1] if y < 4 + n else P.BLUE[2] if y < 10 else P.BLUE[1]
                elif y >= 10:
                    p[y][x] = P.GRASS[2]
                elif 4 <= x <= 11:
                    p[y][x] = P.GLOW[0] if n < 4 else P.LINE[0]
                else:
                    p[y][x] = P.WOOD[0]
        save('door/step%d' % n, p)


def room():
    """Seen from above: four walls and the carpet. The right wall has the windows and the door."""
    from canvas import cells
    g = cells(0x6748, 18, 18)
    p = new(144, 144)
    a, b, c, d = 7, 23, 120, 136                # the edges of the ceiling's line and of the carpet
    for y in range(144):
        for x in range(144):
            if not (a <= x <= d and a <= y <= d):
                p[y][x] = P.LINE[0]
            elif b < x < c and b < y < c:
                p[y][x] = P.CARPET[1]
                if (x + y) % 8 == 0 and (x - y) % 8 == 0:
                    p[y][x] = P.CARPET[2]
                if x in (b + 3, c - 3) and b + 3 <= y <= c - 3 or y in (b + 3, c - 3) and b + 3 <= x <= c - 3:
                    p[y][x] = P.CARPET[0]
            else:
                top, left, right, foot = y - a, x - a, d - x, d - y
                near = min(top, left, right, foot)
                tone = 4 if near == top else 3 if near == left else 2 if near == right else 1
                along = x if near in (top, foot) else y
                p[y][x] = P.WALL[tone] if along % 8 else P.WALL[tone - 1]
                if near >= 14:
                    p[y][x] = P.WOOD[1]         # the skirting board
            if g[y][x]:
                if c < x < d and y not in (a, d) and not (y == x or x + y == a + d):
                    p[y][x] = P.WATER[5] if y < 62 or y > 84 else P.WOOD[3]
                elif a <= x <= d and a <= y <= d:
                    p[y][x] = P.WALL[5]
    # the panes and the door, inside their frames
    pts = {(x, y) for y in range(144) for x in range(c + 1, d) if not g[y][x] and p[y][x] != P.LINE[0]}
    for part in regions(pts):
        xs, ys = [q[0] for q in part], [q[1] for q in part]
        if max(ys) - min(ys) > 40 or len(part) < 8 or min(ys) < a + 4 or max(ys) > d - 4:
            continue
        for x, y in part:
            p[y][x] = P.WOOD[2] if 60 < min(ys) and max(ys) < 86 else P.WATER[3 if (x + y) % 6 < 2 else 1]
    # in the order of the original: 128, 128 and 68 characters
    cs = [[p[cy * 8 + r][cx * 8 + k] for k in range(8)] for cy in range(18) for cx in range(18) for r in range(8)]
    for id, first, count in (('room/a', 0, 128), ('room/b', 128, 128), ('room/c', 256, 68)):
        save(id, cs[8 * first:8 * (first + count)])
    return p


def main():
    people()
    furniture()
    found()
    doors()
    return room()


if __name__ == '__main__':
    import os
    from PIL import Image
    from canvas import ROOT
    p = main()
    im = Image.new('P', (144, 144))
    im.putpalette(P.flat())
    im.putdata([v for r in p for v in r])
    os.makedirs(os.path.join(ROOT, 'build/sheets'), exist_ok=True)
    im.convert('RGB').resize((576, 576), 0).save(os.path.join(ROOT, 'build/sheets/room.png'))
