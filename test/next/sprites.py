#!/usr/bin/env python3
"""What goes to sprite memory, in the worst case of frames.py and in a drive:
every vehicle in the window has its sprites, with the pattern of its kind and
direction, in its colour, near the place that the state gives. The patterns are
those of art/. It needs Pillow. See next.py for the variables of the shell."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import next as on_next                                                      # noqa: E402
import rules                                                                # noqa: E402
from frames import KEYS                                                     # noqa: E402
from PIL import Image                                                       # noqa: E402

SETS = ['solo', 'two', 'dive']
EIGHTHS = ['left', 'left_up', 'up', 'up_right', 'right', 'right_down', 'down', 'down_left']
WAYS = ['left', 'down', 'right', 'up']
NEAR = 32                       # pixels: a vehicle on its way, and the changes of the worst case


def cut(id, which):
    im = Image.open(os.path.join(on_next.ROOT, 'art', id + '.png'))
    px = [[3] * 16 for _ in range(16)]
    for k, cell in enumerate(which):
        if cell is not None:
            for y in range(8):
                for x in range(8):
                    px[y + 8 * (k >> 1)][x + 8 * (k & 1)] = im.getpixel((x, y + 8 * cell)) & 15
    return [r[x] << 4 | r[x + 1] for r in px for x in range(0, 16, 2)]


def patterns():
    out = [cut('bike/%s_%s' % (s, w), (0, 1, 2, 3)) for s in SETS for w in EIGHTHS]
    out += [cut('bike/park_' + w, (0, 1, 2, 3)) for w in ('left', 'right')] + [None]
    for kind in ('car', 'biker', 'saloon'):
        for way in ('left', 'down', 'right', 'up'):
            id = 'movers/%s_%s' % (kind, way)
            out += [cut(id, (0, 1, 3, 4)), cut(id, (2, None, 5, None))] if way in ('left', 'right') else [cut(id, (1, 2, 4, 5))]
    return out


def check(case):
    name, keys, pokes, more = case
    path = os.path.join(on_next.OUT, name + '.sprites')
    end = on_next.run(name, keys, 0x0123, pokes, on_next.START + len(keys) // 4, BIKER_SPRITES=path, **more)[2]
    pictures = most = 0
    want = patterns()
    got = {}
    for line in open(path):
        kind, a, rest = line.split(' ', 2)
        if kind == 'P':
            n = int(a)
            got[(n & 63) * 2 + (n >> 7)] = [int(v) for v in rest.split(',')]
            continue
        st, b = ([int(v) for v in t.split(',')] for t in rest.split(' '))
        wx, wy = st[0], st[1]
        if st[7] or int(a) < 5:         # the start
            continue
        shown = [b[i:i + 5] for i in range(0, len(b) - 4, 5)]
        if any(not s[3] & 0x40 for s in shown):
            return False, '%s: tick %s: a sprite of four bytes' % (name, a)
        shown = [(s[0] - 40, s[1] - 40, s[2] >> 4, (s[3] & 63) * 2 + (s[4] >> 6 & 1)) for s in shown if s[3] & 0x80]
        shown = [((x + 40) % 256 - 40, (y + 40) % 256 - 40, g, p) for x, y, g, p in shown]
        pictures += 1
        most = max(most, len(shown))
        for i in range(20):
            x, y, flags = st[8 + 3 * i:11 + 3 * i]
            x, y = 8 * (x - wx), 8 * (y - wy)
            way = flags >> 6
            pat = 27 + 6 * (flags >> 4 & 3) + (0, 2, 3, 5)[way]
            parts = [(x, pat), (x + 16, pat + 1)] if way in (0, 2) else [(x, pat)]
            for px, p in parts:
                if not (-16 + NEAR < px < 144 - NEAR and -16 + NEAR < y < 144 - NEAR):
                    continue            # it can be outside on its way
                if not any(g == flags & 7 and q == p and abs(sx - px) <= NEAR and abs(sy - y) <= NEAR for sx, sy, g, q in shown):
                    return False, '%s: tick %s: vehicle %d has no sprite %d near (%d, %d): %s' % (name, a, i, p, px, y, shown)
    for n, p in enumerate(want):
        if p and got.get(n) != p:
            return False, '%s: pattern %d is not that of art/' % (name, n)
    return pictures > 100, '%s: %d pictures, %d sprites in one at most, %d patterns; all right. %s' % (name, pictures, most, len(got), end)


if __name__ == '__main__':
    good = True
    cases = [('worst-sprites', KEYS[:160], {}, {'BIKER_WORST': '1'}), ('drive-sprites', rules.CASES['wander1'][1][:400], {}, {})]
    with ThreadPoolExecutor(2) as pool:
        for ok, text in pool.map(check, cases):
            print(text)
            good &= ok
    sys.exit(not good)
