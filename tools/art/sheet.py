#!/usr/bin/env python3
"""Sheets to look at, in build/sheets/: the town, and the original beside the art."""
import os
import sys

from PIL import Image

from canvas import ITEMS, ROOT, bits, load, mem

OUT = os.path.join(ROOT, 'build', 'sheets')


def town(x0=0, y0=0, w=128, h=128, zoom=1):
    small = [load('small/a', 1), load('small/b', 1)]
    names = [d for d in ITEMS if d.startswith('big/')]
    big = [load(n, 1) for n in names]
    m = mem[0x9858:0xD858]
    im = Image.new('RGB', (8 * w, 8 * h))
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            i = y * 128 + x
            t = m[i]
            if t == 0 or t >= 0xCD:
                src, n = small[0], 0
            elif t >= 32:
                n = t - 31
                src, n = small[n >> 7], n & 127
            else:
                u = i
                while m[u - 128] == t:
                    u -= 128
                v = i
                while m[v - 1] == t:
                    v -= 1
                n = 6 * ((i - u) // 128) + i - v
                src, n = big[t - 1 + n // 36], n % 36
            im.paste(src.crop((0, 8 * n, 8, 8 * n + 8)), (8 * (x - x0), 8 * (y - y0)))
    return im.resize((im.width * zoom, im.height * zoom), 0)


def beside(names, zoom=4, columns=8, ground=(36, 36, 36)):
    tiles = []
    for n in names:
        d = ITEMS[n]
        b = bits(n)
        old = Image.new('RGB', (len(b[0]), len(b)))
        old.putdata([(255, 255, 255) if v else (0, 0, 0) for r in b for v in r])
        new = load(n, d['width'])
        px = new.load()
        for y in range(new.height):
            for x in range(new.width):
                if px[x, y] == (255, 0, 219):
                    px[x, y] = ground
        one = Image.new('RGB', (2 * new.width + 2, new.height), (90, 90, 90))
        one.paste(old, (0, 0))
        one.paste(new, (new.width + 2, 0))
        tiles.append(one)
    w, h = max(t.width for t in tiles) + 4, max(t.height for t in tiles) + 4
    im = Image.new('RGB', (w * columns, h * -(-len(tiles) // columns)), (90, 90, 90))
    for i, t in enumerate(tiles):
        im.paste(t, (i % columns * w, i // columns * h))
    return im.resize((im.width * zoom, im.height * zoom), 0)


def main():
    os.makedirs(OUT, exist_ok=True)
    what = sys.argv[1:]
    if what[0] == 'town':
        im = town(*(int(v) for v in what[1:]))
    elif what[0] in ('loading', 'advert', 'panel'):
        im = load(what[0] + '/screen')
        im = im.resize((im.width * 4, im.height * 4), 0)
    else:
        im = beside([d for d in ITEMS if d.startswith(what[0]) and ITEMS[d]['kind'] == 'cells'],
                    int(what[1]) if len(what) > 1 else 4, int(what[2]) if len(what) > 2 else 8)
    path = os.path.join(OUT, what[0].replace('/', '_') + '.png')
    im.save(path)
    print(path)


if __name__ == '__main__':
    main()
