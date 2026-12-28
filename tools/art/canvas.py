"""Pictures as grids of palette indexes, for the art programs.

A picture of the game is a row of characters, which art/<id>.png has one under
the other. Here it is a grid[y][x] with its characters in their places. The
original's pixels and colours come from original/ through tools/map."""
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
sys.path.insert(0, HERE)
from orig import mem, tape                                                  # noqa: E402
from palette import CLEAR, COMMON, SPRITES                                  # noqa: E402

ITEMS = {d['id']: d for d in json.load(open(os.path.join(ROOT, 'tools/map/map.json')))}


def address(id):
    return int(ITEMS[id]['address'], 16)


def cells(a, w, h):
    """grid of 0 and 1 from w x h characters at an address."""
    g = [[0] * (8 * w) for _ in range(8 * h)]
    for i in range(w * h):
        for r in range(8):
            b = mem[a + 8 * i + r]
            for c in range(8):
                g[i // w * 8 + r][i % w * 8 + c] = b >> (7 - c) & 1
    return g


def bits(id):
    d = ITEMS[id]
    return cells(address(id), d['width'], d['height'])


def screen(id):
    """(pixels, colours) of a Spectrum screen: grids of 0 and 1, and of attributes."""
    at = ITEMS[id]['pieces'][0]['offset']
    data = tape[at:at + 6912]
    g = [[data[(y & 192) << 5 | (y & 7) << 8 | (y & 56) << 2 | x >> 3] >> (7 - x % 8) & 1 for x in range(256)]
         for y in range(192)]
    return g, [[data[6144 + 32 * y + x] for x in range(32)] for y in range(24)]


def new(w, h, v=0):
    return [[v] * w for _ in range(h)]


def _png(path, rows, palette):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = Image.new('P', (len(rows[0]), len(rows)))
    im.putpalette(palette.flat())
    im.putdata([v for r in rows for v in r])
    im.save(path)


def save(id, g, palette=COMMON):
    """Writes art/<id>.png: one character under the other."""
    w, h = len(g[0]) // 8, len(g) // 8
    rows = [[g[cy * 8 + r][cx * 8 + c] for c in range(8)] for cy in range(h) for cx in range(w) for r in range(8)]
    _png(os.path.join(ROOT, 'art', id + '.png'), rows, palette)


def save_screen(id, g, palette=COMMON):
    _png(os.path.join(ROOT, 'art', id + '.png'), g, palette)


def load(id, w=None, palette=None):
    """The finished picture as an RGB image, with its characters in their places."""
    im = Image.open(os.path.join(ROOT, 'art', id + '.png')).convert('RGB')
    if w is None or im.width == 256:
        return im
    n = im.height // 8
    out = Image.new('RGB', (8 * w, 8 * -(-n // w)))
    for i in range(n):
        out.paste(im.crop((0, 8 * i, 8, 8 * i + 8)), (i % w * 8, i // w * 8))
    return out


def outside(g, passable):
    """The set of (x, y) that joins the edge of the picture through pixels where passable(x, y)."""
    h, w = len(g), len(g[0])
    todo = [(x, y) for x in range(w) for y in range(h) if (x in (0, w - 1) or y in (0, h - 1)) and passable(x, y)]
    seen = set(todo)
    while todo:
        x, y = todo.pop()
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < w and 0 <= b < h and (a, b) not in seen and passable(a, b):
                seen.add((a, b))
                todo.append((a, b))
    return seen


def regions(points):
    """Splits a set of points in sets that join."""
    points, out = set(points), []
    while points:
        todo = [points.pop()]
        one = set(todo)
        while todo:
            x, y = todo.pop()
            for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if p in points:
                    points.remove(p)
                    one.add(p)
                    todo.append(p)
        out.append(one)
    return out


def box(points):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)
