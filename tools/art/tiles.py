#!/usr/bin/env python3
"""Paints the tiles of the town: big/*, small/*.

The original's pixels give every shape. This program says what each colour of a
tile is made of, and shades it: light comes from the upper left."""
from canvas import COMMON as P, address, bits, box, mem, new, outside, regions, save

ROAD, STAR = P.ROAD, P.WHITE


# --- ground, the same in each cell so that cells join ------------------------
def road(x, y):
    return P.ROAD[1] if (x, y) in ((1, 2), (6, 5)) else P.ROAD[0]


def paving(x, y):
    """Where the bike cannot go: slabs."""
    if y % 8 == 7 or (x + 4 * (y // 8 % 2)) % 8 == 7:
        return P.ROAD[0]
    return P.STONE[0] if (x % 8, y % 8) in ((2, 1), (5, 4)) else P.ROAD[2]


GRASS = ['22222222', '22321222', '22212232', '22222212', '32222222', '21222322', '22222122', '22232222']


def grass(x, y):
    return P.GRASS[int(GRASS[y % 8][x % 8])]


WATER = ['22222222', '22233222', '22322322', '12222211', '22222222', '32222223', '23222232', '11222112']


def water(x, y):
    return P.WATER[int(WATER[y % 8][x % 8])]


SAND = ['22222232', '22122222', '22222222', '32222122', '22222222', '22232222', '21222222', '22222212']


def sand(x, y):
    return P.SAND[int(SAND[y % 8][x % 8])]


# --- shading -----------------------------------------------------------------
def shade(g, points, ramp, base, bevel=1, texture=None):
    """points of one material: lighter where the light comes in, darker at the far edge."""
    for x, y in points:
        t = base
        if bevel:
            if (x, y - 1) not in points or (x - 1, y) not in points:
                t += bevel
            elif (x, y + 1) not in points or (x + 1, y) not in points:
                t -= bevel
        if texture:
            t += texture(x, y)
        g[y][x] = ramp[max(0, min(len(ramp) - 1, t))]


def shingles(x, y):
    """Rows of roof tiles, each row moved by half a tile."""
    if y % 4 == 3:
        return -1
    return -1 if (x + (y // 4 % 2) * 2) % 4 == 0 else 1 if y % 4 == 0 else 0


def straw(x, y):
    return (-1, 0, 1, 0)[(x + y // 3) % 4] if y % 5 else -1


def bricks(x, y):
    if y % 4 == 3:
        return -1
    return -1 if (x + (y // 4 % 2) * 3) % 6 == 0 else 0


# What the colours of a big tile are: (ramp, tone, texture) for ink codes.
# rows is where another material starts: {code: [(first row, material), ...]}.
ROOF = (P.ROOF, 3, shingles)
LAWN = 'grass'
MATERIALS = {
    'house_yellow': {2: ROOF, 6: (P.YELLOW, 3, None), 4: LAWN},
    'house_magenta': {2: ROOF, 3: (P.PURPLE, 2, None), 4: LAWN},
    'house_cyan': {2: ROOF, 5: (P.CYAN, 3, None), 4: LAWN},
    'house_white': {2: ROOF, 7: (P.WHITE, 3, None), 4: LAWN},
    'house_green': {2: ROOF, 4: [(0, (P.GREEN, 3, None)), (40, LAWN)]},
    'cottage': {6: (P.THATCH, 3, straw), 7: (P.WHITE, 3, None), 4: LAWN},
    'cafe': {6: (P.GOLD, 2, None), 2: (P.ROOF, 3, None), 3: (P.PURPLE, 3, None), 7: (P.STONE, 3, None)},
    'police': {2: ROOF, 6: (P.YELLOW, 2, None), 5: (P.CYAN, 2, None), 4: (P.LEAF, 3, None), 7: (P.WHITE, 2, None)},
    'bistro': {2: [(0, (P.ROOF, 3, bricks)), (13, (P.RED, 1, None))], 5: (P.GLASS, 2, None), 7: (P.WHITE, 4, None),
               6: (P.GOLD, 2, None)},
    'baker': {2: ROOF, 7: (P.WHITE, 3, None), 4: (P.LEAF, 3, None)},
    'butcher': {2: ROOF, 7: (P.WHITE, 3, None), 4: (P.LEAF, 3, None)},
    'church': {6: (P.YELLOW, 2, bricks), 2: ROOF, 7: (P.WHITE, 3, None)},
    'fire': {7: (P.WHITE, 3, None), 1: (P.BLUE, 1, None), 2: (P.RED, 1, None), 4: (P.LEAF, 3, None)},
    'school': {2: ROOF, 6: (P.YELLOW, 3, None), 1: (P.BLUE, 1, bricks), 7: (P.STONE, 3, None)},
    'house_blue': {2: ROOF, 6: (P.YELLOW, 3, None), 1: (P.BLUE, 1, None), 4: LAWN, 7: (P.WHITE, 3, None)},
    'semi': {2: ROOF, 7: (P.STONE, 3, None)},
    'airport': {4: LAWN, 2: (P.RED, 1, None), 6: (P.YELLOW, 3, None)},
    'factory': {7: (P.STONE, 3, None), 2: (P.ROOF, 3, bricks), 1: (P.BLUE, 1, None), 5: (P.GLASS, 2, None), 6: (P.GOLD, 0, None)},
    'petrol': {4: (P.PUMP, 1, None), 2: (P.RED, 1, None), 6: (P.GOLD, 1, None), 5: (P.CYAN, 2, None), 7: (P.WHITE, 4, None)},
    'blank': {},
}
# Rooms with a light on, as (column, row) of a point in the pane.
LIT = {'house_yellow': [(12, 34), (12, 32)], 'cafe': [(12, 32), (13, 34)], 'semi': [(14, 38), (15, 37)],
       'house_white': [(38, 22), (38, 20)], 'church': [], 'house_cyan': [(38, 34), (38, 32)]}


# The walls, as a box: black inside it is no ground, also when it joins the edge.
HOUSE = (8, 17, 41, 38)
BODY = {'house_yellow': HOUSE, 'house_magenta': HOUSE, 'house_cyan': HOUSE, 'house_white': HOUSE, 'house_green': HOUSE,
        'cottage': (6, 12, 40, 36), 'semi': (3, 16, 46, 40), 'baker': (6, 15, 36, 42), 'butcher': (12, 15, 41, 42),
        'police': (4, 7, 34, 38), 'cafe': (8, 24, 38, 38), 'bistro': (4, 4, 36, 40), 'fire': (7, 22, 40, 40),
        'school': (6, 24, 44, 40), 'house_blue': (2, 20, 46, 38), 'airport': (3, 26, 46, 46), 'factory': (6, 24, 46, 38)}


def colour_at(attrs, on, x, y):
    a = attrs[y // 8 * 6 + x // 8]
    return a & 7 if on else a >> 3 & 7


def big(name, n):
    on = bits('big/' + name)
    attrs = mem[0x77E5 + 36 * n:0x77E5 + 36 * n + 36]
    code = [[colour_at(attrs, on[y][x], x, y) for x in range(48)] for y in range(48)]
    g = new(48, 48)
    # the black that joins the edge is the ground behind the house
    x0, y0, x1, y1 = BODY.get(name, (99, 99, 0, 0))
    out = outside(code, lambda x, y: code[y][x] == 0 and not (x0 <= x <= x1 and y0 <= y <= y1))
    by = {}
    for y in range(48):
        for x in range(48):
            if code[y][x] == 0:
                if (x, y) in out:
                    g[y][x] = paving(x, y)
                else:
                    by.setdefault(0, set()).add((x, y))
                continue
            what = MATERIALS[name][code[y][x]]
            if isinstance(what, list):
                what = [m for first, m in what if y >= first][-1]
            if what == LAWN:
                g[y][x] = grass(x, y)
            else:
                by.setdefault(id(what), [what, set()])[1].add((x, y))
    dark = by.pop(0, set())
    for (ramp, tone, texture), points in by.values():
        for part in regions(points):
            shade(g, part, ramp, tone, 1 if len(part) > 24 else 0, texture)
    # inside a house black is a line, or glass when it is wide
    for part in regions(dark):
        wide = {(x, y) for x, y in part if {(x + 1, y), (x, y + 1), (x + 1, y + 1)} <= part}
        if len(wide) < 5 or name == 'petrol':
            wide = set()                        # letters and frames
        for x, y in part:
            if any((x - a, y - b) in wide for a in (0, 1) for b in (0, 1)):
                lit = any(p in part for p in LIT.get(name, []))
                x0, y0, x1, y1 = box(part)
                if name not in ('airport', 'fire') and y1 < 12 and name != 'police':
                    g[y][x] = P.ROOF[0]         # a chimney
                elif lit:
                    g[y][x] = P.GLOW[2 if y - y0 < 3 else 1]
                else:
                    g[y][x] = P.GLASS[1 + (((x + y) % 7) < 2)]
            else:
                g[y][x] = P.LINE[0]
    walls(name, code, g)
    return g


def walls(name, code, g):
    """The shadow of the roof on the wall, and the doors."""
    roofs = {'cottage': 6}.get(name, 2)
    wall = {'house_yellow': (6, P.YELLOW), 'house_magenta': (3, P.PURPLE), 'house_cyan': (5, P.CYAN), 'house_white': (7, P.WHITE),
            'house_green': (4, P.GREEN), 'cottage': (7, P.WHITE), 'baker': (7, P.WHITE), 'butcher': (7, P.WHITE),
            'semi': (7, P.STONE), 'school': (6, P.YELLOW), 'house_blue': (6, P.YELLOW), 'church': (6, P.YELLOW),
            'cafe': (3, P.PURPLE), 'police': (6, P.YELLOW)}.get(name)
    if not wall:
        return
    c, ramp = wall
    for x in range(48):
        for y in range(10, 40):
            if code[y][x] != c or (name == 'house_green' and y >= 40):
                continue
            above = [code[k][x] for k in range(max(0, y - 4), y)]
            if roofs in above and c not in above[above.index(roofs):-1][:0]:
                near = max(k for k in range(y - 4, y) if code[k][x] == roofs)
                g[y][x] = ramp[1 if y - near <= 2 else 2]
    door = {'house_yellow': (20, 31, 26, 38), 'house_magenta': (20, 31, 26, 38), 'house_cyan': (20, 31, 26, 38),
            'house_white': (20, 31, 26, 38), 'house_green': (20, 31, 26, 38)}.get(name)
    if door:
        x0, y0, x1, y1 = door
        paint = {'house_yellow': P.BLUE, 'house_magenta': P.WOOD, 'house_cyan': P.RED, 'house_white': P.PUMP, 'house_green': P.WOOD}[name]
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if code[y][x] == c:
                    g[y][x] = paint[2 if x == x0 else 1]


# --- small tiles -------------------------------------------------------------
def small(n):
    """Tile n, code n + 0x1F of the map."""
    code = n + 0x1F
    a = address('small/a') + 8 * n
    on = [[mem[a + y] >> (7 - x) & 1 for x in range(8)] for y in range(8)]
    at = mem[0x7729 + n]
    c = [[(at if v else at >> 3) & 7 for v in row] for row in on]
    g = new(8, 8)
    if n == 0 or code == 0x45 or code in (0xCB, 0xCC, 0x42):
        return [[road(x, y) for x in range(8)] for y in range(8)]
    if code >= 0xCA:
        return g                                # the dark area
    if code == 0x3F:
        return [[paving(x, y) for x in range(8)] for y in range(8)]
    ground = paving
    if code >= 0xBE or 0x99 <= code <= 0x9B or 0x9F == code or 0xA3 <= code <= 0xA5 or 0xA9 <= code <= 0xAA \
            or 0xAF <= code <= 0xB0 or 0xB5 <= code <= 0xB7:
        ground = road

    def lit(x, y, colour):                      # the light side of a shape
        return not (y and c[y - 1][x] == colour) or not (x and c[y][x - 1] == colour)

    for y in range(8):
        for x in range(8):
            v = c[y][x]
            if 0x20 <= code <= 0x23:            # the night around the town
                g[y][x] = P.WHITE[3] if v else P.LINE[0]
            elif 0x24 <= code <= 0x3D:          # the hedge around it
                g[y][x] = P.LEAF[(3, 2, 3, 1, 2, 3, 2, 4)[(3 * x + 5 * y) % 8]] if v else P.LINE[0]
            elif 0x46 <= code <= 0x55 or code == 0x70:  # fences
                if v == 7:
                    g[y][x] = P.WHITE[4 if lit(x, y, 7) else 2]
                else:
                    g[y][x] = grass(x, y) if v == 4 else ground(x, y)
                    if y and c[y - 1][x] == 7 and v == 4:
                        g[y][x] = P.GRASS[1]    # its shadow
            elif 0x56 <= code <= 0x58:          # a street lamp
                if v:
                    g[y][x] = P.GOLD[3 if y > 1 else 1] if code == 0x56 and 2 <= y <= 5 and 1 <= x <= 6 and on[y][x] else \
                        P.STONE[4 if lit(x, y, 7) else 2]
                else:
                    g[y][x] = P.GOLD[2] if code == 0x56 and 1 < y < 5 and 1 < x < 6 else ground(x, y)
            elif 0x59 <= code <= 0x5E:          # a tree on paving
                g[y][x] = P.LEAF[4 if lit(x, y, v) and (x + y) % 3 == 0 else 3] if v else \
                    (P.LEAF[1] if inner(on, x, y) else ground(x, y))
            elif code in (0x5F, 0x60, 0x67, 0x68):      # trunks
                if v == 2:
                    g[y][x] = P.TRUNK[2 if lit(x, y, 2) else (0 if x % 3 == 2 else 1)]
                else:
                    g[y][x] = grass(x, y) if v == 4 else ground(x, y)
            elif 0x61 <= code <= 0x66 or 0x69 <= code <= 0x6B:  # a tree on grass: the ink is the dark of its leaves
                near = sum(c[b][a] == 0 for a in range(max(0, x - 1), min(8, x + 2)) for b in range(max(0, y - 1), min(8, y + 2)))
                if v == 0:
                    g[y][x] = P.LEAF[1 if (x + y) % 2 else 0]
                elif near >= 2:
                    g[y][x] = P.LEAF[4 if (2 * x + y) % 5 == 0 else 3]
                else:
                    g[y][x] = grass(x, y)
            elif code in (0x6C, 0x6D):          # a telephone box
                if v:
                    g[y][x] = P.RED[2 if x < 3 else 1]
                else:
                    g[y][x] = ground(x, y) if x in (0, 7) or (code == 0x6C and y == 0 and x < 2) else P.GLASS[2]
            elif code in (0x6E, 0x6F, 0x77):    # tufts of grass
                g[y][x] = P.GRASS[5 if (x + y) % 2 else 1] if v == 0 else grass(x, y)
            elif 0x71 <= code <= 0x76:          # a bench
                g[y][x] = P.WOOD[3 if lit(x, y, 6) else 2] if v else P.WOOD[0]
            elif 0xB8 <= code <= 0xBD:          # the plane
                g[y][x] = P.RED[3 if lit(x, y, 2) else 2] if v else ground(x, y)
            elif 0x78 <= code <= 0xB7 or code in (0x40, 0x41):
                if v == 4:
                    g[y][x] = grass(x, y)
                elif v == 5:
                    foam = any(0 <= x + p < 8 and 0 <= y + q < 8 and c[y + q][x + p] == 6 for p, q in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                    g[y][x] = P.WATER[5] if foam else water(x, y)
                elif v == 6:
                    wet = any(0 <= x + p < 8 and 0 <= y + q < 8 and c[y + q][x + p] == 5 for p, q in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                    g[y][x] = P.SAND[0] if wet else sand(x, y)
                else:
                    g[y][x] = ground(x, y)
            elif code >= 0xBE:
                g[y][x] = thing(code, on, x, y)
            else:
                g[y][x] = P.PURPLE[3] if v else ground(x, y)
    return g


def inner(on, x, y):
    near = sum(on[b][a] for a in range(max(0, x - 1), min(8, x + 2)) for b in range(max(0, y - 1), min(8, y + 2)))
    return near >= 3


def thing(code, on, x, y):
    """The things on the road, each of 2 x 2 cells."""
    first = code - (code - 0xBE) % 4
    n = code - first
    a = address('small/a') + 8 * (first - 0x1F)
    pic = [[mem[a + 8 * (Y // 8 * 2 + X // 8) + Y % 8] >> (7 - X % 8) & 1 for X in range(16)] for Y in range(16)]
    X, Y = x + 8 * (n & 1), y + 8 * (n >> 1)
    v = pic[Y][X]
    if first == 0xBE:                           # a packet of crisps
        if 4 <= X <= 11 and 3 <= Y <= 12:
            return P.GOLD[3 if v and X < 7 else 2 if v else 0]
        return P.GOLD[1] if v else road(x, y)
    if first == 0xC2:                           # oil: a pool as large as its outline, with a sheen
        r = (X - 7.5) ** 2 / 50 + (Y - 7.5) ** 2 / 38
        if v:
            return P.OIL[2] if Y < 8 else P.OIL[1]
        if r > 1:
            return road(x, y)
        return P.OIL[3] if (X, Y) in ((5, 5), (6, 4), (7, 4), (8, 4), (4, 6), (9, 10), (10, 9)) else P.LINE[0]
    fill = outside(pic, lambda a, b: not pic[b][a])      # a can of petrol
    if v:
        return P.RED[2 if X < 7 else 1]
    return road(x, y) if (X, Y) in fill else P.RED[0]


def main():
    names = ['house_yellow', 'house_magenta', 'house_cyan', 'house_white', 'house_green', 'cottage', 'cafe', 'police',
             'bistro', 'baker', 'butcher', 'church', 'fire', 'school', 'house_blue', 'semi', 'airport', 'factory', 'petrol', 'blank']
    for n, name in enumerate(names):
        save('big/' + name, big(name, n + 1))
    for id, first, count in (('small/a', 0, 128), ('small/b', 128, 96)):
        save(id, [row for n in range(count) for row in small(first + n)])


if __name__ == '__main__':
    main()
